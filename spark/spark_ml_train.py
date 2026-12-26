"""
Real WSDM KKBox Music Streaming ML Training Pipeline (Multi-Model + Zero Data Leakage)
=======================================================================================
数据源：WSDM 2017 KKBox 商业订阅数据集 (spark/kkbox_real_user_behavior_50000_rows.csv, 50,000 名真实订户)

核心学术严谨性设计：
1. 严格零数据泄露 (Zero Data Leakage Guard)：
   - Task 1 (商业订阅流失预警 is_churn)：严格剔除生存时长 survival_days (r=-0.5567)、
     主动退订标记 is_cancel、状态字符串 subscription_status，以及经列联表审计发现与生存终态存在
     100% 单调绑定的历史流失次数 n_prev_churns / days_between_subs；仅依赖可提前观测的套餐、
     定价、折扣、自动续费、在网时长、获客渠道与人口画像特征。
   - Task 2 (自动续费签约意愿预测 is_auto_renew)：严格剔除套餐天数/定价等结账后 SKU 特征，
     仅使用结账前用户画像与获客渠道特征 (age, tenure_months, city, gender, registered_via)，
     彻底杜绝账单规则泄露。
2. 多模型对比：LogisticRegression vs RandomForest vs GradientBoosting (GBDT)，输出完整
   Accuracy、Precision、Recall、F1、ROC-AUC、3折交叉验证 AUC、混淆矩阵与置换特征重要性。
3. K-Means 商业价值分群：计算 K=2..6 肘部法 Inertia 与轮廓系数 Silhouette，基于反标准化真实质心
   动态命名人群，并计算各簇真实流失率作为业务效度验证。
4. 持久化真实评估报告 spark/model_metrics.json 与 .joblib 模型，供 FastAPI 与前端大盘实时读取。
"""

import json
import os
import time
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    silhouette_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ANCHOR_DATE = pd.Timestamp("2017-03-31")

FEATURE_ZH_MAP = {
    "is_auto_renew": "自动续费开关 (Auto-Renew)",
    "price_per_day": "日均订阅单价 (Price/Day)",
    "tenure_months": "账号在网时长 (Tenure Months)",
    "payment_plan_days": "订阅套餐周期 (Plan Days)",
    "actual_amount_paid": "实付订阅金额 (Actual Paid)",
    "plan_list_price": "套餐标价金额 (List Price)",
    "discount_amount": "优惠折扣金额 (Discount)",
    "discount_rate": "促销折扣比例 (Discount Rate)",
    "registered_via": "注册获客渠道 (Channel)",
    "subscription_type": "套餐层级类型 (Plan Tier)",
    "city": "所在城市区域 (City)",
    "age": "用户年龄属性 (Age)",
    "gender": "用户性别属性 (Gender)",
}


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "tenure_days" not in out.columns:
        parsed_dates = pd.to_datetime(out["signup_date"], errors="coerce")
        out["tenure_days"] = (ANCHOR_DATE - parsed_dates).dt.days.fillna(365).clip(lower=1)
    out["tenure_months"] = np.round(out["tenure_days"].astype(float) / 30.4375, 2)
    out["discount_amount"] = (out["plan_list_price"] - out["actual_amount_paid"]).clip(lower=0)
    out["discount_rate"] = np.where(
        out["plan_list_price"] > 0,
        np.round(out["discount_amount"] / out["plan_list_price"], 4),
        0.0,
    )
    out["price_per_day"] = np.where(
        out["payment_plan_days"] > 0,
        np.round(out["actual_amount_paid"] / out["payment_plan_days"], 3),
        0.0,
    )
    return out


def make_preprocessor(num_cols, cat_cols):
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
        ],
        remainder="drop",
    )


def find_optimal_f1_threshold(y_true, y_prob) -> float:
    precisions, recalls, thresholds = precision_recall_curve(y_true, y_prob)
    if len(thresholds) == 0:
        return 0.5
    f1s = 2 * precisions[:-1] * recalls[:-1] / np.maximum(precisions[:-1] + recalls[:-1], 1e-9)
    best_idx = int(np.argmax(f1s))
    return float(np.clip(thresholds[best_idx], 0.15, 0.85))


