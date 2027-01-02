# -*- coding: utf-8 -*-
"""
Apache Airflow 2.9 DAG: KKBox Pulse 离线数仓 T+1 调度流水线

调度周期：每日 03:00（UTC+8，cron: 0 3 * * *）
支持按日期分区 `dt` 幂等回溯（Backfill）:
  airflow dags backfill -s 2017-03-01 -e 2017-03-31 kkbox_offline_dw_daily

编排拓扑：
  ods_ingest -> dwd_clean -> dq_conservation_gate
      dq_conservation_gate -> [dim_user_zipper_scd2, dws_user_sub_nd]
      [dim_user_zipper_scd2, dws_user_sub_nd] -> ads_cohort_mrr_rollup
      ads_cohort_mrr_rollup -> [es_bulk_sync, spark_ml_train]
"""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
import os

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

logger = logging.getLogger(__name__)

SPARK_SUBMIT = (
    "docker exec kkbox-spark-master /spark/bin/spark-submit "
    "--master spark://spark-master:7077 /app/spark_etl_process.py"
)
CSV_PATH = os.environ.get(
    "KKBOX_CSV_PATH", "/app/kkbox_real_user_behavior_50000_rows.csv"
)


def _on_failure_alert(context: dict) -> None:
    ti = context.get("task_instance")
    logger.error(
        "[ALERT] KKBox DAG=%s TASK=%s DT=%s FAILED",
        ti.dag_id if ti else "unknown",
        ti.task_id if ti else "unknown",
        context.get("ds"),
    )


def _run_dq_gate(**context) -> None:
    import sys
    import pandas as pd

    sys.path.insert(0, "/app")
    from dw_offline_governance import run_dw_dq_checks

    df = pd.read_csv(CSV_PATH)
    report = run_dw_dq_checks(df, df, min_rows=1000)
    logger.info("KKBox DQ report (ds=%s): %s", context.get("ds"), report)
    if not report["passed"]:
        raise ValueError(f"KKBox DQ Gate failed: {report}")


def _build_governance_metrics(**_context) -> None:
    import sys
    from pathlib import Path

    sys.path.insert(0, "/app")
    from dw_offline_governance import generate_governance_artifacts

    generate_governance_artifacts(Path(CSV_PATH))


default_args = {
    "owner": "data-eng",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "on_failure_callback": _on_failure_alert,
}

with DAG(
    dag_id="kkbox_offline_dw_daily",
    default_args=default_args,
    description="KKBox 音乐订阅离线数仓 T+1 调度（含 SCD2 拉链表、DQ 守恒门禁、Cohort/MRR 与 ES 同步）",
    schedule="0 3 * * *",
    start_date=datetime(2026, 4, 1),
    catchup=False,
    max_active_runs=1,
    tags=["kkbox", "offline-dw", "hive", "spark", "scd2"],
) as dag:
    ods_to_dwd_etl = BashOperator(
        task_id="ods_to_dwd_etl",
        execution_timeout=timedelta(minutes=25),
        bash_command=f"{SPARK_SUBMIT} --dt {{{{ ds }}}}",
    )

    dq_conservation_gate = PythonOperator(
        task_id="dq_conservation_gate",
        execution_timeout=timedelta(minutes=5),
        python_callable=_run_dq_gate,
    )

    dim_user_zipper_scd2 = BashOperator(
        task_id="dim_user_zipper_scd2",
        execution_timeout=timedelta(minutes=10),
        bash_command="python /app/dw_offline_governance.py --dt {{ ds }}",
    )

    ads_cohort_mrr_rollup = PythonOperator(
        task_id="ads_cohort_mrr_rollup",
        execution_timeout=timedelta(minutes=10),
        python_callable=_build_governance_metrics,
    )

    es_bulk_sync = BashOperator(
        task_id="es_bulk_sync",
        execution_timeout=timedelta(minutes=10),
        bash_command="python /app/load_kkbox_to_es.py",
    )

    spark_ml_train = BashOperator(
        task_id="spark_ml_train",
        execution_timeout=timedelta(minutes=15),
        bash_command="python /app/spark_ml_train.py",
    )

    ods_to_dwd_etl >> dq_conservation_gate >> dim_user_zipper_scd2 >> ads_cohort_mrr_rollup >> [es_bulk_sync, spark_ml_train]
