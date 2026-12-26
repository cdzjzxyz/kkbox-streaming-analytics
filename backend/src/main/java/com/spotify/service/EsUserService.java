package com.spotify.service;

import com.spotify.model.UserDocument;
import com.spotify.repository.EsUserRepository;
import org.elasticsearch.index.query.BoolQueryBuilder;
import org.elasticsearch.index.query.QueryBuilders;
import org.elasticsearch.index.query.functionscore.ScoreFunctionBuilders;
import org.elasticsearch.search.aggregations.Aggregation;
import org.elasticsearch.search.aggregations.AggregationBuilders;
import org.elasticsearch.search.aggregations.Aggregations;
import org.elasticsearch.search.aggregations.bucket.filter.Filter;
import org.elasticsearch.search.aggregations.bucket.filter.Filters;
import org.elasticsearch.search.aggregations.bucket.filter.FiltersAggregator;
import org.elasticsearch.search.aggregations.bucket.histogram.Histogram;
import org.elasticsearch.search.aggregations.bucket.range.Range;
import org.elasticsearch.search.aggregations.bucket.terms.Terms;
import org.elasticsearch.search.aggregations.metrics.Avg;
import org.elasticsearch.search.aggregations.metrics.Cardinality;
import org.elasticsearch.search.aggregations.metrics.ParsedStats;
import org.elasticsearch.search.aggregations.metrics.Percentile;
import org.elasticsearch.search.aggregations.metrics.Percentiles;
import org.elasticsearch.search.aggregations.metrics.Sum;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.cache.Cache;
import org.springframework.cache.CacheManager;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.elasticsearch.core.AggregationsContainer;
import org.springframework.data.elasticsearch.core.ElasticsearchOperations;
import org.springframework.data.elasticsearch.core.SearchHit;
import org.springframework.data.elasticsearch.core.SearchHits;
import org.springframework.data.elasticsearch.core.query.NativeSearchQuery;
import org.springframework.data.elasticsearch.core.query.NativeSearchQueryBuilder;
import org.springframework.data.support.PageableExecutionUtils;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;
import org.springframework.web.multipart.MultipartFile;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.TreeMap;
import java.util.stream.Collectors;

@Service
public class EsUserService {

    private static final Set<String> KEYWORD_SORT_FIELDS = new HashSet<>(Arrays.asList(
            "city", "gender", "registered_via", "subscription_type", "subscription_status"
    ));

    private static final String[] TEXT_SEARCH_FIELDS = {
            "city", "gender", "registered_via", "subscription_type", "subscription_status"
    };

    @Autowired
    private EsUserRepository esUserRepository;

    @Autowired
    private ElasticsearchOperations elasticsearchOperations;

    @Autowired(required = false)
    private CacheManager cacheManager;

    private void evictMetricsCache() {
        if (cacheManager != null) {
            Cache cache = cacheManager.getCache("metrics");
            if (cache != null) {
                cache.clear();
            }
        }
    }

    public Optional<UserDocument> getUserById(String id) {
        if (esUserRepository.existsById(id)) {
            return esUserRepository.findById(id);
        }
        try {
            Long userIdLong = Long.parseLong(id.trim());
            NativeSearchQuery query = new NativeSearchQueryBuilder()
                    .withQuery(QueryBuilders.termQuery("user_id", userIdLong))
                    .withMaxResults(1)
                    .build();
            SearchHits<UserDocument> hits = elasticsearchOperations.search(query, UserDocument.class);
            if (hits.hasSearchHits()) {
                return Optional.of(hits.getSearchHit(0).getContent());
            }
        } catch (NumberFormatException ignored) {
        }
        return Optional.empty();
    }

    public UserDocument saveUser(UserDocument user) {
        if (user.getPlan_list_price() != null && user.getActual_amount_paid() != null) {
            user.setDiscount_amount(Math.max(0, user.getPlan_list_price() - user.getActual_amount_paid()));
        }
        if (user.getIs_churn() != null) {
            user.setSubscription_status(user.getIs_churn() == 0 ? "Active" : "Churned");
        }
        UserDocument saved = esUserRepository.save(user);
        evictMetricsCache();
        return saved;
    }

    public void deleteUser(String id) {
        esUserRepository.deleteById(id);
        evictMetricsCache();
    }

    public Page<UserDocument> searchUsers(
            String keyword, String city, String registeredVia, String subscriptionType,
            String sortBy, String sortOrder, int page, int size) {

        int safeSize = Math.max(1, Math.min(size, 500));
        int safePage = Math.max(0, page);
        if ((long) (safePage + 1) * safeSize > 10000L) {
            safePage = Math.max(0, (10000 / safeSize) - 1);
        }

        Sort sort = Sort.unsorted();
        if (StringUtils.hasText(sortBy)) {
            Sort.Direction direction = "desc".equalsIgnoreCase(sortOrder) ? Sort.Direction.DESC : Sort.Direction.ASC;
            String sortField = KEYWORD_SORT_FIELDS.contains(sortBy) ? sortBy + ".keyword" : sortBy;
            sort = Sort.by(direction, sortField);
        }
        Pageable pageable = PageRequest.of(safePage, safeSize, sort);
        BoolQueryBuilder boolQuery = QueryBuilders.boolQuery();

        if (StringUtils.hasText(keyword)) {
            String trimmed = keyword.trim();
            BoolQueryBuilder keywordQuery = QueryBuilders.boolQuery();
            keywordQuery.should(QueryBuilders.multiMatchQuery(trimmed, TEXT_SEARCH_FIELDS));
            String escaped = trimmed
                    .replace("\\", "\\\\")
                    .replace("?", "\\?")
                    .replace("*", "\\*");
            String wildcard = "*" + escaped + "*";
            for (String field : TEXT_SEARCH_FIELDS) {
                keywordQuery.should(QueryBuilders.wildcardQuery(field + ".keyword", wildcard).caseInsensitive(true));
            }
            keywordQuery.should(QueryBuilders.termQuery("msno", trimmed));
            if (trimmed.matches("\\d+")) {
                keywordQuery.should(QueryBuilders.termQuery("user_id", trimmed));
            }
            keywordQuery.minimumShouldMatch(1);
            boolQuery.must(keywordQuery);
        }

        if (StringUtils.hasText(city)) {
            boolQuery.filter(QueryBuilders.termQuery("city.keyword", city));
        }

        if (StringUtils.hasText(registeredVia)) {
            boolQuery.filter(QueryBuilders.termQuery("registered_via.keyword", registeredVia));
        }

        if (StringUtils.hasText(subscriptionType)) {
            boolQuery.filter(QueryBuilders.termQuery("subscription_type.keyword", subscriptionType));
        }

        NativeSearchQuery searchQuery = new NativeSearchQueryBuilder()
                .withQuery(boolQuery)
                .withPageable(pageable)
                .withTrackTotalHits(true)
                .build();

        SearchHits<UserDocument> searchHits = elasticsearchOperations.search(searchQuery, UserDocument.class);
        List<UserDocument> content = searchHits.get().map(SearchHit::getContent).collect(Collectors.toList());
        return PageableExecutionUtils.getPage(content, pageable, searchHits::getTotalHits);
    }