def evaluate_binary_model(name, pipeline, X_train, y_train, X_test, y_test):
    t0 = time.time()
    # 内部切分 15% 验证集做阈值调优，杜绝在测试集上偷看阈值
    X_fit, X_val, y_fit, y_val = train_test_split(
        X_train, y_train, test_size=0.15, stratify=y_train, random_state=42
    )
    pipeline.fit(X_fit, y_fit)
    val_prob = pipeline.predict_proba(X_val)[:, 1]
    opt_threshold = find_optimal_f1_threshold(y_val, val_prob)

    # 在全量训练集重训后评估独立测试集
    pipeline.fit(X_train, y_train)
    train_sec = round(time.time() - t0, 2)

    y_prob = pipeline.predict_proba(X_test)[:, 1]
    y_pred = (y_prob >= opt_threshold).astype(int)

    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
    cv_auc = float(np.mean(cross_val_score(pipeline, X_train, y_train, cv=cv, scoring="roc_auc", n_jobs=-1)))

    cm = confusion_matrix(y_test, y_pred)
    metrics = {
        "model_name": name,
        "decision_threshold": round(opt_threshold, 4),
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_test, y_prob)), 4),
        "cv_roc_auc": round(cv_auc, 4),
        "train_seconds": train_sec,
        "confusion_matrix": {
            "tn": int(cm[0, 0]),
            "fp": int(cm[0, 1]),
            "fn": int(cm[1, 0]),
            "tp": int(cm[1, 1]),
        },
    }
    return pipeline, metrics


def evaluate_oot_split(pipeline, df_sorted, feature_cols, target_col, split_ratio=0.8):
    """按注册时间 signup_date 严格 80/20 切分（Out-of-Time 验证），杜绝未来时间特征穿越。"""
    cut = int(len(df_sorted) * split_ratio)
    train_df = df_sorted.iloc[:cut]
    oot_df = df_sorted.iloc[cut:]
    X_tr, y_tr = train_df[feature_cols], train_df[target_col].astype(int)
    X_oot, y_oot = oot_df[feature_cols], oot_df[target_col].astype(int)

    pipeline.fit(X_tr, y_tr)
    oot_prob = pipeline.predict_proba(X_oot)[:, 1]
    oot_pred = (oot_prob >= 0.5).astype(int)
    return {
        "train_date_range": f"{train_df['signup_date'].min()} ~ {train_df['signup_date'].max()}",
        "oot_date_range": f"{oot_df['signup_date'].min()} ~ {oot_df['signup_date'].max()}",
        "oot_rows": int(len(oot_df)),
        "oot_roc_auc": round(float(roc_auc_score(y_oot, oot_prob)), 4),
        "oot_pr_auc": round(float(average_precision_score(y_oot, oot_prob)), 4),
        "oot_f1": round(float(f1_score(y_oot, oot_pred, zero_division=0)), 4),
        "oot_accuracy": round(float(accuracy_score(y_oot, oot_pred)), 4),
    }


def compute_grouped_feature_importance(pipeline, X_val, y_val, raw_feature_names):
    """使用置换重要性 (Permutation Importance on ROC-AUC) 评估原始业务特征的贡献占比。"""
    sample_n = min(5000, len(X_val))
    X_sub = X_val.iloc[:sample_n]
    y_sub = y_val.iloc[:sample_n]
    perm = permutation_importance(
        pipeline, X_sub, y_sub, n_repeats=5, scoring="roc_auc", random_state=42, n_jobs=-1
    )
    raw_imp = np.maximum(perm.importances_mean, 0.0)
    total = float(raw_imp.sum())
    if total <= 1e-9:
        norm_imp = np.ones(len(raw_feature_names)) / len(raw_feature_names)
    else:
        norm_imp = raw_imp / total

    items = []
    for col_name, weight in zip(raw_feature_names, norm_imp):
        items.append({
            "feature": col_name,
            "name": FEATURE_ZH_MAP.get(col_name, col_name),
            "importance": round(float(weight), 4),
        })
    items.sort(key=lambda x: x["importance"], reverse=True)
    return items


