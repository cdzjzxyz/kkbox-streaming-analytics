-- ============================================================================
-- Real WSDM KKBox Music Streaming Data Warehouse (4-Layer Architecture)
-- ODS (Raw) -> DWD (Cleaned & Enriched) -> DWS (Light Summary) -> ADS (Marts)
-- Data Source: WSDM 2017 KKBox Churn Prediction Challenge (Kvamme et al. 2019)
-- ============================================================================
CREATE DATABASE IF NOT EXISTS spotify_db;
USE spotify_db;

-- ----------------------------------------------------------------------------
-- 1. ODS Layer: 原始真实商业订阅数据接入层 (Raw KKBox Real Subscriber Records)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ods_kkbox_user_behavior (
    user_id INT,
    msno STRING,
    city STRING,
    age INT,
    gender STRING,
    registered_via STRING,
    signup_date STRING,
    tenure_days INT,
    payment_plan_days INT,
    subscription_type STRING,
    plan_list_price INT,
    actual_amount_paid INT,
    discount_amount INT,
    is_auto_renew INT,
    is_cancel INT,
    n_prev_churns INT,
    days_between_subs INT,
    survival_days INT,
    is_churn INT,
    subscription_status STRING
)
STORED AS ORC;

-- ----------------------------------------------------------------------------
-- 2. DWD Layer: 明细数据清洗与特征衍生层 (Deduplicated, Validated, Enriched)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dwd_kkbox_user_behavior (
    user_id INT,
    msno STRING,
    city STRING,
    age INT,
    age_group STRING,
    gender STRING,
    registered_via STRING,
    signup_date STRING,
    signup_year INT,
    tenure_days INT,
    tenure_months DOUBLE,
    payment_plan_days INT,
    subscription_type STRING,
    plan_list_price INT,
    actual_amount_paid INT,
    discount_amount INT,
    discount_rate DOUBLE,
    price_per_day DOUBLE,
    is_paid INT,
    is_auto_renew INT,
    is_cancel INT,
    n_prev_churns INT,
    days_between_subs INT,
    survival_days INT,
    is_churn INT,
    subscription_status STRING,
    value_zone STRING
)
STORED AS ORC;

-- ----------------------------------------------------------------------------
-- 3. DWS Layer: 轻度汇总宽表层 (City x Subscription x Registration Channel)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS dws_user_behavior_summary (
    city STRING,
    subscription_type STRING,
    registered_via STRING,
    user_count BIGINT,
    active_users BIGINT,
    paid_users BIGINT,
    auto_renew_users BIGINT,
    churn_users BIGINT,
    avg_age DOUBLE,
    avg_tenure_months DOUBLE,
    avg_actual_paid DOUBLE,
    avg_plan_days DOUBLE,
    avg_discount_rate DOUBLE,
    avg_survival_days DOUBLE
)
STORED AS ORC;

-- ----------------------------------------------------------------------------
-- 4. ADS Layer: 应用数据集市层 (8 BI Dashboard Ready ORC Tables)
-- ----------------------------------------------------------------------------

-- 4.1 全平台总览 KPI 指标
CREATE TABLE IF NOT EXISTS ads_overview_kpi (
    total_users BIGINT,
    city_count BIGINT,
    active_users BIGINT,
    active_rate DOUBLE,
    paid_users BIGINT,
    paid_rate DOUBLE,
    auto_renew_users BIGINT,
    auto_renew_rate DOUBLE,
    avg_age DOUBLE,
    avg_tenure_months DOUBLE,
    max_tenure_months DOUBLE,
    avg_actual_paid DOUBLE,
    avg_plan_days DOUBLE,
    avg_survival_days DOUBLE,
    churn_users BIGINT,
    churn_rate DOUBLE
)
STORED AS ORC;

-- 4.2 用户人口属性统计 (城市 x 年龄段 x 性别)
CREATE TABLE IF NOT EXISTS ads_demographics (
    city STRING,
    age_group STRING,
    gender STRING,
    user_count BIGINT,
    paid_user_count BIGINT,
    auto_renew_count BIGINT
)
STORED AS ORC;

-- 4.3 订阅套餐层级趋势与粘性分析
CREATE TABLE IF NOT EXISTS ads_subscription_trends (
    subscription_type STRING,
    user_count BIGINT,
    avg_tenure_months DOUBLE,
    avg_actual_paid DOUBLE,
    avg_plan_days DOUBLE,
    auto_renew_rate DOUBLE,
    churn_rate DOUBLE,
    avg_survival_days DOUBLE
)
STORED AS ORC;

-- 4.4 注册获客渠道行为特征分析
CREATE TABLE IF NOT EXISTS ads_channel_behavior (
    registered_via STRING,
    user_count BIGINT,
    avg_tenure_months DOUBLE,
    avg_actual_paid DOUBLE,
    auto_renew_rate DOUBLE,
    churn_rate DOUBLE,
    avg_survival_days DOUBLE
)
STORED AS ORC;

-- 4.5 城市区域用户规模与价值分布
CREATE TABLE IF NOT EXISTS ads_city_distribution (
    city STRING,
    user_count BIGINT,
    avg_actual_paid DOUBLE,
    avg_tenure_months DOUBLE,
    auto_renew_rate DOUBLE,
    churn_rate DOUBLE
)
STORED AS ORC;

-- 4.6 付费定价档位与折扣策略统计
CREATE TABLE IF NOT EXISTS ads_payment_pricing (
    price_bucket STRING,
    bucket_type STRING, -- 'price_tier' or 'discount_tier'
    user_count BIGINT,
    avg_actual_paid DOUBLE,
    churn_rate DOUBLE
)
STORED AS ORC;

-- 4.7 付费转化、自动续费与流失漏斗统计
CREATE TABLE IF NOT EXISTS ads_renewal_churn (
    city STRING,
    subscription_type STRING,
    total_users BIGINT,
    paid_users BIGINT,
    auto_renew_users BIGINT,
    churn_users BIGINT
)
STORED AS ORC;

-- 4.8 注册年份队列留存与ARPU分析 (Signup Cohort)
CREATE TABLE IF NOT EXISTS ads_signup_cohort (
    signup_year INT,
    user_count BIGINT,
    paid_rate DOUBLE,
    auto_renew_rate DOUBLE,
    churn_rate DOUBLE,
    avg_actual_paid DOUBLE
)
STORED AS ORC;
