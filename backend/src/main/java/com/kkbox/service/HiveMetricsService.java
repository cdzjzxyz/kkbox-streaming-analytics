package com.kkbox.service;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.cache.annotation.CacheEvict;
import org.springframework.cache.annotation.Cacheable;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;

import java.net.InetSocketAddress;
import java.net.Socket;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 大盘指标服务层 (真实 WSDM KKBox 商业流媒体数据集)：
 * 1. 优先查询 Hive 4层数仓 ADS 层 ORC 预计算表，配合 Spring Cache 实现毫秒级响应
 * 2. 若 HiveServer2 暂未启动或尚未跑批，自动无感降级到 Elasticsearch 实时聚合，保证大盘零空屏
 */
@Service
public class HiveMetricsService {

    private static final Logger log = LoggerFactory.getLogger(HiveMetricsService.class);
    private static final long HIVE_COOLDOWN_MS = 60_000L;
    private static final int HIVE_TCP_PROBE_TIMEOUT_MS = 150;
    private static final Pattern HIVE_URL_PATTERN = Pattern.compile("jdbc:hive2://([^:/]+):(\\d+)");

    @Value("${spring.datasource.url:jdbc:hive2://localhost:10009/kkbox_db}")
    private String hiveJdbcUrl = "jdbc:hive2://localhost:10009/kkbox_db";

    private volatile long hiveUnavailableUntilMs = 0L;

    @Autowired(required = false)
    private JdbcTemplate jdbcTemplate;

    @Autowired
    private EsUserService esUserService;

    @Cacheable(value = "metrics", key = "'overview-kpi'")
    public Map<String, Object> getOverviewKpi() {
        List<Map<String, Object>> rows = queryHiveSafe(
                "SELECT total_users, city_count, active_users, active_rate, paid_users, paid_rate, " +
                "auto_renew_users, auto_renew_rate, avg_age, avg_tenure_months, max_tenure_months, " +
                "avg_actual_paid, avg_plan_days, avg_survival_days, churn_users, churn_rate " +
                "FROM ads_overview_kpi LIMIT 1"
        );
        if (!rows.isEmpty()) {
            return rows.get(0);
        }
        return esUserService.computeOverviewKpiFromEs();
    }

    @Cacheable(value = "metrics", key = "'demographics'")
    public List<Map<String, Object>> getDemographics() {
        List<Map<String, Object>> rows = queryHiveSafe(
                "SELECT city, age_group, gender, user_count, paid_user_count, auto_renew_count FROM ads_demographics"
        );
        return rows.isEmpty() ? esUserService.computeDemographicsFromEs() : rows;
    }

    @Cacheable(value = "metrics", key = "'subscription-trends'")
    public List<Map<String, Object>> getSubscriptionTrends() {
        List<Map<String, Object>> rows = queryHiveSafe(
                "SELECT subscription_type, user_count, avg_tenure_months, avg_actual_paid, avg_plan_days, " +
                "auto_renew_rate, churn_rate, avg_survival_days FROM ads_subscription_trends"
        );
        return rows.isEmpty() ? esUserService.computeSubscriptionTrendsFromEs() : rows;
    }

    @Cacheable(value = "metrics", key = "'channel-behavior'")
    public List<Map<String, Object>> getChannelBehavior() {
        List<Map<String, Object>> rows = queryHiveSafe(
                "SELECT registered_via, user_count, avg_tenure_months, avg_actual_paid, " +
                "auto_renew_rate, churn_rate, avg_survival_days FROM ads_channel_behavior"
        );
        return rows.isEmpty() ? esUserService.computeChannelBehaviorFromEs() : rows;
    }

    @Cacheable(value = "metrics", key = "'city-distribution'")
    public List<Map<String, Object>> getCityDistribution() {
        List<Map<String, Object>> rows = queryHiveSafe(
                "SELECT city, user_count, avg_actual_paid, avg_tenure_months, auto_renew_rate, churn_rate " +
                "FROM ads_city_distribution"
        );
        return rows.isEmpty() ? esUserService.computeCityDistributionFromEs() : rows;
    }

