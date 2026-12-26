"""
Distributed PySpark 3.5 MLlib Training & Benchmarking Script (Real WSDM KKBox Data)
====================================================================================
使用真正的分布式计算引擎 PySpark MLlib (StringIndexer + OneHotEncoder + VectorAssembler
+ StandardScaler + Pipeline) 在 50,000 名真实 WSDM KKBox 商业订阅用户上实现：
1. 商业订阅流失预警分布式多模型对比：LogisticRegression vs RandomForestClassifier vs GBTClassifier
   （严格零泄露：剔除 survival_days, is_cancel, n_prev_churns, days_between_subs）
2. 自动续费签约意愿分布式预测 (GBTClassifier，仅用结账前用户画像与获客渠道)
3. 分布式 K-Means 商业价值聚类（K=2..6 轮廓系数 Silhouette 与 WSSSE 评估）

注：所有分类 F1 均统一计算正类二分类 F1 (2*P*R/(P+R))，与 Scikit-learn 评测口径 100% 一致！
"""

import json
import os
import time
from datetime import datetime

from pyspark.ml import Pipeline
from pyspark.ml.classification import (
    GBTClassifier,
    LogisticRegression,
    RandomForestClassifier,
)
from pyspark.ml.clustering import KMeans
from pyspark.ml.evaluation import (
    BinaryClassificationEvaluator,
    ClusteringEvaluator,
    MulticlassClassificationEvaluator,
)
from pyspark.ml.feature import (
    OneHotEncoder,
    StandardScaler,
    StringIndexer,
    VectorAssembler,
)
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, lit, round as spark_round, when


