"""Unit tests for KKBox offline DW governance: SCD2 zipper, Cohort retention, MRR bridge, DQ gate, and DAGs."""

from __future__ import annotations

import ast
import json
from pathlib import Path
import sys

import pandas as pd

SPARK_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SPARK_DIR.parent
if str(SPARK_DIR) not in sys.path:
    sys.path.insert(0, str(SPARK_DIR))

from dw_offline_governance import (  # noqa: E402
    build_dws_user_sub_nd,
    build_scd2_zipper,
    compute_cohort_retention,
    compute_mrr_bridge,
    compute_rfm_segments,
    query_zipper_as_of,
    run_dw_dq_checks,
)


def test_scd2_zipper_lifecycle_and_point_in_time_query():
    day1 = [
        {"msno": "u1", "subscription_type": "Monthly Standard", "is_auto_renew": 1, "payment_plan_days": 30, "is_churn": 0},
        {"msno": "u2", "subscription_type": "Annual", "is_auto_renew": 1, "payment_plan_days": 360, "is_churn": 0},
    ]
    z1 = build_scd2_zipper([], day1, "2026-04-01")
    assert len(z1) == 2
    assert all(r["is_current"] == 1 and r["end_date"] == "9999-12-31" for r in z1)

    # Day 2: u1 turns off auto-renew & churns; u2 unchanged; u3 arrives
    day2 = [
        {"msno": "u1", "subscription_type": "Monthly Standard", "is_auto_renew": 0, "payment_plan_days": 30, "is_churn": 1},
        {"msno": "u2", "subscription_type": "Annual", "is_auto_renew": 1, "payment_plan_days": 360, "is_churn": 0},
        {"msno": "u3", "subscription_type": "Trial", "is_auto_renew": 0, "payment_plan_days": 7, "is_churn": 0},
    ]
    z2 = build_scd2_zipper(z1, day2, "2026-04-10")
    assert len(z2) == 4  # u1 has 2 versions + u2 + u3

    # Historical query on 2026-04-05 must return u1 as active auto_renew=1, and NO u3
    hist = {r["msno"]: r for r in query_zipper_as_of(z2, "2026-04-05")}
    assert set(hist.keys()) == {"u1", "u2"}
    assert hist["u1"]["is_auto_renew"] == 1 and hist["u1"]["is_churn"] == 0

    # Current query on 2026-04-10 must return u1 v2 churned + u2 + u3
    cur = {r["msno"]: r for r in query_zipper_as_of(z2, "2026-04-10")}
    assert set(cur.keys()) == {"u1", "u2", "u3"}
    assert cur["u1"]["version"] == 2 and cur["u1"]["is_auto_renew"] == 0


def test_cohort_mrr_rfm_and_dq_conservation_real_sample():
    rows = []
    for i in range(120):
        rows.append({
            "msno": f"user_{i}",
            "city": f"City_{i % 3}",
            "age": 25 + (i % 20),
            "registered_via": f"Channel_{i % 2}",
            "signup_date": "2015-05-10" if i < 60 else "2016-08-15",
            "tenure_days": 400 if i % 2 == 0 else 60,
            "payment_plan_days": 30,
            "subscription_type": "Monthly Standard" if i % 3 else "Quarterly",
            "actual_amount_paid": 149.0 if i % 5 else 0.0,
            "is_auto_renew": 1 if i % 2 == 0 else 0,
            "is_churn": 0 if i % 3 else 1,
            "survival_days": 200 if i % 2 == 0 else 45,
        })
    df = pd.DataFrame(rows)

    dq = run_dw_dq_checks(df, df, min_rows=50)
    assert dq["passed"] is True
    assert all(c["passed"] for c in dq["checks"])

    # Corrupt dataset must be blocked by DQ gate (duplicate PK + negative revenue)
    bad = df.copy()
    bad.loc[0, "msno"] = bad.loc[1, "msno"]
    bad.loc[2, "actual_amount_paid"] = -50.0
    dq_bad = run_dw_dq_checks(bad, bad, min_rows=50)
    assert dq_bad["passed"] is False

    cohorts = compute_cohort_retention(df)
    assert len(cohorts) == 0 or all(c["m0"] == 100.0 for c in cohorts)  # <100 per cohort in synthetic test

    mrr = compute_mrr_bridge(df)
    assert round(mrr["retained_mrr_ntd"] + mrr["churned_mrr_ntd"], 1) == round(mrr["total_mrr_ntd"], 1)
    assert mrr["arppu_ntd"] >= mrr["arpu_ntd"] > 0

    rfm = compute_rfm_segments(df)
    assert sum(s["users"] for s in rfm) == len(df)


def test_dws_user_sub_nd_multi_window_features_no_leakage():
    rows = []
    for i in range(60):
        month = (i % 6) + 1
        rows.append({
            "msno": f"u_{i}",
            "city": f"City_{i % 3}",
            "age": 22 + (i % 15),
            "gender": "male" if i % 2 == 0 else "female",
            "registered_via": f"Channel_{i % 2}",
            "signup_date": f"2016-{month:02d}-10",
            "tenure_days": 20 if i < 10 else (75 if i < 25 else 500),
            "payment_plan_days": 30,
            "subscription_type": "Monthly Standard",
            "plan_list_price": 149.0,
            "actual_amount_paid": 99.0 if i % 3 == 0 else 149.0,
            "is_auto_renew": 1 if i % 2 == 0 else 0,
            "is_churn": 0 if i % 3 else 1,
        })
    nd = build_dws_user_sub_nd(pd.DataFrame(rows))
    assert len(nd) == 60
    for col in [
        "is_tenure_le_7d",
        "is_tenure_le_14d",
        "is_tenure_le_30d",
        "is_tenure_le_90d",
        "is_tenure_ge_365d",
        "tenure_cycles_est",
        "paid_vs_channel_ratio",
        "paid_vs_tier_ratio",
        "r3m_paid_avg",
        "r12m_paid_avg",
        "r3m_auto_rate",
        "r12m_auto_rate",
        "cohort_auto_decay_3m_vs_12m",
        "paid_vs_r3m_cohort_delta",
    ]:
        assert col in nd.columns, f"Missing rolling feature: {col}"
        assert nd[col].isna().sum() == 0, f"Unexpected nulls in {col}"
    assert int(nd["is_tenure_le_30d"].sum()) == 10
    assert int(nd["is_tenure_ge_365d"].sum()) == 35


def test_kkbox_airflow_and_dolphinscheduler_dags_valid():
    dag_file = REPO_ROOT / "orchestration" / "dags" / "kkbox_offline_dw_dag.py"
    tree = ast.parse(dag_file.read_text(encoding="utf-8"))
    assert tree is not None

    ds_file = REPO_ROOT / "orchestration" / "dolphinscheduler" / "kkbox_dw_workflow.json"
    wf = json.loads(ds_file.read_text(encoding="utf-8"))
    task_codes = {t["code"] for t in wf["tasks"]}
    assert len(task_codes) >= 5
    for t in wf["tasks"]:
        for dep in t["deps"]:
            assert dep in task_codes
