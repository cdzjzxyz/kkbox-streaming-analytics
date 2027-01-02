from contextlib import asynccontextmanager
from typing import Dict, List, Optional
import json
import os

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import joblib
import pandas as pd

from ai_agent import KKBoxAnalyticsAgent

MODEL_DIR = os.path.dirname(os.path.abspath(__file__))
CHURN_BEST_MODEL_PATH = os.path.join(MODEL_DIR, "churn_best_model.joblib")
CHURN_MODEL_PATH = os.path.join(MODEL_DIR, "churn_rf_model.joblib")
CONV_MODEL_PATH = os.path.join(MODEL_DIR, "conversion_rf_model.joblib")
KMEANS_MODEL_PATH = os.path.join(MODEL_DIR, "cluster_kmeans_model.joblib")
SCALER_PATH = os.path.join(MODEL_DIR, "scaler.joblib")
METRICS_PATH = os.path.join(MODEL_DIR, "model_metrics.json")
SPARK_METRICS_PATH = os.path.join(MODEL_DIR, "spark_mllib_metrics.json")
DATASET_CSV_PATH = os.path.join(MODEL_DIR, "kkbox_real_user_behavior_50000_rows.csv")

ANCHOR_DATE = pd.Timestamp("2017-03-31")

CHURN_FEATURE_COLS = [
    "age", "tenure_months", "payment_plan_days", "plan_list_price",
    "actual_amount_paid", "discount_amount", "discount_rate",
    "price_per_day", "is_auto_renew", "city", "gender",
    "registered_via", "subscription_type",
]

FEATURE_ZH_LABELS = {
    "is_auto_renew": "自动续费开关",
    "payment_plan_days": "订阅套餐周期(天)",
    "registered_via": "注册获客渠道",
    "tenure_months": "账号在网时长(月)",
    "plan_list_price": "套餐标价(NTD)",
    "price_per_day": "日均订阅单价",
    "actual_amount_paid": "实付订阅金额(NTD)",
    "subscription_type": "套餐层级类型",
    "city": "所在城市区域",
    "age": "用户年龄",
    "discount_rate": "促销折扣比例",
    "discount_amount": "优惠折扣金额",
    "gender": "用户性别",
}

DEFAULT_BASELINE_ROW = {
    "age": 28,
    "tenure_months": 24.0,
    "payment_plan_days": 30,
    "plan_list_price": 149,
    "actual_amount_paid": 149,
    "discount_amount": 0,
    "discount_rate": 0.0,
    "price_per_day": 4.967,
    "is_auto_renew": 1,
    "city": "City_13",
    "gender": "male",
    "registered_via": "Channel_9",
    "subscription_type": "Monthly Standard",
}

state = {
    "churn_model": None,
    "conv_model": None,
    "kmeans_model": None,
    "scaler": None,
    "metrics": {},
    "spark_metrics": None,
    "cluster_names": {},
    "cluster_descriptions": {},
    "background_df": None,
    "baseline_churn_prob": 0.7554,
}