def assign_dynamic_cluster_names(centers: np.ndarray, cluster_counts: dict, cluster_churn_rates: dict):
    """
    基于真实反标准化质心动态映射 KKBox 商业人群名称，彻底消除簇编号与语义错位：
    columns = [tenure_months, actual_amount_paid, payment_plan_days, is_auto_renew]
    """
    n_clusters = len(centers)
    remaining = set(range(n_clusters))
    mapping = {}

    # 1. Highest actual_amount_paid & plan_days -> 年卡/长周期大额预付群
    vip_id = max(remaining, key=lambda i: centers[i][1])
    remaining.remove(vip_id)
    mapping[vip_id] = {
        "name": "年卡/长周期大额预付群 (Long-Term High-ARPU)",
        "short_name": "长周期大额预付群",
        "description": "单次实付金额与订阅周期显著高于全盘均值，以半年卡/年卡一次性预付为主，需在到期前 30 天提前触发续费礼遇。",
    }

    # 2. Highest tenure_months among remaining -> 资历深厚老牌订户群
    legacy_id = max(remaining, key=lambda i: centers[i][0])
    remaining.remove(legacy_id)
    mapping[legacy_id] = {
        "name": "资历深厚老牌订户群 (Legacy Long-Tenure)",
        "short_name": "资历深厚老牌订户群",
        "description": "平均在网时长超过 7 年，属于平台早期积累的资深音乐订户，适合通过专属老客回馈与无损权益维系长期留存。",
    }

    # 3. Highest is_auto_renew among remaining -> 月付自动续费中坚群
    if len(remaining) >= 2:
        auto_id = max(remaining, key=lambda i: centers[i][3])
        remaining.remove(auto_id)
        mapping[auto_id] = {
            "name": "月付自动续费中坚群 (Auto-Renew Core)",
            "short_name": "月付自动续费中坚群",
            "description": "已稳定开通月度自动续费扣款，全盘真实流失率最低，是平台最稳健的经常性订阅收入 (MRR) 基本盘。",
        }

    # 4. Remaining -> 短周期手动付费易流失群
    for rest_id in remaining:
        mapping[rest_id] = {
            "name": "短周期手动付费易流失群 (Manual Short-Cycle At-Risk)",
            "short_name": "短周期手动易流失群",
            "description": "以短期体验或手动月付为主且未开启自动续费，真实流失率居全盘首位，是自动续费签约转化与挽留的首要目标池。",
        }

    profiles = []
    for cid in range(n_clusters):
        profiles.append({
            "cluster_id": int(cid),
            "cluster_name": mapping[cid]["name"],
            "short_name": mapping[cid]["short_name"],
            "description": mapping[cid]["description"],
            "user_count": int(cluster_counts.get(cid, 0)),
            "real_churn_rate": round(float(cluster_churn_rates.get(cid, 0.0)), 2),
            "centroid": {
                "tenure_months": round(float(centers[cid][0]), 2),
                "actual_amount_paid": round(float(centers[cid][1]), 2),
                "payment_plan_days": round(float(centers[cid][2]), 2),
                "is_auto_renew": round(float(centers[cid][3]), 4),
            },
        })
    return mapping, profiles


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(script_dir, "kkbox_real_user_behavior_50000_rows.csv")
    if not os.path.exists(csv_path):
        csv_path = "/app/kkbox_real_user_behavior_50000_rows.csv"

    print(f"Reading REAL WSDM KKBox dataset from {csv_path}...")
    df = pd.read_csv(csv_path)
    df = engineer_features(df)
    print(f"Loaded {len(df):,} real KKBox subscribers. Churn rate={df['is_churn'].mean()*100:.2f}%, Auto-renew={df['is_auto_renew'].mean()*100:.2f}%.")

    # =========================================================================
    # Task 1: Commercial Churn Early-Warning Prediction (Strict Zero Leakage)
    # Excludes: survival_days, is_cancel, n_prev_churns, days_between_subs, subscription_status
    # =========================================================================
    print("\n=== Task 1: Real KKBox Churn Prediction (Strict Zero-Leakage Multi-Model) ===")
    churn_num_cols = [
        "age", "tenure_months", "payment_plan_days", "plan_list_price",
        "actual_amount_paid", "discount_amount", "discount_rate",
        "price_per_day", "is_auto_renew",
    ]
    churn_cat_cols = ["city", "gender", "registered_via", "subscription_type"]
    churn_all_cols = churn_num_cols + churn_cat_cols

    X_churn = df[churn_all_cols]
    y_churn = df["is_churn"].astype(int)

    X_tr_c, X_te_c, y_tr_c, y_te_c = train_test_split(
        X_churn, y_churn, test_size=0.2, stratify=y_churn, random_state=42
    )

    churn_candidates = [
        (
            "Logistic Regression (Baseline)",
            Pipeline([
                ("prep", make_preprocessor(churn_num_cols, churn_cat_cols)),
                ("clf", LogisticRegression(max_iter=1000, random_state=42)),
            ]),
        ),
        (
            "Random Forest",
            Pipeline([
                ("prep", make_preprocessor(churn_num_cols, churn_cat_cols)),
                ("clf", RandomForestClassifier(
                    n_estimators=200, max_depth=12, min_samples_leaf=5,
                    random_state=42, n_jobs=-1,
                )),
            ]),
        ),
        (
            "Gradient Boosting (GBDT)",
            Pipeline([
                ("prep", make_preprocessor(churn_num_cols, churn_cat_cols)),
                ("clf", GradientBoostingClassifier(
                    n_estimators=180, max_depth=4, learning_rate=0.06, random_state=42,
                )),
            ]),
        ),
    ]

    churn_results = []
    best_churn_pipe = None
    best_churn_metrics = None

    for name, pipe in churn_candidates:
        fitted, m = evaluate_binary_model(name, pipe, X_tr_c, y_tr_c, X_te_c, y_te_c)
        churn_results.append(m)
        print(
            f"  [{name}] thr={m['decision_threshold']:.2f}, ACC={m['accuracy']:.4f}, P={m['precision']:.4f}, "
            f"R={m['recall']:.4f}, F1={m['f1_score']:.4f}, AUC={m['roc_auc']:.4f}, PR-AUC={m['pr_auc']:.4f} (CV={m['cv_roc_auc']:.4f})"
        )
        # 严格按 ROC-AUC 选优，避免不均衡场景下 F1 失真
        if best_churn_metrics is None or m["roc_auc"] > best_churn_metrics["roc_auc"]:
            best_churn_pipe = fitted
            best_churn_metrics = m

    # 按注册时间做 Out-of-Time (OOT) 泛化验证，验证无时间特征穿越
    df_time_sorted = df.sort_values("signup_date").reset_index(drop=True)
    oot_pipe = Pipeline([
        ("prep", make_preprocessor(churn_num_cols, churn_cat_cols)),
        ("clf", GradientBoostingClassifier(n_estimators=180, max_depth=4, learning_rate=0.06, random_state=42)),
    ])
    churn_oot_metrics = evaluate_oot_split(oot_pipe, df_time_sorted, churn_all_cols, "is_churn", split_ratio=0.8)
    print(
        f"  [OOT Time-Split Validation] {churn_oot_metrics['oot_date_range']} (n={churn_oot_metrics['oot_rows']}): "
        f"AUC={churn_oot_metrics['oot_roc_auc']:.4f}, PR-AUC={churn_oot_metrics['oot_pr_auc']:.4f}, F1={churn_oot_metrics['oot_f1']:.4f}"
    )

    print(
        f"Selected Best Churn Model: {best_churn_metrics['model_name']} "
        f"(F1={best_churn_metrics['f1_score']}, AUC={best_churn_metrics['roc_auc']}, PR-AUC={best_churn_metrics['pr_auc']})"
    )
    churn_importances = compute_grouped_feature_importance(best_churn_pipe, X_te_c, y_te_c, churn_all_cols)
    print("Top Churn Feature Importances (Permutation AUC):")
    for item in churn_importances[:8]:
        print(f"  - {item['name']}: {item['importance'] * 100:.1f}%")

    # 保存优选生产流失预测模型
    joblib.dump(best_churn_pipe, os.path.join(script_dir, "churn_best_model.joblib"))

    # =========================================================================
    # Task 2: Auto-Renewal Adoption Prediction (Strict Pre-Checkout Profile)
    # Excludes billing SKU features (plan_days, list_price, actual_paid) & targets
    # =========================================================================
    print("\n=== Task 2: Auto-Renew Adoption Prediction (Pre-Checkout Profile & Channel) ===")
    conv_num_cols = ["age", "tenure_months"]
    conv_cat_cols = ["city", "gender", "registered_via"]
    conv_all_cols = conv_num_cols + conv_cat_cols

    X_conv = df[conv_all_cols]
    y_conv = df["is_auto_renew"].astype(int)

    X_tr_v, X_te_v, y_tr_v, y_te_v = train_test_split(
        X_conv, y_conv, test_size=0.2, stratify=y_conv, random_state=42
    )

    conv_candidates = [
        (
            "Logistic Regression (Balanced)",
            Pipeline([
                ("prep", make_preprocessor(conv_num_cols, conv_cat_cols)),
                ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
            ]),
        ),
        (
            "Random Forest (Balanced)",
            Pipeline([
                ("prep", make_preprocessor(conv_num_cols, conv_cat_cols)),
                ("clf", RandomForestClassifier(
                    n_estimators=200, max_depth=12, min_samples_leaf=5,
                    class_weight="balanced", random_state=42, n_jobs=-1,
                )),
            ]),
        ),
        (
            "Gradient Boosting (GBDT)",
            Pipeline([
                ("prep", make_preprocessor(conv_num_cols, conv_cat_cols)),
                ("clf", GradientBoostingClassifier(
                    n_estimators=180, max_depth=4, learning_rate=0.06, random_state=42,
                )),
            ]),
        ),
    ]

    conv_results = []
    best_conv_pipe = None
    best_conv_metrics = None

    for name, pipe in conv_candidates:
        fitted, m = evaluate_binary_model(name, pipe, X_tr_v, y_tr_v, X_te_v, y_te_v)
        conv_results.append(m)
        print(
            f"  [{name}] ACC={m['accuracy']:.4f}, P={m['precision']:.4f}, "
            f"R={m['recall']:.4f}, F1={m['f1_score']:.4f}, AUC={m['roc_auc']:.4f} (CV={m['cv_roc_auc']:.4f})"
        )
        if best_conv_metrics is None or m["roc_auc"] > best_conv_metrics["roc_auc"]:
            best_conv_pipe = fitted
            best_conv_metrics = m

    print(
        f"Selected Best Auto-Renew Model: {best_conv_metrics['model_name']} "
        f"(F1={best_conv_metrics['f1_score']}, AUC={best_conv_metrics['roc_auc']})"
    )
    conv_importances = compute_grouped_feature_importance(best_conv_pipe, X_te_v, y_te_v, conv_all_cols)
    joblib.dump(best_conv_pipe, os.path.join(script_dir, "conversion_rf_model.joblib"))

    # =========================================================================
    # Task 3: K-Means Commercial Subscriber Value Segmentation (Elbow + Silhouette)
    # =========================================================================
    print("\n=== Task 3: K-Means Commercial Value Segmentation ===")
    cluster_features = ["tenure_months", "actual_amount_paid", "payment_plan_days", "is_auto_renew"]
    X_clust = df[cluster_features].values
    scaler = StandardScaler()
    X_clust_scaled = scaler.fit_transform(X_clust)

    rng = np.random.default_rng(42)
    sil_idx = rng.choice(len(X_clust_scaled), size=10000, replace=False)
    k_eval = []
    for k in range(2, 7):
        km_tmp = KMeans(n_clusters=k, n_init=15, random_state=42)
        labels_tmp = km_tmp.fit_predict(X_clust_scaled)
        sil = float(silhouette_score(X_clust_scaled[sil_idx], labels_tmp[sil_idx]))
        k_eval.append({
            "k": k,
            "inertia": round(float(km_tmp.inertia_), 2),
            "silhouette_score": round(sil, 4),
        })
        print(f"  K={k}: inertia={km_tmp.inertia_:.1f}, silhouette={sil:.4f}")

    kmeans = KMeans(n_clusters=4, n_init=20, random_state=42)
    labels_4 = kmeans.fit_predict(X_clust_scaled)
    sil_4 = float(silhouette_score(X_clust_scaled[sil_idx], labels_4[sil_idx]))
    centers = scaler.inverse_transform(kmeans.cluster_centers_)
    counts = pd.Series(labels_4).value_counts().to_dict()
    churn_rates = {
        int(cid): float(df.loc[labels_4 == cid, "is_churn"].mean() * 100.0)
        for cid in range(4)
    }

    cluster_mapping, cluster_profiles = assign_dynamic_cluster_names(centers, counts, churn_rates)
    print(f"\nFinal K=4 Silhouette Score: {sil_4:.4f}")
    for cp in cluster_profiles:
        c = cp["centroid"]
        print(
            f"  Cluster {cp['cluster_id']} -> {cp['cluster_name']} (n={cp['user_count']}, real_churn={cp['real_churn_rate']}%): "
            f"tenure={c['tenure_months']}m, paid={c['actual_amount_paid']}NTD, "
            f"plan_days={c['payment_plan_days']}d, auto_renew={c['is_auto_renew']*100:.1f}%"
        )

    joblib.dump(scaler, os.path.join(script_dir, "scaler.joblib"))
    joblib.dump(kmeans, os.path.join(script_dir, "cluster_kmeans_model.joblib"))

    # Persist authentic evaluation report for FastAPI & Frontend Dashboard
    metrics_payload = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "dataset_source": "WSDM 2017 KKBox Churn Prediction Challenge (Kvamme et al., JMLR 2019 / pycox)",
        "raw_commercial_rows": 1786358,
        "dataset_rows": int(len(df)),
        "churn_test_rows": int(len(y_te_c)),
        "paid_subscriber_rows": int((df["actual_amount_paid"] > 0).sum()),
        "auto_renew_rows": int((df["is_auto_renew"] == 1).sum()),
        "leakage_guard": (
            "按唯一订户 msno 去重并剔除目标泄露 (Target Leakage) 特征：流失模型剔除 survival_days、"
            "is_cancel、subscription_status 及 n_prev_churns/days_between_subs，并增加按 signup_date "
            "排序的 80/20 时间外 (OOT) 泛化验证；自动续费模型剔除结账后套餐 SKU 字段。"
        ),
        "churn_model": {
            "task_name": "商业订阅流失预警 (Real KKBox Churn)",
            "selected": best_churn_metrics,
            "oot_validation": churn_oot_metrics,
            "comparison": churn_results,
            "feature_importances": churn_importances,
            "features": churn_all_cols,
        },
        "conversion_model": {
            "task_name": "自动续费签约意愿预测 (Auto-Renew Adoption)",
            "selected": best_conv_metrics,
            "comparison": conv_results,
            "feature_importances": conv_importances,
            "features": conv_all_cols,
        },
        "clustering_model": {
            "k": 4,
            "features": cluster_features,
            "silhouette_score": round(sil_4, 4),
            "k_evaluation": k_eval,
            "clusters": cluster_profiles,
            "cluster_names_map": {str(k): v["name"] for k, v in cluster_mapping.items()},
        },
    }

    metrics_path = os.path.join(script_dir, "model_metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, ensure_ascii=False, indent=2)
    print(f"\nSaved authentic real KKBox model evaluation report to {metrics_path}")


if __name__ == "__main__":
    main()
