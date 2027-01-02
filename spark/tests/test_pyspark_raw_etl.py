"""Unit tests for native PySpark WSDM KKBox raw Parquet cleaning & input resolution."""

from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import pytest

SPARK_DIR = Path(__file__).resolve().parent.parent
if str(SPARK_DIR) not in sys.path:
    sys.path.insert(0, str(SPARK_DIR))

from pyspark.sql import SparkSession  # noqa: E402

import spark_etl_process as etl  # noqa: E402

EXPECTED_COLUMNS = [
    "user_id",
    "msno",
    "city",
    "age",
    "gender",
    "registered_via",
    "signup_date",
    "tenure_days",
    "payment_plan_days",
    "subscription_type",
    "plan_list_price",
    "actual_amount_paid",
    "discount_amount",
    "is_auto_renew",
    "is_cancel",
    "n_prev_churns",
    "days_between_subs",
    "survival_days",
    "is_churn",
    "subscription_status",
]


def test_resolve_input_source_prefers_parquet_and_falls_back_to_csv(tmp_path, monkeypatch):
    fake_parquet = tmp_path / "kkbox_wsdm_real.parquet"
    fake_parquet.write_text("placeholder", encoding="utf-8")

    monkeypatch.setenv("RAW_PARQUET_PATH", str(fake_parquet))
    kind, path = etl.resolve_input_source(str(SPARK_DIR))
    assert kind == "parquet"
    assert path == str(fake_parquet)

    monkeypatch.setenv("RAW_PARQUET_PATH", str(tmp_path / "missing.parquet"))
    kind2, path2 = etl.resolve_input_source(str(SPARK_DIR))
    assert kind2 == "csv"
    assert path2.endswith("kkbox_real_user_behavior_50000_rows.csv")


def test_clean_raw_kkbox_parquet_df_expm1_filter_and_window_dedup():
    spark = (
        SparkSession.builder.master("local[1]")
        .appName("kkbox-raw-parquet-etl-unit-test")
        .config("spark.ui.enabled", "false")
        .config("spark.sql.shuffle.partitions", "2")
        .getOrCreate()
    )
    try:
        rows = [
            # Valid subscriber u1 - earlier spell (should be dropped by Window dedup)
            {
                "msno": "u1_hash",
                "age_at_start": 28.0,
                "strange_age": 0,
                "city": 13.0,
                "registered_via": 7.0,
                "nan_days_since_reg_init": 0,
                "gender": "male",
                "log_payment_plan_days": math.log1p(30),
                "log_plan_list_price": math.log1p(149),
                "log_actual_amount_paid": math.log1p(149),
                "log_days_since_reg_init": math.log1p(120),
                "log_days_between_subs": math.log1p(0),
                "is_auto_renew": 1,
                "is_cancel": 0,
                "n_prev_churns": 0,
                "event_time": 90.0,
                "event_indicator": 0,
            },
            # Valid subscriber u1 - latest spell (higher n_prev_churns & tenure -> kept)
            {
                "msno": "u1_hash",
                "age_at_start": 29.0,
                "strange_age": 0,
                "city": 13.0,
                "registered_via": 7.0,
                "nan_days_since_reg_init": 0,
                "gender": "male",
                "log_payment_plan_days": math.log1p(30),
                "log_plan_list_price": math.log1p(149),
                "log_actual_amount_paid": math.log1p(99),
                "log_days_since_reg_init": math.log1p(365),
                "log_days_between_subs": math.log1p(5),
                "is_auto_renew": 1,
                "is_cancel": 0,
                "n_prev_churns": 1,
                "event_time": 180.0,
                "event_indicator": 0,
            },
            # Valid subscriber u2 - Annual VIP churned
            {
                "msno": "u2_hash",
                "age_at_start": 35.0,
                "strange_age": 0,
                "city": 1.0,
                "registered_via": 9.0,
                "nan_days_since_reg_init": 0,
                "gender": "female",
                "log_payment_plan_days": math.log1p(360),
                "log_plan_list_price": math.log1p(1788),
                "log_actual_amount_paid": math.log1p(1788),
                "log_days_since_reg_init": math.log1p(500),
                "log_days_between_subs": math.log1p(0),
                "is_auto_renew": 0,
                "is_cancel": 1,
                "n_prev_churns": 0,
                "event_time": 45.0,
                "event_indicator": 1,
            },
            # Invalid: strange_age == 1 -> must be filtered out
            {
                "msno": "u3_bad_age",
                "age_at_start": 25.0,
                "strange_age": 1,
                "city": 13.0,
                "registered_via": 7.0,
                "nan_days_since_reg_init": 0,
                "gender": "male",
                "log_payment_plan_days": math.log1p(30),
                "log_plan_list_price": math.log1p(149),
                "log_actual_amount_paid": math.log1p(149),
                "log_days_since_reg_init": math.log1p(100),
                "log_days_between_subs": math.log1p(0),
                "is_auto_renew": 1,
                "is_cancel": 0,
                "n_prev_churns": 0,
                "event_time": 60.0,
                "event_indicator": 0,
            },
            # Invalid: unknown gender -> must be filtered out
            {
                "msno": "u4_bad_gender",
                "age_at_start": 25.0,
                "strange_age": 0,
                "city": 13.0,
                "registered_via": 7.0,
                "nan_days_since_reg_init": 0,
                "gender": "unknown",
                "log_payment_plan_days": math.log1p(30),
                "log_plan_list_price": math.log1p(149),
                "log_actual_amount_paid": math.log1p(149),
                "log_days_since_reg_init": math.log1p(100),
                "log_days_between_subs": math.log1p(0),
                "is_auto_renew": 1,
                "is_cancel": 0,
                "n_prev_churns": 0,
                "event_time": 60.0,
                "event_indicator": 0,
            },
        ]

        raw_df = spark.createDataFrame(rows)
        cleaned = etl.clean_raw_kkbox_parquet_df(raw_df)
        assert cleaned.columns == EXPECTED_COLUMNS

        result = {r["msno"]: r.asDict() for r in cleaned.collect()}
        assert set(result.keys()) == {"u1_hash", "u2_hash"}

        u1 = result["u1_hash"]
        assert u1["age"] == 29
        assert u1["tenure_days"] == 365
        assert u1["payment_plan_days"] == 30
        assert u1["plan_list_price"] == 149
        assert u1["actual_amount_paid"] == 99
        assert u1["discount_amount"] == 50
        assert u1["subscription_type"] == "Monthly Standard"
        assert u1["city"] == "City_13"
        assert u1["registered_via"] == "Channel_7"
        assert u1["subscription_status"] == "Active"
        assert u1["signup_date"] == "2016-03-31"

        u2 = result["u2_hash"]
        assert u2["subscription_type"] == "Annual VIP"
        assert u2["is_churn"] == 1
        assert u2["subscription_status"] == "Churned"
    finally:
        spark.stop()
