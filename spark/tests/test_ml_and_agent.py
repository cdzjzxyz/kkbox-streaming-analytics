import os
import sys

from fastapi.testclient import TestClient

SPARK_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SPARK_DIR not in sys.path:
    sys.path.insert(0, SPARK_DIR)

import ml_service  # noqa: E402
from ai_agent import KKBoxAnalyticsAgent  # noqa: E402


def test_ml_service_health_and_metrics():
    with TestClient(ml_service.app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body.get("status") == "healthy"
        assert body["models_loaded"]["churn_model"] is True

        m_resp = client.get("/model_metrics")
        assert m_resp.status_code == 200
        metrics = m_resp.json()
        assert "churn_model" in metrics


def test_ml_service_churn_prediction_and_attribution():
    with TestClient(ml_service.app) as client:
        payload = {
            "age": 29,
            "tenure_months": 18.0,
            "payment_plan_days": 30,
            "plan_list_price": 149,
            "actual_amount_paid": 149,
            "is_auto_renew": 1,
            "city": "City_13",
            "gender": "male",
            "registered_via": "Channel_7",
            "subscription_type": "Monthly Standard",
        }
        resp = client.post("/predict_churn", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        prob = data.get("churn_risk_probability")
        assert prob is not None
        assert 0.0 <= float(prob) <= 1.0
        assert isinstance(data.get("local_attribution"), list)


def test_kkbox_agent_tool_execution_es_first_and_fallback():
    ml_service.load_artifacts()

    def dummy_predictor(payload):
        return {"churn_risk_probability": 0.42, "risk_level": "Medium", "input": payload}

    agent = KKBoxAnalyticsAgent(
        csv_path=ml_service.DATASET_CSV_PATH,
        metrics_getter=lambda: ml_service.state.get("metrics", {}),
        churn_predictor=dummy_predictor,
    )

    kpi = agent.execute_tool("get_platform_kpi_summary", {})
    assert kpi.get("matched_users", 0) > 0
    assert kpi.get("data_source") in ("elasticsearch", "csv_fallback")
    assert 0.0 <= kpi["churn_rate_pct"] <= 100.0
    assert "top_channels" in kpi

    ch7 = agent.execute_tool("get_platform_kpi_summary", {"registered_via": "Channel_7"})
    assert ch7.get("matched_users", 0) > 0
    assert ch7["auto_renew_rate_pct"] > 50.0

    pred = agent.execute_tool("predict_subscriber_churn", {"age": 30, "tenure_months": 12, "is_auto_renew": 0})
    assert pred["churn_risk_probability"] == 0.42

    report = agent.execute_tool("get_model_evaluation_report", {})
    assert "selected_model" in report


def test_ml_service_ai_chat_endpoint():
    with TestClient(ml_service.app) as client:
        resp = client.post("/ai/chat", json={"message": "对比一下各注册渠道的自动续费率和流失率"})
        assert resp.status_code == 200
        body = resp.json()
        assert body.get("reply")
        assert isinstance(body.get("trace"), list)
        assert "| 注册渠道 |" in body["reply"]


def test_llm_config_compatible_with_finsight_agent(monkeypatch):
    from ai_agent import normalize_chat_completions_url, resolve_llm_config

    assert normalize_chat_completions_url("https://api.deepseek.com") == "https://api.deepseek.com/chat/completions"
    assert (
        normalize_chat_completions_url("https://api.siliconflow.cn/v1/")
        == "https://api.siliconflow.cn/v1/chat/completions"
    )
    assert (
        normalize_chat_completions_url("https://api.deepseek.com/chat/completions")
        == "https://api.deepseek.com/chat/completions"
    )

    monkeypatch.setenv("LLM_API_KEY", "sk-test-shared-key")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.siliconflow.cn/v1")
    monkeypatch.setenv("LLM_MODEL", "deepseek-ai/DeepSeek-V4.1-Flash")
    key, url, model = resolve_llm_config()
    assert key == "sk-test-shared-key"
    assert url == "https://api.siliconflow.cn/v1/chat/completions"
    assert model == "deepseek-ai/DeepSeek-V4.1-Flash"
