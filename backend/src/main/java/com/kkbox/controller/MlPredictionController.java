package com.kkbox.controller;

import com.kkbox.service.MlPredictionService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api/predict")
public class MlPredictionController {

    @Autowired
    private MlPredictionService mlPredictionService;

    @PostMapping("/churn")
    public ResponseEntity<Map<String, Object>> predictChurn(@RequestBody Map<String, Object> requestParams) {
        return ResponseEntity.ok(mlPredictionService.predictChurn(requestParams));
    }

    @PostMapping("/conversion")
    public ResponseEntity<Map<String, Object>> predictConversion(@RequestBody Map<String, Object> requestParams) {
        return ResponseEntity.ok(mlPredictionService.predictConversion(requestParams));
    }

    @PostMapping("/segment")
    public ResponseEntity<Map<String, Object>> predictSegment(@RequestBody Map<String, Object> requestParams) {
        return ResponseEntity.ok(mlPredictionService.predictSegment(requestParams));
    }

    @GetMapping("/model-metrics")
    public ResponseEntity<Map<String, Object>> getModelMetrics() {
        return ResponseEntity.ok(mlPredictionService.getModelMetrics());
    }

    @GetMapping("/dw-governance")
    public ResponseEntity<Map<String, Object>> getDwGovernance() {
        return ResponseEntity.ok(mlPredictionService.getDwGovernance());
    }
}