    @Cacheable(value = "metrics", key = "'payment-pricing'")
    public List<Map<String, Object>> getPaymentPricing() {
        List<Map<String, Object>> rows = queryHiveSafe(
                "SELECT price_bucket, bucket_type, user_count, avg_actual_paid, churn_rate FROM ads_payment_pricing"
        );
        return rows.isEmpty() ? esUserService.computePaymentPricingFromEs() : rows;
    }

    @Cacheable(value = "metrics", key = "'renewal-churn'")
    public List<Map<String, Object>> getRenewalChurn() {
        List<Map<String, Object>> rows = queryHiveSafe(
                "SELECT city, subscription_type, total_users, paid_users, auto_renew_users, churn_users FROM ads_renewal_churn"
        );
        return rows.isEmpty() ? esUserService.computeRenewalChurnFromEs() : rows;
    }

    @Cacheable(value = "metrics", key = "'signup-cohort'")
    public List<Map<String, Object>> getSignupCohort() {
        List<Map<String, Object>> rows = queryHiveSafe(
                "SELECT signup_year, user_count, paid_rate, auto_renew_rate, churn_rate, avg_actual_paid " +
                "FROM ads_signup_cohort ORDER BY signup_year"
        );
        return rows.isEmpty() ? esUserService.computeSignupCohortFromEs() : rows;
    }

    @Cacheable(value = "metrics", key = "'survival-winback'")
    public Map<String, Object> getSurvivalAndWinback() {
        return esUserService.computeSurvivalAndWinbackFromEs();
    }

    @CacheEvict(value = "metrics", allEntries = true)
    public void evictAllCaches() {
        this.hiveUnavailableUntilMs = 0L;
        log.info("Evicted all cached metrics.");
    }

    public static InetSocketAddress parseHiveHostPort(String jdbcUrl) {
        if (jdbcUrl != null) {
            Matcher m = HIVE_URL_PATTERN.matcher(jdbcUrl.trim());
            if (m.find()) {
                try {
                    return new InetSocketAddress(m.group(1), Integer.parseInt(m.group(2)));
                } catch (NumberFormatException ignored) {
                    // fall through to default
                }
            }
        }
        return new InetSocketAddress("localhost", 10009);
    }

    private boolean isHiveEndpointReachable() {
        InetSocketAddress endpoint = parseHiveHostPort(hiveJdbcUrl);
        try (Socket socket = new Socket()) {
            socket.connect(endpoint, HIVE_TCP_PROBE_TIMEOUT_MS);
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    public List<Map<String, Object>> queryHiveSafe(String sql) {
        if (jdbcTemplate == null) {
            return Collections.emptyList();
        }
        long now = System.currentTimeMillis();
        if (now < hiveUnavailableUntilMs) {
            return Collections.emptyList();
        }
        if (!isHiveEndpointReachable()) {
            hiveUnavailableUntilMs = now + HIVE_COOLDOWN_MS;
            InetSocketAddress ep = parseHiveHostPort(hiveJdbcUrl);
            log.info("HiveServer2 ({}:{}) unreachable — fast-failing to Elasticsearch for {}s",
                    ep.getHostString(), ep.getPort(), HIVE_COOLDOWN_MS / 1000);
            return Collections.emptyList();
        }
        try {
            List<Map<String, Object>> result = jdbcTemplate.queryForList(sql);
            return result != null ? result : Collections.emptyList();
        } catch (Exception e) {
            hiveUnavailableUntilMs = System.currentTimeMillis() + HIVE_COOLDOWN_MS;
            log.warn("Hive query failed (falling back to ES aggregation for {}s): {}",
                    HIVE_COOLDOWN_MS / 1000, e.getMessage());
            return Collections.emptyList();
        }
    }
}