def evaluate_spark_classifier(name, pipeline, train_df, test_df):
    t0 = time.time()
    model = pipeline.fit(train_df)
    train_sec = round(time.time() - t0, 2)

    preds = model.transform(test_df)
    auc_eval = BinaryClassificationEvaluator(labelCol="label", metricName="areaUnderROC")
    acc_eval = MulticlassClassificationEvaluator(labelCol="label", predictionCol="prediction", metricName="accuracy")
    prec_eval = MulticlassClassificationEvaluator(labelCol="label", predictionCol="prediction", metricName="precisionByLabel", metricLabel=1.0)
    rec_eval = MulticlassClassificationEvaluator(labelCol="label", predictionCol="prediction", metricName="recallByLabel", metricLabel=1.0)

    acc = float(acc_eval.evaluate(preds))
    prec = float(prec_eval.evaluate(preds))
    rec = float(rec_eval.evaluate(preds))
    bin_f1 = (2.0 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
    auc = float(auc_eval.evaluate(preds))

    metrics = {
        "engine": "PySpark MLlib",
        "model_name": name,
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1_score": round(bin_f1, 4),
        "roc_auc": round(auc, 4),
        "train_seconds": train_sec,
    }
    return model, metrics


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.environ.get(
        "CSV_PATH",
        os.path.join(script_dir, "kkbox_real_user_behavior_50000_rows.csv"),
    )
    if not os.path.exists(csv_path):
        csv_path = "/app/kkbox_real_user_behavior_50000_rows.csv"

    master = os.environ.get("SPARK_MASTER", "local[*]")
    print(f"Starting PySpark MLlib Session on Real KKBox Data (master={master})...")
    spark = (
        SparkSession.builder.appName("KKBox-Real-PySpark-MLlib-Benchmark")
        .master(master)
        .config("spark.driver.memory", "2g")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")

    df = spark.read.csv(csv_path, header=True, inferSchema=True)

    # Spark SQL 分布式特征工程
    df = (
        df.withColumn("tenure_months", spark_round(col("tenure_days") / 30.4375, 2))
        .withColumn(
            "discount_rate",
            when(col("plan_list_price") > 0, spark_round(col("discount_amount") / col("plan_list_price"), 4)).otherwise(lit(0.0)),
        )
        .withColumn(
            "price_per_day",
            when(col("payment_plan_days") > 0, spark_round(col("actual_amount_paid") / col("payment_plan_days"), 3)).otherwise(lit(0.0)),
        )
        .na.fill({"tenure_months": 12.0, "discount_rate": 0.0, "price_per_day": 0.0})
    )
    df.cache()

    # =========================================================================
    # 1. Distributed Churn Prediction (Strict Zero Leakage)
    # =========================================================================
    print("\n=== PySpark MLlib: Real KKBox Churn Prediction (LR vs RF vs GBT) ===")
    churn_df = df.withColumn("label", col("is_churn").cast("double"))
    cat_cols = ["city", "gender", "registered_via", "subscription_type"]
    num_cols = [
        "age", "tenure_months", "payment_plan_days", "plan_list_price",
        "actual_amount_paid", "discount_amount", "discount_rate",
        "price_per_day", "is_auto_renew",
    ]

    indexers = [StringIndexer(inputCol=c, outputCol=f"{c}_idx", handleInvalid="keep") for c in cat_cols]
    encoders = [OneHotEncoder(inputCol=f"{c}_idx", outputCol=f"{c}_ohe") for c in cat_cols]
    assembler = VectorAssembler(inputCols=num_cols + [f"{c}_ohe" for c in cat_cols], outputCol="raw_features")
    scaler = StandardScaler(inputCol="raw_features", outputCol="features", withMean=False, withStd=True)
    base_stages = indexers + encoders + [assembler, scaler]

    train_c, test_c = churn_df.randomSplit([0.8, 0.2], seed=42)
    train_c.cache()
    test_c.cache()

    spark_churn_models = [
        ("Spark MLlib LogisticRegression", LogisticRegression(featuresCol="features", labelCol="label", maxIter=50)),
        ("Spark MLlib RandomForest", RandomForestClassifier(featuresCol="features", labelCol="label", numTrees=80, maxDepth=10, seed=42)),
        ("Spark MLlib GBTClassifier", GBTClassifier(featuresCol="features", labelCol="label", maxIter=60, maxDepth=5, seed=42)),
    ]

    churn_metrics = []
    for name, clf in spark_churn_models:
        pipe = Pipeline(stages=base_stages + [clf])
        _, m = evaluate_spark_classifier(name, pipe, train_c, test_c)
        churn_metrics.append(m)
        print(
            f"  [{name}] ACC={m['accuracy']:.4f}, P={m['precision']:.4f}, "
            f"R={m['recall']:.4f}, F1={m['f1_score']:.4f}, AUC={m['roc_auc']:.4f}, Time={m['train_seconds']}s"
        )

    # =========================================================================
    # 2. Distributed Auto-Renew Adoption Prediction (Pre-Checkout Profile)
    # =========================================================================
    print("\n=== PySpark MLlib: Auto-Renew Adoption Prediction (GBT) ===")
    ar_df = df.withColumn("label", col("is_auto_renew").cast("double"))
    ar_cat = ["city", "gender", "registered_via"]
    ar_num = ["age", "tenure_months"]
    ar_stages = (
        [StringIndexer(inputCol=c, outputCol=f"{c}_idx2", handleInvalid="keep") for c in ar_cat]
        + [OneHotEncoder(inputCol=f"{c}_idx2", outputCol=f"{c}_ohe2") for c in ar_cat]
        + [VectorAssembler(inputCols=ar_num + [f"{c}_ohe2" for c in ar_cat], outputCol="features")]
    )
    train_v, test_v = ar_df.randomSplit([0.8, 0.2], seed=42)
    _, conv_m = evaluate_spark_classifier(
        "Spark MLlib GBTClassifier (Auto-Renew)",
        Pipeline(stages=ar_stages + [GBTClassifier(featuresCol="features", labelCol="label", maxIter=60, maxDepth=5, seed=42)]),
        train_v,
        test_v,
    )
    print(
        f"  [Auto-Renew GBT] ACC={conv_m['accuracy']:.4f}, P={conv_m['precision']:.4f}, "
        f"R={conv_m['recall']:.4f}, F1={conv_m['f1_score']:.4f}, AUC={conv_m['roc_auc']:.4f}"
    )

    # =========================================================================
    # 3. Distributed K-Means Commercial Segmentation (K=2..6 Silhouette)
    # =========================================================================
    print("\n=== PySpark MLlib: K-Means Commercial Segmentation ===")
    clust_cols = ["tenure_months", "actual_amount_paid", "payment_plan_days", "is_auto_renew"]
    c_assembler = VectorAssembler(inputCols=clust_cols, outputCol="c_raw")
    c_scaler = StandardScaler(inputCol="c_raw", outputCol="c_features", withMean=True, withStd=True)
    c_prep = Pipeline(stages=[c_assembler, c_scaler]).fit(df)
    c_df = c_prep.transform(df).select("c_features").cache()

    clust_eval = ClusteringEvaluator(featuresCol="c_features", metricName="silhouette")
    k_results = []
    for k in range(2, 7):
        km = KMeans(featuresCol="c_features", k=k, seed=42, maxIter=30)
        km_model = km.fit(c_df)
        pred_c = km_model.transform(c_df)
        sil = float(clust_eval.evaluate(pred_c))
        wssse = float(km_model.summary.trainingCost)
        k_results.append({"k": k, "wssse": round(wssse, 2), "silhouette": round(sil, 4)})
        print(f"  Spark KMeans K={k}: WSSSE={wssse:.1f}, Silhouette={sil:.4f}")

    report = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "dataset_source": "WSDM 2017 KKBox Churn Prediction Challenge (50,000 Real Subscribers)",
        "spark_version": spark.version,
        "master": master,
        "churn_comparison": churn_metrics,
        "conversion_gbt": conv_m,
        "kmeans_evaluation": k_results,
    }
    out_path = os.path.join(script_dir, "spark_mllib_metrics.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"\nSaved authentic PySpark MLlib benchmark report to {out_path}")

    spark.stop()


if __name__ == "__main__":
    main()