    public List<UserDocument> getRandomSample(int size) {
        int safeSize = Math.max(10, Math.min(size, 500));
        NativeSearchQuery query = new NativeSearchQueryBuilder()
                .withQuery(QueryBuilders.functionScoreQuery(
                        QueryBuilders.matchAllQuery(),
                        ScoreFunctionBuilders.randomFunction()
                ))
                .withMaxResults(safeSize)
                .build();
        SearchHits<UserDocument> hits = elasticsearchOperations.search(query, UserDocument.class);
        return hits.get().map(SearchHit::getContent).collect(Collectors.toList());
    }

    public Map<String, Object> refreshIndexAndClearCache() {
        elasticsearchOperations.indexOps(UserDocument.class).refresh();
        evictMetricsCache();
        long totalDocs = esUserRepository.count();
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("success", true);
        result.put("index", "spotify_users");
        result.put("totalDocs", totalDocs);
        result.put("refreshedAt", Instant.now().toString());
        result.put("message", "Elasticsearch 真实 KKBox 索引已刷新并清理大盘聚合缓存，当前文档总数：" + totalDocs);
        return result;
    }

    public String exportUsersCsv(int limit) {
        int safeLimit = Math.max(100, Math.min(limit, 5000));
        NativeSearchQuery query = new NativeSearchQueryBuilder()
                .withQuery(QueryBuilders.matchAllQuery())
                .withPageable(PageRequest.of(0, safeLimit))
                .build();
        SearchHits<UserDocument> hits = elasticsearchOperations.search(query, UserDocument.class);
        StringBuilder sb = new StringBuilder();
        sb.append("user_id,msno,city,age,gender,registered_via,signup_date,tenure_days,payment_plan_days,subscription_type,plan_list_price,actual_amount_paid,discount_amount,is_auto_renew,is_cancel,n_prev_churns,days_between_subs,survival_days,is_churn,subscription_status\n");
        for (SearchHit<UserDocument> hit : hits) {
            UserDocument u = hit.getContent();
            sb.append(csvVal(u.getUser_id())).append(',')
              .append(csvVal(u.getMsno())).append(',')
              .append(csvVal(u.getCity())).append(',')
              .append(csvVal(u.getAge())).append(',')
              .append(csvVal(u.getGender())).append(',')
              .append(csvVal(u.getRegistered_via())).append(',')
              .append(csvVal(u.getSignup_date())).append(',')
              .append(csvVal(u.getTenure_days())).append(',')
              .append(csvVal(u.getPayment_plan_days())).append(',')
              .append(csvVal(u.getSubscription_type())).append(',')
              .append(csvVal(u.getPlan_list_price())).append(',')
              .append(csvVal(u.getActual_amount_paid())).append(',')
              .append(csvVal(u.getDiscount_amount())).append(',')
              .append(csvVal(u.getIs_auto_renew())).append(',')
              .append(csvVal(u.getIs_cancel())).append(',')
              .append(csvVal(u.getN_prev_churns())).append(',')
              .append(csvVal(u.getDays_between_subs())).append(',')
              .append(csvVal(u.getSurvival_days())).append(',')
              .append(csvVal(u.getIs_churn())).append(',')
              .append(csvVal(u.getSubscription_status())).append('\n');
        }
        return sb.toString();
    }

    private String csvVal(Object v) {
        if (v == null) return "";
        String s = String.valueOf(v);
        if (s.contains(",") || s.contains("\"") || s.contains("\n")) {
            return "\"" + s.replace("\"", "\"\"") + "\"";
        }
        return s;
    }

    public Map<String, Object> getUserStats() {
        String[] numericFields = {
                "age", "tenure_days", "payment_plan_days",
                "plan_list_price", "actual_amount_paid", "discount_amount",
                "survival_days", "is_auto_renew", "is_churn"
        };
        String[] termFields = {
                "city", "gender", "registered_via", "subscription_type", "subscription_status"
        };

        NativeSearchQueryBuilder builder = new NativeSearchQueryBuilder()
                .withQuery(QueryBuilders.matchAllQuery())
                .withTrackTotalHits(true)
                .withMaxResults(0);

        for (String field : numericFields) {
            builder.addAggregation(AggregationBuilders.stats(field).field(field));
            builder.addAggregation(AggregationBuilders.percentiles(field + "_pct")
                    .field(field)
                    .percentiles(1, 5, 10, 20, 25, 30, 40, 50, 60, 70, 75, 80, 90, 95, 99));
        }
        for (String field : termFields) {
            builder.addAggregation(AggregationBuilders.terms(field).field(field + ".keyword").size(50));
        }
        builder.addAggregation(AggregationBuilders.histogram("age_hist").field("age").interval(3));

        SearchHits<UserDocument> searchHits = elasticsearchOperations.search(builder.build(), UserDocument.class);

        Map<String, Object> result = new HashMap<>();
        result.put("totalUsers", searchHits.getTotalHits());

        Map<String, Object> numericStats = new HashMap<>();
        Map<String, Object> percentileStats = new HashMap<>();
        Map<String, Object> termStats = new HashMap<>();
        List<Map<String, Object>> ageHistogram = new ArrayList<>();

        Aggregations esAggs = unwrapAggs(searchHits);
        if (esAggs != null) {
            for (Aggregation aggregation : esAggs) {
                String name = aggregation.getName();
                if (aggregation instanceof ParsedStats) {
                    ParsedStats stats = (ParsedStats) aggregation;
                    Map<String, Double> s = new HashMap<>();
                    s.put("min", stats.getMin());
                    s.put("max", stats.getMax());
                    s.put("avg", stats.getAvg());
                    s.put("count", (double) stats.getCount());
                    numericStats.put(name, s);
                } else if (aggregation instanceof Percentiles) {
                    Percentiles pcts = (Percentiles) aggregation;
                    Map<String, Double> pMap = new LinkedHashMap<>();
                    for (Percentile p : pcts) {
                        pMap.put(String.valueOf((int) Math.round(p.getPercent())), round2(p.getValue()));
                    }
                    String fieldKey = name.endsWith("_pct") ? name.substring(0, name.length() - 4) : name;
                    percentileStats.put(fieldKey, pMap);
                } else if (aggregation instanceof Histogram) {
                    Histogram hist = (Histogram) aggregation;
                    for (Histogram.Bucket b : hist.getBuckets()) {
                        Map<String, Object> item = new LinkedHashMap<>();
                        item.put("age", ((Number) b.getKey()).intValue());
                        item.put("count", b.getDocCount());
                        ageHistogram.add(item);
                    }
                } else if (aggregation instanceof Terms) {
                    Terms terms = (Terms) aggregation;
                    List<Map<String, Object>> buckets = new ArrayList<>();
                    for (Terms.Bucket bucket : terms.getBuckets()) {
                        Map<String, Object> b = new HashMap<>();
                        b.put("key", bucket.getKeyAsString());
                        b.put("count", bucket.getDocCount());
                        buckets.add(b);
                    }
                    termStats.put(name, buckets);
                }
            }
        }

        result.put("numericStats", numericStats);
        result.put("percentiles", percentileStats);
        result.put("ageHistogram", ageHistogram);
        result.put("termStats", termStats);
        return result;
    }

