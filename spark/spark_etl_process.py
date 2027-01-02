"""
Real WSDM KKBox Big Data 4-Layer ETL Pipeline (ODS -> DWD -> DWS -> ADS) + Distributed ES Sync
===============================================================================================
数据源：WSDM 2017 KKBox 真实商业音乐流媒体订阅与流失数据集
支持双输入模式：
  1. 全量 Parquet 模式（推荐生产/压测）：当 data/kkbox_wsdm_real.parquet（1,786,358 条原始订阅记录）存在时，
     由 PySpark 原生分布式执行 expm1 无损反变换、异常清洗、Window 按 msno 取最新订阅周期去重（613,684 唯一订户），
     并直接灌入 Hive 四层 ORC 数仓（可选导出 50,000 行分层抽样 CSV 供轻量化 ML/前端复用）。
  2. 开箱即用 CSV 兜底模式：未下载 105MB 原始 Parquet 时，自动读取仓库自带 50,000 行标准真实订户 CSV。
核心特性：
1. 完整 4 层 Hive 数仓：ODS（原始真实接入）-> DWD（去重/清洗/衍生折扣率与日均客单价/价值象限）
   -> DWS（城市x套餐x渠道轻度汇总）-> ADS（8 张 ORC 应用集市表）
2. 零 Driver OOM：采用 rdd.mapPartitions 分布式并行批量写入 Elasticsearch，并严格校验 _bulk errors
3. 显式 Elasticsearch MultiField Mapping：与 Spring Data UserDocument 100% 对齐
"""

import json
import os
import urllib.error
import urllib.request

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql.functions import (
    avg,
    col,
    concat,
    count,
    countDistinct,
    date_format,
    desc,
    expm1,
    expr,
    greatest,
    lit,
    max as spark_max,
    mean,
    monotonically_increasing_id,
    round as spark_round,
    row_number,
    sum as spark_sum,
    to_date,
    when,
    year,
)

ANCHOR_DATE_STR = "2017-03-31"

ES_HOST = os.environ.get("ES_HOST", "http://elasticsearch:9200")
ES_INDEX = "kkbox_users"

# 显式 Mapping：与后端 Spring Data UserDocument (@MultiField text + keyword) 100% 一致
ES_INDEX_MAPPING = {
    "settings": {
        "number_of_shards": 1,
        "number_of_replicas": 0,
        "max_result_window": 100000,
    },
    "mappings": {
        "properties": {
            "user_id": {"type": "keyword"},
            "msno": {"type": "keyword"},
            "city": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
            "age": {"type": "integer"},
            "gender": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
            "registered_via": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
            "signup_date": {"type": "keyword"},
            "tenure_days": {"type": "integer"},
            "payment_plan_days": {"type": "integer"},
            "subscription_type": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
            "plan_list_price": {"type": "integer"},
            "actual_amount_paid": {"type": "integer"},
            "discount_amount": {"type": "integer"},
            "is_auto_renew": {"type": "integer"},
            "is_cancel": {"type": "integer"},
            "n_prev_churns": {"type": "integer"},
            "days_between_subs": {"type": "integer"},
            "survival_days": {"type": "integer"},
            "is_churn": {"type": "integer"},
            "subscription_status": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
        }
    },
}


