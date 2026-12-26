package com.spotify.controller;

import com.spotify.service.HiveMetricsService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/metrics")
public class HiveMetricsController {

    @Autowired
    private HiveMetricsService hiveMetricsService;

    @GetMapping("/overview-kpi")
    public ResponseEntity<Map<String, Object>> getOverviewKpi() {
        return ResponseEntity.ok(hiveMetricsService.getOverviewKpi());
    }

    @GetMapping("/demographics")
    public ResponseEntity<List<Map<String, Object>>> getDemographics() {
        return ResponseEntity.ok(hiveMetricsService.getDemographics());
    }

    @GetMapping("/subscription-trends")
    public ResponseEntity<List<Map<String, Object>>> getSubscriptionTrends() {
        return ResponseEntity.ok(hiveMetricsService.getSubscriptionTrends());
    }

    @GetMapping({"/channel-behavior", "/device-behavior"})
    public ResponseEntity<List<Map<String, Object>>> getChannelBehavior() {
        return ResponseEntity.ok(hiveMetricsService.getChannelBehavior());
    }

    @GetMapping({"/city-distribution", "/genre-popularity"})
    public ResponseEntity<List<Map<String, Object>>> getCityDistribution() {
        return ResponseEntity.ok(hiveMetricsService.getCityDistribution());
    }

    @GetMapping({"/payment-pricing", "/feature-preferences"})
    public ResponseEntity<List<Map<String, Object>>> getPaymentPricing() {
        return ResponseEntity.ok(hiveMetricsService.getPaymentPricing());
    }

    @GetMapping({"/renewal-churn", "/ad-conversion-churn"})
    public ResponseEntity<List<Map<String, Object>>> getRenewalChurn() {
        return ResponseEntity.ok(hiveMetricsService.getRenewalChurn());
    }

    @GetMapping("/signup-cohort")
    public ResponseEntity<List<Map<String, Object>>> getSignupCohort() {
        return ResponseEntity.ok(hiveMetricsService.getSignupCohort());
    }

    @GetMapping("/survival-winback")
    public ResponseEntity<Map<String, Object>> getSurvivalAndWinback() {
        return ResponseEntity.ok(hiveMetricsService.getSurvivalAndWinback());
    }
}