    // =========================================================================
    // ES 实时聚合兜底计算方法（与 Hive ADS 8 张 KKBox 集市表结构 100% 一致）
    // =========================================================================

    public Map<String, Object> computeOverviewKpiFromEs() {
        NativeSearchQuery query = new NativeSearchQueryBuilder()
                .withQuery(QueryBuilders.matchAllQuery())
                .withTrackTotalHits(true)
                .withMaxResults(0)
                .addAggregation(AggregationBuilders.cardinality("city_count").field("city.keyword"))
                .addAggregation(AggregationBuilders.filter("active_users", QueryBuilders.termQuery("is_churn", 0)))
                .addAggregation(AggregationBuilders.filter("paid_users", QueryBuilders.rangeQuery("actual_amount_paid").gt(0)))
                .addAggregation(AggregationBuilders.filter("auto_renew_users", QueryBuilders.termQuery("is_auto_renew", 1)))
                .addAggregation(AggregationBuilders.sum("churn_users").field("is_churn"))
                .addAggregation(AggregationBuilders.stats("age_stats").field("age"))
                .addAggregation(AggregationBuilders.stats("tenure_stats").field("tenure_days"))
                .addAggregation(AggregationBuilders.avg("avg_paid").field("actual_amount_paid"))
                .addAggregation(AggregationBuilders.avg("avg_plan_days").field("payment_plan_days"))
                .addAggregation(AggregationBuilders.avg("avg_survival").field("survival_days"))
                .build();

        SearchHits<UserDocument> hits = elasticsearchOperations.search(query, UserDocument.class);
        long total = hits.getTotalHits();
        Aggregations aggs = unwrapAggs(hits);
        Map<String, Object> kpi = new LinkedHashMap<>();
        kpi.put("total_users", total);
        if (aggs == null || total == 0) {
            return kpi;
        }
        long cities = ((Cardinality) aggs.get("city_count")).getValue();
        long active = ((Filter) aggs.get("active_users")).getDocCount();
        long paid = ((Filter) aggs.get("paid_users")).getDocCount();
        long autoRenew = ((Filter) aggs.get("auto_renew_users")).getDocCount();
        long churn = Math.round(((Sum) aggs.get("churn_users")).getValue());
        ParsedStats ageStats = aggs.get("age_stats");
        ParsedStats tenureStats = aggs.get("tenure_stats");
        Avg avgPaid = aggs.get("avg_paid");
        Avg avgPlan = aggs.get("avg_plan_days");
        Avg avgSurvival = aggs.get("avg_survival");

        kpi.put("city_count", cities);
        kpi.put("active_users", active);
        kpi.put("active_rate", round2(active * 100.0 / total));
        kpi.put("paid_users", paid);
        kpi.put("paid_rate", round2(paid * 100.0 / total));
        kpi.put("auto_renew_users", autoRenew);
        kpi.put("auto_renew_rate", round2(autoRenew * 100.0 / total));
        kpi.put("avg_age", round2(ageStats.getAvg()));
        kpi.put("avg_tenure_months", round2(tenureStats.getAvg() / 30.4375));
        kpi.put("max_tenure_months", round2(tenureStats.getMax() / 30.4375));
        kpi.put("avg_actual_paid", round2(avgPaid.getValue()));
        kpi.put("avg_plan_days", round2(avgPlan.getValue()));
        kpi.put("avg_survival_days", round2(avgSurvival.getValue()));
        kpi.put("churn_users", churn);
        kpi.put("churn_rate", round2(churn * 100.0 / total));
        return kpi;
    }

    public List<Map<String, Object>> computeDemographicsFromEs() {
        NativeSearchQuery query = new NativeSearchQueryBuilder()
                .withQuery(QueryBuilders.matchAllQuery())
                .withTrackTotalHits(true)
                .withMaxResults(0)
                .addAggregation(
                        AggregationBuilders.terms("by_city").field("city.keyword").size(30)
                                .subAggregation(
                                        AggregationBuilders.range("by_age").field("age")
                                                .addRange("< 20", 0, 20)
                                                .addRange("20-29", 20, 30)
                                                .addRange("30-39", 30, 40)
                                                .addRange("40-49", 40, 50)
                                                .addUnboundedFrom("50+", 50)
                                                .subAggregation(
                                                        AggregationBuilders.terms("by_gender").field("gender.keyword").size(5)
                                                                .subAggregation(AggregationBuilders.filter("paid", QueryBuilders.rangeQuery("actual_amount_paid").gt(0)))
                                                                .subAggregation(AggregationBuilders.filter("auto_renew", QueryBuilders.termQuery("is_auto_renew", 1)))
                                                )
                                )
                )
                .build();

        SearchHits<UserDocument> hits = elasticsearchOperations.search(query, UserDocument.class);
        Aggregations aggs = unwrapAggs(hits);
        if (aggs == null) return Collections.emptyList();

        List<Map<String, Object>> rows = new ArrayList<>();
        Terms byCity = aggs.get("by_city");
        for (Terms.Bucket cb : byCity.getBuckets()) {
            Range byAge = cb.getAggregations().get("by_age");
            for (Range.Bucket ab : byAge.getBuckets()) {
                Terms byGender = ab.getAggregations().get("by_gender");
                for (Terms.Bucket gb : byGender.getBuckets()) {
                    Filter paid = gb.getAggregations().get("paid");
                    Filter ar = gb.getAggregations().get("auto_renew");
                    Map<String, Object> row = new LinkedHashMap<>();
                    row.put("city", cb.getKeyAsString());
                    row.put("age_group", ab.getKeyAsString());
                    row.put("gender", gb.getKeyAsString());
                    row.put("user_count", gb.getDocCount());
                    row.put("paid_user_count", paid.getDocCount());
                    row.put("auto_renew_count", ar.getDocCount());
                    rows.add(row);
                }
            }
        }
        return rows;
    }