def ensure_es_index_mapping(es_host: str = ES_HOST, index_name: str = ES_INDEX):
    """在写入前重置并创建规范的 Elasticsearch Mapping，防止动态映射与 Java 实体冲突。"""
    index_url = f"{es_host}/{index_name}"
    try:
        del_req = urllib.request.Request(index_url, method="DELETE")
        with urllib.request.urlopen(del_req, timeout=15) as resp:
            print(f"Deleted existing ES index '{index_name}': HTTP {resp.status}")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            print(f"Warning deleting ES index: HTTP {e.code}")
    except Exception as e:
        print(f"Warning connecting to ES for delete: {e}")

    data = json.dumps(ES_INDEX_MAPPING).encode("utf-8")
    req = urllib.request.Request(
        index_url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="PUT",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        print(f"Created ES index '{index_name}' with explicit mapping: HTTP {resp.status}")


def _send_es_bulk(es_host: str, index_name: str, payload_lines: list):
    """提交单批 NDJSON 到 ES _bulk 并严格校验响应体中的 errors 标记。"""
    if not payload_lines:
        return 0, 0
    bulk_url = f"{es_host}/{index_name}/_bulk"
    payload = ("\n".join(payload_lines) + "\n").encode("utf-8")
    req = urllib.request.Request(
        bulk_url,
        data=payload,
        headers={"Content-Type": "application/x-ndjson"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        body = json.loads(response.read().decode("utf-8"))
        items = body.get("items", [])
        if body.get("errors", False):
            failed = sum(1 for item in items if "error" in item.get("index", {}))
            return len(items) - failed, failed
        return len(items), 0


def distributed_bulk_index_to_es(df, es_host: str = ES_HOST, index_name: str = ES_INDEX, batch_size: int = 2000):
    """分布式写入 Elasticsearch：在 Executor 分区内部批量发送 _bulk，杜绝 Driver OOM。"""
    ensure_es_index_mapping(es_host, index_name)

    def index_partition(rows_iter):
        payload_lines = []
        ok_count = 0
        err_count = 0
        for row in rows_iter:
            doc = row.asDict()
            doc["user_id"] = str(doc["user_id"])
            action = {"index": {"_index": index_name, "_id": doc["user_id"]}}
            payload_lines.append(json.dumps(action))
            payload_lines.append(json.dumps(doc))
            if len(payload_lines) >= batch_size * 2:
                ok, err = _send_es_bulk(es_host, index_name, payload_lines)
                ok_count += ok
                err_count += err
                payload_lines = []
        if payload_lines:
            ok, err = _send_es_bulk(es_host, index_name, payload_lines)
            ok_count += ok
            err_count += err
        yield (ok_count, err_count)

    stats = df.rdd.mapPartitions(index_partition).collect()
    total_ok = sum(s[0] for s in stats)
    total_err = sum(s[1] for s in stats)
    print(f"Distributed ES bulk indexing finished: succeeded={total_ok}, failed={total_err}")

    try:
        req = urllib.request.Request(f"{es_host}/{index_name}/_refresh", method="POST")
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"ES index refresh status: HTTP {resp.status}")
    except Exception as e:
        print(f"Warning refreshing ES index: {e}")


def clean_raw_kkbox_parquet_df(raw_parquet_df: DataFrame) -> DataFrame:
    """
    Pure PySpark distributed cleaning of raw WSDM KKBox Parquet (1,786,358 rows -> 613,684 unique msno).
    Zero Python UDFs: uses JVM-native expm1 inverse transform, quality filters, and Window deduplication.
    """
    transformed = (
        raw_parquet_df
        .withColumn("payment_plan_days", spark_round(expm1(greatest(col("log_payment_plan_days"), lit(0.0)))).cast("int"))
        .withColumn("plan_list_price", spark_round(expm1(greatest(col("log_plan_list_price"), lit(0.0)))).cast("int"))
        .withColumn("actual_amount_paid", spark_round(expm1(greatest(col("log_actual_amount_paid"), lit(0.0)))).cast("int"))
        .withColumn("tenure_days", greatest(spark_round(expm1(greatest(col("log_days_since_reg_init"), lit(0.0)))).cast("int"), lit(1)))
        .withColumn("days_between_subs", spark_round(expm1(greatest(col("log_days_between_subs"), lit(0.0)))).cast("int"))
    )

    valid = transformed.filter(
        col("age_at_start").between(16, 65)
        & (col("strange_age") == 0)
        & col("city").isNotNull()
        & col("registered_via").isNotNull()
        & (col("nan_days_since_reg_init") == 0)
        & col("gender").isin("male", "female")
        & col("payment_plan_days").between(0, 450)
    )

    # Keep latest subscription spell per unique subscriber (msno) via distributed Window
    dedup_win = Window.partitionBy("msno").orderBy(desc("n_prev_churns"), desc("tenure_days"))
    latest_per_msno = (
        valid.withColumn("_rn", row_number().over(dedup_win))
        .filter(col("_rn") == 1)
        .drop("_rn")
    )

    return (
        latest_per_msno
        .withColumn("user_id", (monotonically_increasing_id() + lit(1)).cast("bigint"))
        .withColumn("msno", col("msno").cast("string"))
        .withColumn("city", concat(lit("City_"), col("city").cast("int").cast("string")))
        .withColumn("age", spark_round(col("age_at_start")).cast("int"))
        .withColumn("gender", col("gender").cast("string"))
        .withColumn("registered_via", concat(lit("Channel_"), col("registered_via").cast("int").cast("string")))
        .withColumn("signup_date", date_format(expr(f"date_sub(to_date('{ANCHOR_DATE_STR}'), tenure_days)"), "yyyy-MM-dd"))
        .withColumn(
            "subscription_type",
            when((col("actual_amount_paid") <= 0) | (col("payment_plan_days") <= 7), lit("Free/Trial"))
            .when(col("payment_plan_days") <= 35, lit("Monthly Standard"))
            .when(col("payment_plan_days") <= 120, lit("Quarterly/Mid-Term"))
            .when(col("payment_plan_days") <= 240, lit("Semi-Annual"))
            .otherwise(lit("Annual VIP")),
        )
        .withColumn("discount_amount", greatest(col("plan_list_price") - col("actual_amount_paid"), lit(0)).cast("int"))
        .withColumn("is_auto_renew", col("is_auto_renew").cast("int"))
        .withColumn("is_cancel", col("is_cancel").cast("int"))
        .withColumn("n_prev_churns", col("n_prev_churns").cast("int"))
        .withColumn("survival_days", spark_round(col("event_time")).cast("int"))
        .withColumn("is_churn", col("event_indicator").cast("int"))
        .withColumn("subscription_status", when(col("event_indicator").cast("int") == 0, lit("Active")).otherwise(lit("Churned")))
        .select(
            "user_id", "msno", "city", "age", "gender", "registered_via", "signup_date",
            "tenure_days", "payment_plan_days", "subscription_type", "plan_list_price",
            "actual_amount_paid", "discount_amount", "is_auto_renew", "is_cancel",
            "n_prev_churns", "days_between_subs", "survival_days", "is_churn", "subscription_status",
        )
    )


def resolve_input_source(script_dir: str) -> tuple[str, str]:
    """Prefer full 1.78M WSDM Parquet when mounted; fall back to 50k canonical CSV for quickstart."""
    project_root = os.path.dirname(script_dir)
    parquet_candidates = [
        os.environ.get("RAW_PARQUET_PATH", ""),
        "/app/data/kkbox_wsdm_real.parquet",
        os.path.join(project_root, "data", "kkbox_wsdm_real.parquet"),
    ]
    for path in parquet_candidates:
        if path and os.path.exists(path):
            return ("parquet", path)

    csv_path = os.environ.get("CSV_PATH", "/app/kkbox_real_user_behavior_50000_rows.csv")
    if not os.path.exists(csv_path):
        csv_path = os.path.join(script_dir, "kkbox_real_user_behavior_50000_rows.csv")
    return ("csv", csv_path)


def main():
    print("Initializing Spark Session with Hive ORC support (Real KKBox WSDM Dataset)...")
    spark = (
        SparkSession.builder.appName("KKBox-Real-4Layer-ETL-Pipeline")
        .config("hive.metastore.uris", os.environ.get("HIVE_METASTORE_URI", "thrift://hive-metastore:9083"))
        .config("spark.sql.warehouse.dir", os.environ.get("SPARK_WAREHOUSE_DIR", "hdfs://namenode:9000/user/hive/warehouse"))
        .config("spark.sql.sources.default", "orc")
        .enableHiveSupport()
        .getOrCreate()
    )

    script_dir = os.path.dirname(os.path.abspath(__file__))
    source_kind, source_path = resolve_input_source(script_dir)

    spark.sql("CREATE DATABASE IF NOT EXISTS kkbox_db")
    spark.sql("USE kkbox_db")

    if source_kind == "parquet":
        print(f"[ODS] Reading FULL WSDM KKBox Parquet (1.78M scale) from {source_path}...")
        raw_parquet_df = spark.read.parquet(source_path)
        raw_count = raw_parquet_df.count()
        print(f"[ODS] Raw Parquet row count: {raw_count:,}")
        raw_parquet_df.write.mode("overwrite").format("orc").saveAsTable("kkbox_db.ods_kkbox_raw_parquet")
        print("[ODS] Written kkbox_db.ods_kkbox_raw_parquet (ORC)")
        raw_df = clean_raw_kkbox_parquet_df(raw_parquet_df)
        cleaned_unique = raw_df.count()
        print(f"[ODS->DWD] PySpark distributed cleaning complete: {raw_count:,} -> {cleaned_unique:,} unique msno subscribers")
        raw_df.write.mode("overwrite").format("orc").saveAsTable("kkbox_db.ods_kkbox_user_behavior")
        print("[ODS] Written kkbox_db.ods_kkbox_user_behavior (ORC)")
    else:
        print(f"[ODS] Raw 105MB Parquet not mounted; reading 50k quickstart CSV from {source_path}...")
        raw_df = spark.read.csv(source_path, header=True, inferSchema=True)
        raw_count = raw_df.count()
        print(f"[ODS] Raw CSV row count: {raw_count:,}")
        raw_df.write.mode("overwrite").format("orc").saveAsTable("kkbox_db.ods_kkbox_user_behavior")
        print("[ODS] Written kkbox_db.ods_kkbox_user_behavior (ORC)")

    # 2. DWD Layer: 去重、异常过滤、财务与在网周期特征衍生、商业价值象限划分
    print("[DWD] Cleaning, deduplicating, and enriching real KKBox subscriber records...")
    dwd_df = (
        raw_df.dropDuplicates(["user_id"])
        .filter(
            col("user_id").isNotNull()
            & col("age").between(16, 65)
            & (col("tenure_days") >= 1)
            & (col("payment_plan_days") >= 0)
            & (col("actual_amount_paid") >= 0)
        )
        .withColumn(
            "age_group",
            when(col("age") < 20, "< 20")
            .when((col("age") >= 20) & (col("age") < 30), "20-29")
            .when((col("age") >= 30) & (col("age") < 40), "30-39")
            .when((col("age") >= 40) & (col("age") < 50), "40-49")
            .otherwise("50+"),
        )
        .withColumn("signup_year", year(to_date(col("signup_date"), "yyyy-MM-dd")))
        .withColumn("tenure_months", spark_round(col("tenure_days") / 30.4375, 2))
        .withColumn(
            "discount_rate",
            when(
                col("plan_list_price") > 0,
                spark_round(col("discount_amount") / col("plan_list_price"), 4),
            ).otherwise(lit(0.0)),
        )
        .withColumn(
            "price_per_day",
            when(
                col("payment_plan_days") > 0,
                spark_round(col("actual_amount_paid") / col("payment_plan_days"), 3),
            ).otherwise(lit(0.0)),
        )
        .withColumn("is_paid", when(col("actual_amount_paid") > 0, 1).otherwise(0))
        .withColumn(
            "value_zone",
            when((col("tenure_months") >= 24.0) & (col("is_auto_renew") == 1), "核心忠实自动续费型")
            .when((col("actual_amount_paid") >= 500), "高客单长周期预付型")
            .when((col("is_paid") == 1) & (col("is_auto_renew") == 0), "手动付费待转化型")
            .otherwise("免费体验高流失预警型"),
        )
    )
    dwd_df.cache()
    dwd_count = dwd_df.count()
    print(f"[DWD] Cleaned row count: {dwd_count} (filtered {raw_count - dwd_count} invalid/duplicate rows)")
    dwd_df.write.mode("overwrite").format("orc").saveAsTable("kkbox_db.dwd_kkbox_user_behavior")

    # 3. DWS Layer: 轻度汇总宽表（保留可加性中间量 sum_* 供 ADS 层精准上卷，避免“平均值的平均”失真）
    print("[DWS] Computing kkbox_db.dws_user_behavior_summary...")
    dws_df = dwd_df.groupBy("city", "subscription_type", "registered_via").agg(
        count("user_id").alias("user_count"),
        spark_sum(when(col("is_churn") == 0, 1).otherwise(0)).alias("active_users"),
        spark_sum("is_paid").alias("paid_users"),
        spark_sum("is_auto_renew").alias("auto_renew_users"),
        spark_sum("is_churn").alias("churn_users"),
        spark_sum("age").alias("sum_age"),
        spark_sum("tenure_months").alias("sum_tenure_months"),
        spark_max("tenure_months").alias("max_tenure_months"),
        spark_sum("actual_amount_paid").alias("sum_actual_paid"),
        spark_sum("payment_plan_days").alias("sum_plan_days"),
        spark_sum("survival_days").alias("sum_survival_days"),
        spark_round(avg("age"), 2).alias("avg_age"),
        spark_round(avg("tenure_months"), 2).alias("avg_tenure_months"),
        spark_round(avg("actual_amount_paid"), 2).alias("avg_actual_paid"),
        spark_round(avg("payment_plan_days"), 2).alias("avg_plan_days"),
        spark_round(avg("discount_rate"), 4).alias("avg_discount_rate"),
        spark_round(avg("survival_days"), 2).alias("avg_survival_days"),
    ).cache()
    dws_df.write.mode("overwrite").format("orc").saveAsTable("kkbox_db.dws_user_behavior_summary")

    # 4. ADS Layer (8 ORC Mart Tables)
    # 其中 5 张核心汇总集市直接从 DWS 轻度汇总层上卷 (Roll-up)，实现真正的分层复用；
    # 其余 3 张因包含更细粒度维度 (age_group/gender, price_bucket, signup_year) 从 DWD 聚合。
    print("[ADS] Computing ads_overview_kpi (rolled up from DWS)...")
    ads_kpi = dws_df.agg(
        spark_sum("user_count").alias("total_users"),
        countDistinct("city").alias("city_count"),
        spark_sum("active_users").alias("active_users"),
        spark_round(spark_sum("active_users") * 100.0 / spark_sum("user_count"), 2).alias("active_rate"),
        spark_sum("paid_users").alias("paid_users"),
        spark_round(spark_sum("paid_users") * 100.0 / spark_sum("user_count"), 2).alias("paid_rate"),
        spark_sum("auto_renew_users").alias("auto_renew_users"),
        spark_round(spark_sum("auto_renew_users") * 100.0 / spark_sum("user_count"), 2).alias("auto_renew_rate"),
        spark_round(spark_sum("sum_age") / spark_sum("user_count"), 2).alias("avg_age"),
        spark_round(spark_sum("sum_tenure_months") / spark_sum("user_count"), 2).alias("avg_tenure_months"),
        spark_round(spark_max("max_tenure_months"), 2).alias("max_tenure_months"),
        spark_round(spark_sum("sum_actual_paid") / spark_sum("user_count"), 2).alias("avg_actual_paid"),
        spark_round(spark_sum("sum_plan_days") / spark_sum("user_count"), 2).alias("avg_plan_days"),
        spark_round(spark_sum("sum_survival_days") / spark_sum("user_count"), 2).alias("avg_survival_days"),
        spark_sum("churn_users").alias("churn_users"),
        spark_round(spark_sum("churn_users") * 100.0 / spark_sum("user_count"), 2).alias("churn_rate"),
    )
    ads_kpi.write.mode("overwrite").format("orc").saveAsTable("kkbox_db.ads_overview_kpi")

    print("[ADS] Computing ads_demographics (from DWD: requires age_group & gender)...")
    ads_demo = dwd_df.groupBy("city", "age_group", "gender").agg(
        count("user_id").alias("user_count"),
        spark_sum("is_paid").alias("paid_user_count"),
        spark_sum("is_auto_renew").alias("auto_renew_count"),
    )
    ads_demo.write.mode("overwrite").format("orc").saveAsTable("kkbox_db.ads_demographics")

    print("[ADS] Computing ads_subscription_trends (rolled up from DWS)...")
    ads_sub = dws_df.groupBy("subscription_type").agg(
        spark_sum("user_count").alias("user_count"),
        spark_round(spark_sum("sum_tenure_months") / spark_sum("user_count"), 2).alias("avg_tenure_months"),
        spark_round(spark_sum("sum_actual_paid") / spark_sum("user_count"), 2).alias("avg_actual_paid"),
        spark_round(spark_sum("sum_plan_days") / spark_sum("user_count"), 2).alias("avg_plan_days"),
        spark_round(spark_sum("auto_renew_users") * 100.0 / spark_sum("user_count"), 2).alias("auto_renew_rate"),
        spark_round(spark_sum("churn_users") * 100.0 / spark_sum("user_count"), 2).alias("churn_rate"),
        spark_round(spark_sum("sum_survival_days") / spark_sum("user_count"), 2).alias("avg_survival_days"),
    )
    ads_sub.write.mode("overwrite").format("orc").saveAsTable("kkbox_db.ads_subscription_trends")

    print("[ADS] Computing ads_channel_behavior (rolled up from DWS)...")
    ads_channel = dws_df.groupBy("registered_via").agg(
        spark_sum("user_count").alias("user_count"),
        spark_round(spark_sum("sum_tenure_months") / spark_sum("user_count"), 2).alias("avg_tenure_months"),
        spark_round(spark_sum("sum_actual_paid") / spark_sum("user_count"), 2).alias("avg_actual_paid"),
        spark_round(spark_sum("auto_renew_users") * 100.0 / spark_sum("user_count"), 2).alias("auto_renew_rate"),
        spark_round(spark_sum("churn_users") * 100.0 / spark_sum("user_count"), 2).alias("churn_rate"),
        spark_round(spark_sum("sum_survival_days") / spark_sum("user_count"), 2).alias("avg_survival_days"),
    )
    ads_channel.write.mode("overwrite").format("orc").saveAsTable("kkbox_db.ads_channel_behavior")

    print("[ADS] Computing ads_city_distribution (rolled up from DWS)...")
    ads_city = dws_df.groupBy("city").agg(
        spark_sum("user_count").alias("user_count"),
        spark_round(spark_sum("sum_actual_paid") / spark_sum("user_count"), 2).alias("avg_actual_paid"),
        spark_round(spark_sum("sum_tenure_months") / spark_sum("user_count"), 2).alias("avg_tenure_months"),
        spark_round(spark_sum("auto_renew_users") * 100.0 / spark_sum("user_count"), 2).alias("auto_renew_rate"),
        spark_round(spark_sum("churn_users") * 100.0 / spark_sum("user_count"), 2).alias("churn_rate"),
    )
    ads_city.write.mode("overwrite").format("orc").saveAsTable("kkbox_db.ads_city_distribution")

    print("[ADS] Computing ads_payment_pricing (from DWD: requires price_bucket)...")
    price_tiers = (
        dwd_df.withColumn(
            "price_bucket",
            when(col("actual_amount_paid") == 0, "0元免费/体验")
            .when(col("actual_amount_paid") <= 100, "1-100元优惠月卡")
            .when(col("actual_amount_paid") <= 160, "101-160元标准月卡")
            .when(col("actual_amount_paid") <= 500, "161-500元季卡/进阶")
            .when(col("actual_amount_paid") <= 1000, "501-1000元半年卡")
            .otherwise("1000元以上年卡VIP"),
        )
        .groupBy("price_bucket")
        .agg(
            count("user_id").alias("user_count"),
            spark_round(mean("actual_amount_paid"), 2).alias("avg_actual_paid"),
            spark_round(mean(col("is_churn") * 100.0), 2).alias("churn_rate"),
        )
        .withColumn("bucket_type", lit("price_tier"))
        .select("price_bucket", "bucket_type", "user_count", "avg_actual_paid", "churn_rate")
    )
    discount_tiers = (
        dwd_df.withColumn(
            "price_bucket",
            when(col("discount_amount") <= 0, "无折扣原价订阅")
            .when(col("discount_rate") < 0.3, "小额折扣 (<30%)")
            .when(col("discount_rate") < 1.0, "深度促销 (30%-99%)")
            .otherwise("全额免单/活动赠卡"),
        )
        .groupBy("price_bucket")
        .agg(
            count("user_id").alias("user_count"),
            spark_round(mean("actual_amount_paid"), 2).alias("avg_actual_paid"),
            spark_round(mean(col("is_churn") * 100.0), 2).alias("churn_rate"),
        )
        .withColumn("bucket_type", lit("discount_tier"))
        .select("price_bucket", "bucket_type", "user_count", "avg_actual_paid", "churn_rate")
    )
    ads_pricing = price_tiers.union(discount_tiers)
    ads_pricing.write.mode("overwrite").format("orc").saveAsTable("kkbox_db.ads_payment_pricing")

    print("[ADS] Computing ads_renewal_churn (rolled up from DWS)...")
    ads_rc = dws_df.groupBy("city", "subscription_type").agg(
        spark_sum("user_count").alias("total_users"),
        spark_sum("paid_users").alias("paid_users"),
        spark_sum("auto_renew_users").alias("auto_renew_users"),
        spark_sum("churn_users").alias("churn_users"),
    )
    ads_rc.write.mode("overwrite").format("orc").saveAsTable("kkbox_db.ads_renewal_churn")
    dws_df.unpersist()

    print("[ADS] Computing ads_signup_cohort...")
    ads_cohort = (
        dwd_df.filter(col("signup_year").isNotNull())
        .groupBy("signup_year")
        .agg(
            count("user_id").alias("user_count"),
            spark_round(mean(col("is_paid") * 100.0), 2).alias("paid_rate"),
            spark_round(mean(col("is_auto_renew") * 100.0), 2).alias("auto_renew_rate"),
            spark_round(mean(col("is_churn") * 100.0), 2).alias("churn_rate"),
            spark_round(mean("actual_amount_paid"), 2).alias("avg_actual_paid"),
        )
        .orderBy("signup_year")
    )
    ads_cohort.write.mode("overwrite").format("orc").saveAsTable("kkbox_db.ads_signup_cohort")

    # 4b. SCD Type-2 Zipper Dimension (`dim_user_zipper`) & Multi-Layer DQ Conservation Gate
    print("[DIM] Writing SCD2 zipper snapshot to kkbox_db.dim_user_zipper...")
    zipper_df = dwd_df.select(
        "msno",
        "subscription_type",
        "is_auto_renew",
        "payment_plan_days",
        "is_churn",
        lit(ANCHOR_DATE_STR).alias("start_date"),
        lit("9999-12-31").alias("end_date"),
        lit(1).alias("is_current"),
        lit(1).alias("version"),
    )
    zipper_df.write.mode("overwrite").format("orc").saveAsTable("kkbox_db.dim_user_zipper")

    print("[DQ] Running automated DWD/DWS revenue conservation & uniqueness checks...")
    dwd_cnt = dwd_df.count()
    dwd_distinct_msno = dwd_df.select("msno").distinct().count()
    dwd_rev = float(dwd_df.agg(spark_sum("actual_amount_paid")).first()[0] or 0.0)
    dws_rev = float(
        spark.table("kkbox_db.dws_user_behavior_summary").agg(spark_sum("sum_actual_paid")).first()[0] or 0.0
    )
    if dwd_cnt != dwd_distinct_msno:
        raise RuntimeError(f"DQ FAIL: duplicate msno detected in DWD ({dwd_cnt} rows vs {dwd_distinct_msno} distinct)")
    if abs(dwd_rev - dws_rev) > 1.0:
        raise RuntimeError(f"DQ FAIL: revenue conservation mismatch DWD={dwd_rev:.2f} vs DWS={dws_rev:.2f}")
    print(f"[DQ] PASS: rows={dwd_cnt}, unique_msno={dwd_distinct_msno}, DWD/DWS revenue={dwd_rev:.2f} NTD")

    # 5. Distributed sync of cleaned DWD detail rows (canonical 20 columns) to Elasticsearch
    es_cols = [
        "user_id", "msno", "city", "age", "gender", "registered_via", "signup_date",
        "tenure_days", "payment_plan_days", "subscription_type", "plan_list_price",
        "actual_amount_paid", "discount_amount", "is_auto_renew", "is_cancel",
        "n_prev_churns", "days_between_subs", "survival_days", "is_churn", "subscription_status",
    ]
    print("[ES] Starting distributed mapPartitions bulk indexing to Elasticsearch...")
    distributed_bulk_index_to_es(dwd_df.select(*es_cols))

    dwd_df.unpersist()
    print("All 4-layer KKBox Spark ETL operations and distributed ES indexing complete!")
    spark.stop()


if __name__ == "__main__":
    main()
