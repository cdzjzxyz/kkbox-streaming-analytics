package com.kkbox.service;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.web.client.RestTemplateBuilder;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.Duration;
import java.util.Collections;
import java.util.Map;

@Service
public class MlPredictionService {

    private static final Logger log = LoggerFactory.getLogger(MlPredictionService.class);

    private final RestTemplate restTemplate;
    private final ObjectMapper objectMapper = new ObjectMapper();

    @Value("${ml-service.url:http://localhost:5000}")
    private String mlServiceUrl;

    public MlPredictionService(
            RestTemplateBuilder restTemplateBuilder,
            @Value("${ml-service.connect-timeout-ms:5000}") long connectTimeoutMs,
            @Value("${ml-service.read-timeout-ms:15000}") long readTimeoutMs) {
        this.restTemplate = restTemplateBuilder
                .setConnectTimeout(Duration.ofMillis(connectTimeoutMs))
                .setReadTimeout(Duration.ofMillis(readTimeoutMs))
                .build();
    }

    public Map<String, Object> predictChurn(Map<String, Object> requestParams) {
        return postRequest(mlServiceUrl + "/predict_churn", requestParams);
    }

    public Map<String, Object> predictConversion(Map<String, Object> requestParams) {
        return postRequest(mlServiceUrl + "/predict_conversion", requestParams);
    }

    public Map<String, Object> predictSegment(Map<String, Object> requestParams) {
        return postRequest(mlServiceUrl + "/predict_segment", requestParams);
    }

    public Map<String, Object> aiAgentChat(Map<String, Object> requestParams) {
        return postRequest(mlServiceUrl + "/ai/chat", requestParams);
    }

    @SuppressWarnings("unchecked")
    public Map<String, Object> getModelMetrics() {
        try {
            Map<String, Object> res = restTemplate.getForObject(mlServiceUrl + "/model_metrics", Map.class);
            if (res != null && !res.isEmpty()) {
                return res;
            }
        } catch (Exception e) {
            log.warn("ML service /model_metrics unreachable ({}), falling back to local spark/model_metrics.json", e.getMessage());
        }
        return loadLocalModelMetricsFallback();
    }

    @SuppressWarnings("unchecked")
    public Map<String, Object> getDwGovernance() {
        try {
            Map<String, Object> res = restTemplate.getForObject(mlServiceUrl + "/dw/governance", Map.class);
            if (res != null && !res.isEmpty()) {
                return res;
            }
        } catch (Exception e) {
            log.warn("ML service /dw/governance unreachable ({}), falling back to local JSON reports", e.getMessage());
        }
        return loadLocalGovernanceFallback();
    }

    private Map<String, Object> loadLocalGovernanceFallback() {
        Path[] candidates = new Path[]{
                Paths.get("../spark"),
                Paths.get("spark")
        };
        for (Path dir : candidates) {
            Path dqFile = dir.resolve("dw_dq_report.json");
            Path anaFile = dir.resolve("dw_advanced_analytics.json");
            if (Files.exists(dqFile) && Files.exists(anaFile)) {
                try {
                    Map<String, Object> dq = objectMapper.readValue(
                            Files.readAllBytes(dqFile), new TypeReference<Map<String, Object>>() {});
                    Map<String, Object> ana = objectMapper.readValue(
                            Files.readAllBytes(anaFile), new TypeReference<Map<String, Object>>() {});
                    Map<String, Object> out = new java.util.LinkedHashMap<>();
                    out.put("dq_report", dq);
                    out.put("analytics", ana);
                    return out;
                } catch (Exception ex) {
                    log.error("Failed reading local governance JSON reports: {}", ex.getMessage());
                }
            }
        }
        return Collections.emptyMap();
    }

    private Map<String, Object> loadLocalModelMetricsFallback() {
        Path[] candidates = new Path[]{
                Paths.get("../spark/model_metrics.json"),
                Paths.get("spark/model_metrics.json")
        };
        for (Path p : candidates) {
            if (Files.exists(p)) {
                try {
                    Map<String, Object> metrics = objectMapper.readValue(
                            Files.readAllBytes(p),
                            new TypeReference<Map<String, Object>>() {}
                    );
                    Path sparkBench = p.resolveSibling("spark_mllib_metrics.json");
                    if (Files.exists(sparkBench)) {
                        Map<String, Object> sparkMetrics = objectMapper.readValue(
                                Files.readAllBytes(sparkBench),
                                new TypeReference<Map<String, Object>>() {}
                        );
                        metrics.put("spark_mllib_benchmark", sparkMetrics);
                    }
                    return metrics;
                } catch (Exception ex) {
                    log.error("Failed reading local model_metrics.json: {}", ex.getMessage());
                }
            }
        }
        return Collections.emptyMap();
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> postRequest(String url, Map<String, Object> requestParams) {
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);

        HttpEntity<Map<String, Object>> entity = new HttpEntity<>(requestParams, headers);
        try {
            return restTemplate.postForObject(url, entity, Map.class);
        } catch (Exception e) {
            throw new IllegalStateException("机器学习推理微服务不可用 (" + url + "): " + e.getMessage(), e);
        }
    }
}