    public List<Map<String, Object>> computeSubscriptionTrendsFromEs() {
        NativeSearchQuery query = new NativeSearchQueryBuilder()
                .withQuery(QueryBuilders.matchAllQuery())
                .withTrackTotalHits(true)
                .withMaxResults(0)
                .addAggregation(
                        AggregationBuilders.terms("by_sub").field("subscription_type.keyword").size(20)
                                .subAggregation(AggregationBuilders.avg("avg_tenure_days").field("tenure_days"))
                                .subAggregation(AggregationBuilders.avg("avg_paid").field("actual_amount_paid"))
                                .subAggregation(AggregationBuilders.avg("avg_plan_days").field("payment_plan_days"))
                                .subAggregation(AggregationBuilders.avg("ar_ratio").field("is_auto_renew"))
                                .subAggregation(AggregationBuilders.avg("churn_ratio").field("is_churn"))
                                .subAggregation(AggregationBuilders.avg("avg_survival").field("survival_days"))
                )
                .build();

        SearchHits<UserDocument> hits = elasticsearchOperations.search(query, UserDocument.class);
        Aggregations aggs = unwrapAggs(hits);
        if (aggs == null) return Collections.emptyList();

        List<Map<String, Object>> rows = new ArrayList<>();
        Terms bySub = aggs.get("by_sub");
        for (Terms.Bucket b : bySub.getBuckets()) {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("subscription_type", b.getKeyAsString());
            row.put("user_count", b.getDocCount());
            row.put("avg_tenure_months", round2(((Avg) b.getAggregations().get("avg_tenure_days")).getValue() / 30.4375));
            row.put("avg_actual_paid", round2(((Avg) b.getAggregations().get("avg_paid")).getValue()));
            row.put("avg_plan_days", round2(((Avg) b.getAggregations().get("avg_plan_days")).getValue()));
            row.put("auto_renew_rate", round2(((Avg) b.getAggregations().get("ar_ratio")).getValue() * 100.0));
            row.put("churn_rate", round2(((Avg) b.getAggregations().get("churn_ratio")).getValue() * 100.0));
            row.put("avg_survival_days", round2(((Avg) b.getAggregations().get("avg_survival")).getValue()));
            rows.add(row);
        }
        return rows;
    }

    public List<Map<String, Object>> computeChannelBehaviorFromEs() {
        NativeSearchQuery query = new NativeSearchQueryBuilder()
                .withQuery(QueryBuilders.matchAllQuery())
                .withTrackTotalHits(true)
                .withMaxResults(0)
                .addAggregation(
                        AggregationBuilders.terms("by_channel").field("registered_via.keyword").size(20)
                                .subAggregation(AggregationBuilders.avg("avg_tenure_days").field("tenure_days"))
                                .subAggregation(AggregationBuilders.avg("avg_paid").field("actual_amount_paid"))
                                .subAggregation(AggregationBuilders.avg("ar_ratio").field("is_auto_renew"))
                                .subAggregation(AggregationBuilders.avg("churn_ratio").field("is_churn"))
                                .subAggregation(AggregationBuilders.avg("avg_survival").field("survival_days"))
                )
                .build();

        SearchHits<UserDocument> hits = elasticsearchOperations.search(query, UserDocument.class);
        Aggregations aggs = unwrapAggs(hits);
        if (aggs == null) return Collections.emptyList();

        List<Map<String, Object>> rows = new ArrayList<>();
        Terms byCh = aggs.get("by_channel");
        for (Terms.Bucket b : byCh.getBuckets()) {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("registered_via", b.getKeyAsString());
            row.put("user_count", b.getDocCount());
            row.put("avg_tenure_months", round2(((Avg) b.getAggregations().get("avg_tenure_days")).getValue() / 30.4375));
            row.put("avg_actual_paid", round2(((Avg) b.getAggregations().get("avg_paid")).getValue()));
            row.put("auto_renew_rate", round2(((Avg) b.getAggregations().get("ar_ratio")).getValue() * 100.0));
            row.put("churn_rate", round2(((Avg) b.getAggregations().get("churn_ratio")).getValue() * 100.0));
            row.put("avg_survival_days", round2(((Avg) b.getAggregations().get("avg_survival")).getValue()));
            rows.add(row);
        }
        return rows;
    }

    public List<Map<String, Object>> computeCityDistributionFromEs() {
        NativeSearchQuery query = new NativeSearchQueryBuilder()
                .withQuery(QueryBuilders.matchAllQuery())
                .withTrackTotalHits(true)
                .withMaxResults(0)
                .addAggregation(
                        AggregationBuilders.terms("by_city").field("city.keyword").size(30)
                                .subAggregation(AggregationBuilders.avg("avg_paid").field("actual_amount_paid"))
                                .subAggregation(AggregationBuilders.avg("avg_tenure_days").field("tenure_days"))
                                .subAggregation(AggregationBuilders.avg("ar_ratio").field("is_auto_renew"))
                                .subAggregation(AggregationBuilders.avg("churn_ratio").field("is_churn"))
                )
                .build();

        SearchHits<UserDocument> hits = elasticsearchOperations.search(query, UserDocument.class);
        Aggregations aggs = unwrapAggs(hits);
        if (aggs == null) return Collections.emptyList();

        List<Map<String, Object>> rows = new ArrayList<>();
        Terms byCity = aggs.get("by_city");
        for (Terms.Bucket b : byCity.getBuckets()) {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("city", b.getKeyAsString());
            row.put("user_count", b.getDocCount());
            row.put("avg_actual_paid", round2(((Avg) b.getAggregations().get("avg_paid")).getValue()));
            row.put("avg_tenure_months", round2(((Avg) b.getAggregations().get("avg_tenure_days")).getValue() / 30.4375));
            row.put("auto_renew_rate", round2(((Avg) b.getAggregations().get("ar_ratio")).getValue() * 100.0));
            row.put("churn_rate", round2(((Avg) b.getAggregations().get("churn_ratio")).getValue() * 100.0));
            rows.add(row);
        }
        return rows;
    }