def load_artifacts():
    try:
        if os.path.exists(CHURN_BEST_MODEL_PATH):
            state["churn_model"] = joblib.load(CHURN_BEST_MODEL_PATH)
        elif os.path.exists(CHURN_MODEL_PATH):
            state["churn_model"] = joblib.load(CHURN_MODEL_PATH)
        if os.path.exists(CONV_MODEL_PATH):
            state["conv_model"] = joblib.load(CONV_MODEL_PATH)
        if os.path.exists(KMEANS_MODEL_PATH):
            state["kmeans_model"] = joblib.load(KMEANS_MODEL_PATH)
        if os.path.exists(SCALER_PATH):
            state["scaler"] = joblib.load(SCALER_PATH)
        if os.path.exists(METRICS_PATH):
            with open(METRICS_PATH, "r", encoding="utf-8") as f:
                metrics = json.load(f)
            state["metrics"] = metrics
            clusters = metrics.get("clustering_model", {}).get("clusters", [])
            state["cluster_names"] = {int(c["cluster_id"]): c["cluster_name"] for c in clusters}
            state["cluster_descriptions"] = {int(c["cluster_id"]): c.get("description", "") for c in clusters}
        if os.path.exists(SPARK_METRICS_PATH):
            with open(SPARK_METRICS_PATH, "r", encoding="utf-8") as f:
                state["spark_metrics"] = json.load(f)
        # 采样真实背景分布（30名分层抽样订户），用于单样本介入期望归因 (Interventional Marginal Attribution)
        if os.path.exists(DATASET_CSV_PATH):
            df_ref = pd.read_csv(DATASET_CSV_PATH)
            if "tenure_days" in df_ref.columns:
                df_ref["tenure_months"] = (df_ref["tenure_days"].astype(float) / 30.4375).round(2)
            df_ref["discount_amount"] = (df_ref["plan_list_price"] - df_ref["actual_amount_paid"]).clip(lower=0)
            df_ref["discount_rate"] = df_ref.apply(
                lambda r: round(r["discount_amount"] / r["plan_list_price"], 4) if r["plan_list_price"] > 0 else 0.0, axis=1
            )
            df_ref["price_per_day"] = df_ref.apply(
                lambda r: round(r["actual_amount_paid"] / r["payment_plan_days"], 3) if r["payment_plan_days"] > 0 else 0.0, axis=1
            )
            bg = df_ref[CHURN_FEATURE_COLS].sample(n=min(30, len(df_ref)), random_state=42).reset_index(drop=True)
            state["background_df"] = bg
            if state["churn_model"] is not None:
                state["baseline_churn_prob"] = float(state["churn_model"].predict_proba(bg)[:, 1].mean())
        print("Real KKBox ML artifacts loaded successfully.")
    except Exception as e:
        print(f"Error loading ML artifacts: {e}")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    load_artifacts()
    yield


app = FastAPI(title="KKBox Real Streaming ML Serving Service", version="3.0.0", lifespan=lifespan)


def resolve_tenure_months(tenure_days: Optional[int], tenure_months: Optional[float], signup_date: Optional[str]) -> float:
    if tenure_months is not None and tenure_months > 0:
        return round(float(tenure_months), 2)
    if tenure_days is not None and tenure_days > 0:
        return round(float(tenure_days) / 30.4375, 2)
    if signup_date:
        try:
            dt = pd.to_datetime(signup_date, errors="coerce")
            if not pd.isna(dt):
                days = max(1, int((ANCHOR_DATE - dt).days))
                return round(days / 30.4375, 2)
        except Exception:
            pass
    return 24.0


def infer_subscription_type(plan_days: int, actual_paid: int, provided: Optional[str]) -> str:
    if provided:
        return provided
    if actual_paid <= 0 or plan_days <= 7:
        return "Free/Trial"
    if plan_days <= 35:
        return "Monthly Standard"
    if plan_days <= 120:
        return "Quarterly/Mid-Term"
    if plan_days <= 240:
        return "Semi-Annual"
    return "Annual VIP"


class ChurnRequest(BaseModel):
    age: int = Field(..., ge=16, le=65)
    city: str = "City_13"
    gender: str = "male"
    registered_via: str = "Channel_9"
    payment_plan_days: int = Field(30, ge=0, le=450)
    plan_list_price: int = Field(149, ge=0, le=5000)
    actual_amount_paid: int = Field(149, ge=0, le=5000)
    is_auto_renew: int = Field(1, ge=0, le=1)
    subscription_type: Optional[str] = None
    tenure_days: Optional[int] = Field(None, ge=1)
    tenure_months: Optional[float] = Field(None, ge=0.1)
    signup_date: Optional[str] = None


class ConversionRequest(BaseModel):
    age: int = Field(..., ge=16, le=65)
    city: str = "City_13"
    gender: str = "male"
    registered_via: str = "Channel_9"
    tenure_days: Optional[int] = Field(None, ge=1)
    tenure_months: Optional[float] = Field(None, ge=0.1)
    signup_date: Optional[str] = None


class SegmentRequest(BaseModel):
    tenure_days: Optional[int] = Field(None, ge=1)
    tenure_months: Optional[float] = Field(None, ge=0.1)
    actual_amount_paid: float = Field(..., ge=0.0)
    payment_plan_days: int = Field(..., ge=0, le=450)
    is_auto_renew: int = Field(..., ge=0, le=1)
    signup_date: Optional[str] = None