    public List<Map<String, Object>> computePaymentPricingFromEs() {
        NativeSearchQuery query = new NativeSearchQueryBuilder()
                .withQuery(QueryBuilders.matchAllQuery())
                .withTrackTotalHits(true)
                .withMaxResults(0)
                .addAggregation(
                        AggregationBuilders.range("price_tiers").field("actual_amount_paid")
                                .addRange("0元免费/体验", 0, 1)
                                .addRange("1-100元优惠月卡", 1, 101)
                                .addRange("101-160元标准月卡", 101, 161)
                                .addRange("161-500元季卡/进阶", 161, 501)
                                .addRange("501-1000元半年卡", 501, 1001)
                                .addUnboundedFrom("1000元以上年卡VIP", 1001)
                                .subAggregation(AggregationBuilders.avg("avg_paid").field("actual_amount_paid"))
                                .subAggregation(AggregationBuilders.avg("churn_ratio").field("is_churn"))
                )
                .build();

        SearchHits<UserDocument> hits = elasticsearchOperations.search(query, UserDocument.class);
        Aggregations aggs = unwrapAggs(hits);
        if (aggs == null) return Collections.emptyList();

        List<Map<String, Object>> rows = new ArrayList<>();
        Range tiers = aggs.get("price_tiers");
        for (Range.Bucket b : tiers.getBuckets()) {
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("price_bucket", b.getKeyAsString());
            row.put("bucket_type", "price_tier");
            row.put("user_count", b.getDocCount());
            row.put("avg_actual_paid", round2(((Avg) b.getAggregations().get("avg_paid")).getValue()));
            row.put("churn_rate", round2(((Avg) b.getAggregations().get("churn_ratio")).getValue() * 100.0));
            rows.add(row);
        }
        return rows;
    }

    public List<Map<String, Object>> computeRenewalChurnFromEs() {
        NativeSearchQuery query = new NativeSearchQueryBuilder()
                .withQuery(QueryBuilders.matchAllQuery())
                .withTrackTotalHits(true)
                .withMaxResults(0)
                .addAggregation(
                        AggregationBuilders.terms("by_city").field("city.keyword").size(30)
                                .subAggregation(
                                        AggregationBuilders.terms("by_sub").field("subscription_type.keyword").size(10)
                                                .subAggregation(AggregationBuilders.filter("paid", QueryBuilders.rangeQuery("actual_amount_paid").gt(0)))
                                                .subAggregation(AggregationBuilders.filter("auto_renew", QueryBuilders.termQuery("is_auto_renew", 1)))
                                                .subAggregation(AggregationBuilders.sum("churn").field("is_churn"))
                                )
                )
                .build();

        SearchHits<UserDocument> hits = elasticsearchOperations.search(query, UserDocument.class);
        Aggregations aggs = unwrapAggs(hits);
        if (aggs == null) return Collections.emptyList();

        List<Map<String, Object>> rows = new ArrayList<>();
        Terms byCity = aggs.get("by_city");
        for (Terms.Bucket cb : byCity.getBuckets()) {
            Terms bySub = cb.getAggregations().get("by_sub");
            for (Terms.Bucket sb : bySub.getBuckets()) {
                Map<String, Object> row = new LinkedHashMap<>();
                row.put("city", cb.getKeyAsString());
                row.put("subscription_type", sb.getKeyAsString());
                row.put("total_users", sb.getDocCount());
                row.put("paid_users", ((Filter) sb.getAggregations().get("paid")).getDocCount());
                row.put("auto_renew_users", ((Filter) sb.getAggregations().get("auto_renew")).getDocCount());
                row.put("churn_users", Math.round(((Sum) sb.getAggregations().get("churn")).getValue()));
                rows.add(row);
            }
        }
        return rows;
    }

    private static final int[] KM_GRID_DAYS = {
            0, 7, 15, 30, 45, 60, 75, 90, 120, 150, 180,
            210, 240, 270, 300, 330, 365, 400, 450, 500, 550, 600, 660, 730, 820
    };

    /**
     * 基于 Elasticsearch 实时聚合计算：
     * 1. Kaplan-Meier 精确生存留存曲线 (按全量、自动续费分组、核心套餐分层)
     * 2. 主动退订 (is_cancel=1) vs 被动断续流失归因拆解
     * 3. 沉默回流黄金召回窗口 (days_between_subs > 0) 与历史多次回流分布 (n_prev_churns)
     */
    public Map<String, Object> computeSurvivalAndWinbackFromEs() {
        BoolQueryBuilder voluntaryCancelChurnQ = QueryBuilders.boolQuery()
                .must(QueryBuilders.termQuery("is_churn", 1))
                .must(QueryBuilders.termQuery("is_cancel", 1));
        BoolQueryBuilder voluntaryCancelPendingQ = QueryBuilders.boolQuery()
                .must(QueryBuilders.termQuery("is_churn", 0))
                .must(QueryBuilders.termQuery("is_cancel", 1));
        BoolQueryBuilder passiveManualChurnQ = QueryBuilders.boolQuery()
                .must(QueryBuilders.termQuery("is_churn", 1))
                .must(QueryBuilders.termQuery("is_cancel", 0))
                .must(QueryBuilders.termQuery("is_auto_renew", 0));
        BoolQueryBuilder passiveAutoChurnQ = QueryBuilders.boolQuery()
                .must(QueryBuilders.termQuery("is_churn", 1))
                .must(QueryBuilders.termQuery("is_cancel", 0))
                .must(QueryBuilders.termQuery("is_auto_renew", 1));

        NativeSearchQuery query = new NativeSearchQueryBuilder()
                .withQuery(QueryBuilders.matchAllQuery())
                .withTrackTotalHits(true)
                .withMaxResults(0)
                // 1. Kaplan-Meier exact daily histogram (All, Auto-Renew, Plan Tiers)
                .addAggregation(
                        AggregationBuilders.histogram("km_all").field("survival_days").interval(1).minDocCount(1)
                                .subAggregation(AggregationBuilders.sum("events").field("is_churn"))
                )
                .addAggregation(
                        AggregationBuilders.terms("km_by_auto_renew").field("is_auto_renew").size(5)
                                .subAggregation(
                                        AggregationBuilders.histogram("km_hist").field("survival_days").interval(1).minDocCount(1)
                                                .subAggregation(AggregationBuilders.sum("events").field("is_churn"))
                                )
                )
                .addAggregation(
                        AggregationBuilders.terms("km_by_plan").field("subscription_type.keyword").size(10)
                                .subAggregation(
                                        AggregationBuilders.histogram("km_hist").field("survival_days").interval(1).minDocCount(1)
                                                .subAggregation(AggregationBuilders.sum("events").field("is_churn"))
                                )
                )
                // 2. Voluntary vs Passive churn attribution
                .addAggregation(AggregationBuilders.filter("retained_active", QueryBuilders.termQuery("is_churn", 0)))
                .addAggregation(AggregationBuilders.filter("voluntary_cancel_churn", voluntaryCancelChurnQ))
                .addAggregation(AggregationBuilders.filter("voluntary_cancel_pending", voluntaryCancelPendingQ))
                .addAggregation(AggregationBuilders.filter("passive_manual_churn", passiveManualChurnQ))
                .addAggregation(AggregationBuilders.filter("passive_auto_churn", passiveAutoChurnQ))
                // 3. Win-back golden window & repeat returner stats
                .addAggregation(
                        AggregationBuilders.filter("winback_pool", QueryBuilders.rangeQuery("days_between_subs").gt(0))
                                .subAggregation(AggregationBuilders.percentiles("gap_pct").field("days_between_subs").percentiles(50.0))
                                .subAggregation(AggregationBuilders.avg("avg_gap").field("days_between_subs"))
                                .subAggregation(AggregationBuilders.avg("avg_wb_paid").field("actual_amount_paid"))
                                .subAggregation(AggregationBuilders.avg("avg_wb_surv").field("survival_days"))
                                .subAggregation(
                                        AggregationBuilders.range("gap_windows").field("days_between_subs")
                                                .addRange("31-45天", 31, 46)
                                                .addRange("46-60天", 46, 61)
                                                .addRange("61-90天", 61, 91)
                                                .addRange("91-180天", 91, 181)
                                                .addRange("181-365天", 181, 366)
                                                .addUnboundedFrom("365天+", 366)
                                                .subAggregation(AggregationBuilders.avg("avg_surv").field("survival_days"))
                                                .subAggregation(AggregationBuilders.avg("avg_paid").field("actual_amount_paid"))
                                                .subAggregation(AggregationBuilders.avg("ar_ratio").field("is_auto_renew"))
                                )
                )
                .addAggregation(
                        AggregationBuilders.filter("repeat_returners", QueryBuilders.rangeQuery("n_prev_churns").gt(0))
                                .subAggregation(AggregationBuilders.terms("by_prev_churns").field("n_prev_churns").size(10))
                )
                .build();

        SearchHits<UserDocument> hits = elasticsearchOperations.search(query, UserDocument.class);
        Aggregations aggs = unwrapAggs(hits);
        if (aggs == null) {
            return Collections.emptyMap();
        }
        Histogram kmAllHist = aggs.get("km_all");
        long kmAllDocSum = 0;
        if (kmAllHist != null) {
            for (Histogram.Bucket b : kmAllHist.getBuckets()) {
                kmAllDocSum += b.getDocCount();
            }
        }
        long totalUsers = Math.max(hits.getTotalHits(), kmAllDocSum);
        if (totalUsers == 0) {
            return Collections.emptyMap();
        }

        Map<String, Object> result = new LinkedHashMap<>();
        result.put("total_users", totalUsers);
        result.put("grid_days", KM_GRID_DAYS);

        // Build KM curves
        Map<String, Object> kmSection = new LinkedHashMap<>();
        kmSection.put("all", buildKmSeries(totalUsers, kmAllHist));

        Terms byAuto = aggs.get("km_by_auto_renew");
        for (Terms.Bucket b : byAuto.getBuckets()) {
            String key = b.getKeyAsString();
            if ("1".equals(key)) {
                kmSection.put("auto_renew_on", buildKmSeries(b.getDocCount(), b.getAggregations().get("km_hist")));
            } else if ("0".equals(key)) {
                kmSection.put("auto_renew_off", buildKmSeries(b.getDocCount(), b.getAggregations().get("km_hist")));
            }
        }

        Map<String, Object> planKm = new LinkedHashMap<>();
        Terms byPlan = aggs.get("km_by_plan");
        for (Terms.Bucket b : byPlan.getBuckets()) {
            planKm.put(b.getKeyAsString(), buildKmSeries(b.getDocCount(), b.getAggregations().get("km_hist")));
        }
        kmSection.put("by_plan", planKm);
        result.put("kaplan_meier", kmSection);

        // Build Cancel Attribution
        long retainedActive = ((Filter) aggs.get("retained_active")).getDocCount();
        long voluntaryChurn = ((Filter) aggs.get("voluntary_cancel_churn")).getDocCount();
        long voluntaryPending = ((Filter) aggs.get("voluntary_cancel_pending")).getDocCount();
        long passiveManual = ((Filter) aggs.get("passive_manual_churn")).getDocCount();
        long passiveAuto = ((Filter) aggs.get("passive_auto_churn")).getDocCount();
        long totalChurn = voluntaryChurn + passiveManual + passiveAuto;
        long totalCancelUsers = voluntaryChurn + voluntaryPending;

        Map<String, Object> attr = new LinkedHashMap<>();
        attr.put("retained_active", retainedActive);
        attr.put("total_churn", totalChurn);
        attr.put("total_cancel_users", totalCancelUsers);
        attr.put("voluntary_cancel_churn", voluntaryChurn);
        attr.put("voluntary_cancel_pending", voluntaryPending);
        attr.put("passive_manual_churn", passiveManual);
        attr.put("passive_auto_churn", passiveAuto);
        attr.put("voluntary_share_of_churn", totalChurn > 0 ? round2((voluntaryChurn * 100.0) / totalChurn) : 0.0);
        attr.put("passive_manual_share_of_churn", totalChurn > 0 ? round2((passiveManual * 100.0) / totalChurn) : 0.0);
        attr.put("passive_auto_share_of_churn", totalChurn > 0 ? round2((passiveAuto * 100.0) / totalChurn) : 0.0);
        attr.put("passive_total_share_of_churn", totalChurn > 0 ? round2(((passiveManual + passiveAuto) * 100.0) / totalChurn) : 0.0);
        attr.put("cancel_churn_rate", totalCancelUsers > 0 ? round2((voluntaryChurn * 100.0) / totalCancelUsers) : 0.0);
        result.put("cancel_attribution", attr);

        // Build Win-Back Windows & Repeat Returner Stats
        Filter wbFilter = aggs.get("winback_pool");
        long wbCount = wbFilter.getDocCount();
        Percentiles gapPct = wbFilter.getAggregations().get("gap_pct");
        double medianGap = 0.0;
        if (gapPct != null) {
            for (Percentile p : gapPct) {
                medianGap = p.getValue();
            }
        }
        double avgGap = ((Avg) wbFilter.getAggregations().get("avg_gap")).getValue();
        double avgWbPaid = ((Avg) wbFilter.getAggregations().get("avg_wb_paid")).getValue();
        double avgWbSurv = ((Avg) wbFilter.getAggregations().get("avg_wb_surv")).getValue();

        Range gapWindows = wbFilter.getAggregations().get("gap_windows");
        List<Map<String, Object>> windowList = new ArrayList<>();
        long golden90Count = 0;
        for (Range.Bucket b : gapWindows.getBuckets()) {
            String label = b.getKeyAsString();
            long cnt = b.getDocCount();
            if ("31-45天".equals(label) || "46-60天".equals(label) || "61-90天".equals(label)) {
                golden90Count += cnt;
            }
            Map<String, Object> w = new LinkedHashMap<>();
            w.put("window", label);
            w.put("user_count", cnt);
            w.put("share_pct", wbCount > 0 ? round2((cnt * 100.0) / wbCount) : 0.0);
            w.put("avg_survival_days", round2(((Avg) b.getAggregations().get("avg_surv")).getValue()));
            w.put("avg_actual_paid", round2(((Avg) b.getAggregations().get("avg_paid")).getValue()));
            w.put("auto_renew_rate", round2(((Avg) b.getAggregations().get("ar_ratio")).getValue() * 100.0));
            windowList.add(w);
        }

        Filter repeatFilter = aggs.get("repeat_returners");
        long repeatCount = repeatFilter.getDocCount();
        Terms byPrev = repeatFilter.getAggregations().get("by_prev_churns");
        List<Map<String, Object>> prevDist = new ArrayList<>();
        for (Terms.Bucket b : byPrev.getBuckets()) {
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("prev_churns", b.getKeyAsString());
            item.put("user_count", b.getDocCount());
            prevDist.add(item);
        }
        prevDist.sort((a, b) -> Integer.compare(
                Integer.parseInt(String.valueOf(a.get("prev_churns"))),
                Integer.parseInt(String.valueOf(b.get("prev_churns")))
        ));

        Map<String, Object> winback = new LinkedHashMap<>();
        winback.put("winback_with_gap_users", wbCount);
        winback.put("repeat_returner_users", repeatCount);
        winback.put("repeat_returner_rate", round2((repeatCount * 100.0) / totalUsers));
        winback.put("median_gap_days", Math.round(medianGap));
        winback.put("avg_gap_days", round2(avgGap));
        winback.put("avg_winback_paid", round2(avgWbPaid));
        winback.put("avg_winback_survival", round2(avgWbSurv));
        winback.put("golden_90d_users", golden90Count);
        winback.put("golden_90d_share", wbCount > 0 ? round2((golden90Count * 100.0) / wbCount) : 0.0);
        winback.put("windows", windowList);
        winback.put("repeat_distribution", prevDist);
        result.put("winback", winback);

        return result;
    }