def compute_local_attribution(model, user_row_dict: dict, user_prob: float) -> list:
    """
    基于真实背景分布的单样本局部边际归因 (Interventional Marginal Attribution)：
    对每个特征 j，将当前用户的第 j 维替换为背景分布中 30 名真实订户的取值，
    计算期望边际贡献 E[f(x) - f(x_{-j}, x'_j)]，准确刻画二值特征（如自动续费开关）的真实归因。
    """
    bg_df = state.get("background_df")
    if bg_df is None or bg_df.empty:
        bg_df = pd.DataFrame([DEFAULT_BASELINE_ROW])

    n_bg = len(bg_df)
    frames = []
    for col in CHURN_FEATURE_COLS:
        block = pd.DataFrame([user_row_dict] * n_bg)
        block[col] = bg_df[col].values
        frames.append(block)

    batch_df = pd.concat(frames, ignore_index=True)
    all_probs = model.predict_proba(batch_df)[:, 1]

    factors = []
    for idx, col in enumerate(CHURN_FEATURE_COLS):
        mean_alt_prob = float(all_probs[idx * n_bg : (idx + 1) * n_bg].mean())
        delta = float(user_prob - mean_alt_prob)
        if abs(delta) < 0.005:
            continue
        display_val = user_row_dict[col]
        if col == "is_auto_renew":
            display_val = "开启" if int(display_val) == 1 else "关闭"
        factors.append({
            "feature": col,
            "name": FEATURE_ZH_LABELS.get(col, col),
            "value": display_val,
            "impact": round(delta, 4),
            "impact_pct": round(delta * 100.0, 1),
            "direction": "推高流失风险" if delta > 0 else "降低流失风险",
        })
    factors.sort(key=lambda x: abs(x["impact"]), reverse=True)
    return factors[:5]


@app.post("/predict_churn")
def predict_churn(req: ChurnRequest):
    model = state["churn_model"]
    if model is None:
        raise HTTPException(status_code=503, detail="Churn model not loaded. Run spark_ml_train.py first.")

    tenure_m = resolve_tenure_months(req.tenure_days, req.tenure_months, req.signup_date)
    discount_amt = max(0, int(req.plan_list_price) - int(req.actual_amount_paid))
    discount_rate = round(discount_amt / req.plan_list_price, 4) if req.plan_list_price > 0 else 0.0
    price_per_day = round(req.actual_amount_paid / req.payment_plan_days, 3) if req.payment_plan_days > 0 else 0.0
    sub_type = infer_subscription_type(req.payment_plan_days, req.actual_amount_paid, req.subscription_type)

    row_dict = {
        "age": req.age,
        "tenure_months": tenure_m,
        "payment_plan_days": req.payment_plan_days,
        "plan_list_price": req.plan_list_price,
        "actual_amount_paid": req.actual_amount_paid,
        "discount_amount": discount_amt,
        "discount_rate": discount_rate,
        "price_per_day": price_per_day,
        "is_auto_renew": req.is_auto_renew,
        "city": req.city,
        "gender": req.gender,
        "registered_via": req.registered_via,
        "subscription_type": sub_type,
    }
    row = pd.DataFrame([row_dict])

    prob = float(model.predict_proba(row)[0][1])
    selected_meta = state["metrics"].get("churn_model", {}).get("selected", {})
    threshold = float(selected_meta.get("decision_threshold", 0.5))
    prediction = 1 if prob >= threshold else 0
    risk_level = "High" if prob >= max(0.72, threshold + 0.2) else "Medium" if prob >= threshold else "Low"
    local_factors = compute_local_attribution(model, row_dict, prob)

    return {
        "churn_risk_probability": round(prob, 4),
        "baseline_probability": round(float(state.get("baseline_churn_prob", 0.7554)), 4),
        "decision_threshold": round(threshold, 4),
        "prediction": prediction,
        "risk_level": risk_level,
        "model_name": selected_meta.get("model_name", "Random Forest Churn Pipeline"),
        "local_attribution": local_factors,
    }


@app.post("/predict_conversion")
def predict_conversion(req: ConversionRequest):
    """预测用户开通自动续费订阅 (Auto-Renew Adoption) 的真实倾向概率。"""
    model = state["conv_model"]
    if model is None:
        raise HTTPException(status_code=503, detail="Auto-renew model not loaded. Run spark_ml_train.py first.")

    tenure_m = resolve_tenure_months(req.tenure_days, req.tenure_months, req.signup_date)
    row = pd.DataFrame([{
        "age": req.age,
        "tenure_months": tenure_m,
        "city": req.city,
        "gender": req.gender,
        "registered_via": req.registered_via,
    }])

    prob = float(model.predict_proba(row)[0][1])
    prediction = 1 if prob >= 0.5 else 0
    likelihood = "High" if prob >= 0.6 else "Medium" if prob >= 0.35 else "Low"

    return {
        "conversion_probability": round(prob, 4),
        "auto_renew_probability": round(prob, 4),
        "prediction": prediction,
        "likelihood": likelihood,
        "model_name": state["metrics"].get("conversion_model", {}).get("selected", {}).get("model_name", "Auto-Renew Pipeline"),
    }


@app.post("/predict_segment")
def predict_segment(req: SegmentRequest):
    kmeans = state["kmeans_model"]
    scaler = state["scaler"]
    if kmeans is None or scaler is None:
        raise HTTPException(status_code=503, detail="KMeans model or scaler not loaded.")

    tenure_m = resolve_tenure_months(req.tenure_days, req.tenure_months, req.signup_date)
    features = [[
        tenure_m,
        float(req.actual_amount_paid),
        float(req.payment_plan_days),
        float(req.is_auto_renew),
    ]]
    scaled = scaler.transform(features)
    cluster_id = int(kmeans.predict(scaled)[0])
    cluster_name = state["cluster_names"].get(cluster_id, f"用户分群 #{cluster_id}")
    cluster_desc = state["cluster_descriptions"].get(cluster_id, "")

    return {
        "cluster_id": cluster_id,
        "cluster_name": cluster_name,
        "cluster_description": cluster_desc,
    }


@app.get("/model_metrics")
def get_model_metrics():
    if not state["metrics"]:
        raise HTTPException(status_code=503, detail="model_metrics.json not found. Please run spark_ml_train.py.")
    payload = dict(state["metrics"])
    if state["spark_metrics"]:
        payload["spark_mllib_benchmark"] = state["spark_metrics"]
    return payload


class AiChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    history: Optional[List[Dict[str, str]]] = None


def _agent_predict_wrapper(payload: Dict) -> Dict:
    return predict_churn(ChurnRequest(**payload))


ai_agent = KKBoxAnalyticsAgent(
    csv_path=DATASET_CSV_PATH,
    metrics_getter=lambda: state.get("metrics", {}),
    churn_predictor=_agent_predict_wrapper,
)


@app.post("/ai/chat")
def ai_chat(req: AiChatRequest):
    return ai_agent.chat(req.message, req.history)


@app.post("/ai/chat/stream")
def ai_chat_stream(req: AiChatRequest):
    return StreamingResponse(
        ai_agent.chat_stream(req.message, req.history),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/dw/governance")
def dw_governance_summary():
    """Expose offline DW DQ reconciliation report, SCD2 zipper stats, Cohort retention, MRR bridge & RFM tiers."""
    dq_path = os.path.join(MODEL_DIR, "dw_dq_report.json")
    adv_path = os.path.join(MODEL_DIR, "dw_advanced_analytics.json")
    dq = {}
    adv = {}
    if os.path.exists(dq_path):
        with open(dq_path, "r", encoding="utf-8") as f:
            dq = json.load(f)
    if os.path.exists(adv_path):
        with open(adv_path, "r", encoding="utf-8") as f:
            adv = json.load(f)
    if not dq or not adv:
        from dw_offline_governance import generate_governance_artifacts
        dq, adv = generate_governance_artifacts()
    return {"dq_report": dq, "analytics": adv}


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "dataset_source": state["metrics"].get("dataset_source", "WSDM KKBox Real Commercial Dataset"),
        "models_loaded": {
            "churn_model": state["churn_model"] is not None,
            "conversion_model": state["conv_model"] is not None,
            "kmeans_model": state["kmeans_model"] is not None,
            "scaler": state["scaler"] is not None,
            "metrics_loaded": bool(state["metrics"]),
            "spark_benchmark_loaded": state["spark_metrics"] is not None,
        },
    }