    private Map<String, Object> buildKmSeries(long totalN, Histogram hist) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("total", totalN);
        if (totalN <= 0 || hist == null) {
            out.put("median_days", 0);
            out.put("d30", 0.0);
            out.put("d90", 0.0);
            out.put("d180", 0.0);
            out.put("d365", 0.0);
            out.put("d730", 0.0);
            out.put("curve", Collections.emptyList());
            return out;
        }

        TreeMap<Integer, Double> dailyS = new TreeMap<>();
        dailyS.put(0, 100.0);
        long bucketSum = 0;
        for (Histogram.Bucket b : hist.getBuckets()) {
            bucketSum += b.getDocCount();
        }
        long atRisk = bucketSum > 0 ? bucketSum : totalN;
        out.put("total", atRisk);
        double survival = 1.0;
        Integer medianDay = null;

        for (Histogram.Bucket b : hist.getBuckets()) {
            long m = b.getDocCount();
            if (m <= 0 || atRisk <= 0) continue;
            int day = (int) Math.round(((Number) b.getKey()).doubleValue());
            double d = ((Sum) b.getAggregations().get("events")).getValue();
            survival *= (1.0 - (d / (double) atRisk));
            if (survival < 0.0) survival = 0.0;
            dailyS.put(day, round2(survival * 100.0));
            if (medianDay == null && survival <= 0.5) {
                medianDay = day;
            }
            atRisk -= m;
        }

        List<Double> curve = new ArrayList<>(KM_GRID_DAYS.length);
        for (int g : KM_GRID_DAYS) {
            Map.Entry<Integer, Double> entry = dailyS.floorEntry(g);
            curve.add(entry != null ? entry.getValue() : 100.0);
        }

        out.put("median_days", medianDay != null ? medianDay : (dailyS.lastKey() != null ? dailyS.lastKey() : 0));
        out.put("d30", lookupKm(dailyS, 30));
        out.put("d90", lookupKm(dailyS, 90));
        out.put("d180", lookupKm(dailyS, 180));
        out.put("d365", lookupKm(dailyS, 365));
        out.put("d730", lookupKm(dailyS, 730));
        out.put("curve", curve);
        return out;
    }

    private double lookupKm(TreeMap<Integer, Double> dailyS, int day) {
        Map.Entry<Integer, Double> e = dailyS.floorEntry(day);
        return e != null ? e.getValue() : 100.0;
    }

    /**
     * ES 降级聚合：按注册年份 (signup_date 前缀) 统计各队列人数、付费率、自动续费率、流失率与客单实付均值。
     */
    public List<Map<String, Object>> computeSignupCohortFromEs() {
        List<FiltersAggregator.KeyedFilter> yearFilters = new ArrayList<>();
        for (int yr = 2004; yr <= 2017; yr++) {
            String y = String.valueOf(yr);
            yearFilters.add(new FiltersAggregator.KeyedFilter(y, QueryBuilders.prefixQuery("signup_date", y + "-")));
        }

        NativeSearchQuery query = new NativeSearchQueryBuilder()
                .withMaxResults(0)
                .addAggregation(AggregationBuilders.filters("by_signup_year",
                                yearFilters.toArray(new FiltersAggregator.KeyedFilter[0]))
                        .subAggregation(AggregationBuilders.filter("paid", QueryBuilders.rangeQuery("actual_amount_paid").gt(0)))
                        .subAggregation(AggregationBuilders.avg("ar_avg").field("is_auto_renew"))
                        .subAggregation(AggregationBuilders.avg("churn_avg").field("is_churn"))
                        .subAggregation(AggregationBuilders.avg("paid_avg").field("actual_amount_paid")))
                .build();

        SearchHits<UserDocument> hits = elasticsearchOperations.search(query, UserDocument.class);
        Aggregations aggs = unwrapAggs(hits);
        if (aggs == null) {
            return Collections.emptyList();
        }
        Filters byYear = aggs.get("by_signup_year");
        if (byYear == null) {
            return Collections.emptyList();
        }

        List<Map<String, Object>> rows = new ArrayList<>();
        for (Filters.Bucket b : byYear.getBuckets()) {
            long cnt = b.getDocCount();
            if (cnt <= 0) continue;
            long paidCnt = ((Filter) b.getAggregations().get("paid")).getDocCount();
            double arAvg = ((Avg) b.getAggregations().get("ar_avg")).getValue();
            double churnAvg = ((Avg) b.getAggregations().get("churn_avg")).getValue();
            double paidAvg = ((Avg) b.getAggregations().get("paid_avg")).getValue();

            Map<String, Object> row = new LinkedHashMap<>();
            row.put("signup_year", Integer.parseInt(b.getKeyAsString()));
            row.put("user_count", cnt);
            row.put("paid_rate", round2((paidCnt * 100.0) / cnt));
            row.put("auto_renew_rate", round2(arAvg * 100.0));
            row.put("churn_rate", round2(churnAvg * 100.0));
            row.put("avg_actual_paid", round2(paidAvg));
            rows.add(row);
        }
        rows.sort((a, b) -> Integer.compare(
                ((Number) a.get("signup_year")).intValue(),
                ((Number) b.get("signup_year")).intValue()
        ));
        return rows;
    }

    public int importCsv(MultipartFile file) throws Exception {
        int count = 0;
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(file.getInputStream(), StandardCharsets.UTF_8))) {
            String headerLine = reader.readLine();
            if (headerLine == null) {
                throw new IllegalArgumentException("Empty CSV file");
            }
            if (headerLine.startsWith("\uFEFF")) {
                headerLine = headerLine.substring(1);
            }

            String[] headers = headerLine.split(",");
            List<UserDocument> batch = new ArrayList<>(500);
            String line;

            while ((line = reader.readLine()) != null) {
                if (!StringUtils.hasText(line)) continue;
                String[] values = line.split(",(?=(?:[^\"]*\"[^\"]*\")*[^\"]*$)");
                if (values.length < headers.length) continue;

                UserDocument doc = new UserDocument();
                for (int i = 0; i < Math.min(headers.length, values.length); i++) {
                    String header = headers[i].trim().replaceAll("^\"|\"$", "");
                    String val = values[i].trim().replaceAll("^\"|\"$", "");

                    switch (header) {
                        case "user_id": doc.setUser_id(val); break;
                        case "msno": doc.setMsno(val); break;
                        case "city": doc.setCity(val); break;
                        case "age": doc.setAge(parseIntSafe(val)); break;
                        case "gender": doc.setGender(val); break;
                        case "registered_via": doc.setRegistered_via(val); break;
                        case "signup_date": doc.setSignup_date(val); break;
                        case "tenure_days": doc.setTenure_days(parseIntSafe(val)); break;
                        case "payment_plan_days": doc.setPayment_plan_days(parseIntSafe(val)); break;
                        case "subscription_type": doc.setSubscription_type(val); break;
                        case "plan_list_price": doc.setPlan_list_price(parseIntSafe(val)); break;
                        case "actual_amount_paid": doc.setActual_amount_paid(parseIntSafe(val)); break;
                        case "discount_amount": doc.setDiscount_amount(parseIntSafe(val)); break;
                        case "is_auto_renew": doc.setIs_auto_renew(parseIntSafe(val)); break;
                        case "is_cancel": doc.setIs_cancel(parseIntSafe(val)); break;
                        case "n_prev_churns": doc.setN_prev_churns(parseIntSafe(val)); break;
                        case "days_between_subs": doc.setDays_between_subs(parseIntSafe(val)); break;
                        case "survival_days": doc.setSurvival_days(parseIntSafe(val)); break;
                        case "is_churn": doc.setIs_churn(parseIntSafe(val)); break;
                        case "subscription_status": doc.setSubscription_status(val); break;
                        default: break;
                    }
                }

                batch.add(doc);
                if (batch.size() >= 500) {
                    esUserRepository.saveAll(batch);
                    count += batch.size();
                    batch.clear();
                }
            }
            if (!batch.isEmpty()) {
                esUserRepository.saveAll(batch);
                count += batch.size();
            }
        }
        evictMetricsCache();
        return count;
    }

    private Aggregations unwrapAggs(SearchHits<UserDocument> searchHits) {
        AggregationsContainer<?> container = searchHits.getAggregations();
        if (container != null && container.aggregations() instanceof Aggregations) {
            return (Aggregations) container.aggregations();
        }
        return null;
    }

    private double round2(double v) {
        if (Double.isNaN(v) || Double.isInfinite(v)) return 0.0;
        return Math.round(v * 100.0) / 100.0;
    }

    private Integer parseIntSafe(String val) {
        try {
            return StringUtils.hasText(val) ? Integer.parseInt(val) : null;
        } catch (Exception e) {
            return null;
        }
    }
}
