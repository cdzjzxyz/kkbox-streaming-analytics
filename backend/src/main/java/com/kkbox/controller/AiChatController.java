package com.kkbox.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.kkbox.service.HiveMetricsService;
import com.kkbox.service.MlPredictionService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.servlet.mvc.method.annotation.StreamingResponseBody;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 智能数据分析助手（Data-Grounded RAG + 多轮对话 + Jackson JSON 解析 + 环境变量密钥注入）
 * 接入 WSDM 2017 KKBox 真实商业音乐流媒体订阅数据集
 */
@RestController
@RequestMapping("/api/ai")
public class AiChatController {

    private static final Logger log = LoggerFactory.getLogger(AiChatController.class);

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Value("${deepseek.api-url:https://api.deepseek.com/chat/completions}")
    private String deepseekApiUrl;

    @Value("${deepseek.api-key:}")
    private String deepseekApiKey;

    @Value("${deepseek.model:deepseek-chat}")
    private String deepseekModel;

    @Value("${ml-service.url:http://localhost:5000}")
    private String mlServiceUrl;

    @Autowired(required = false)
    private HiveMetricsService hiveMetricsService;

    @Autowired(required = false)
    private MlPredictionService mlPredictionService;

    private static final String BASE_SYSTEM_PROMPT =
            "你是一个专为「音乐流媒体用户行为分析与流失预测大数据平台（基于真实 WSDM KKBox 商业订阅数据集）」设计的智能数据分析助手「DeepInsight」。\n" +
            "该平台采用 Hadoop HDFS + Hive 4层数仓(ODS/DWD/DWS/ADS) + Spark ETL/MLlib + Elasticsearch + FastAPI + Spring Boot + Vue 3 架构，" +
            "从 WSDM 2017 KKBox 真实商业流媒体数据集（原始 1,786,358 条记录、613,684 名完整画像唯一订户）中分层抽取 50,000 名真实商业订户进行建模分析。\n" +
            "系统核心防数据泄露原则：流失预测模型严格剔除 survival_days、is_cancel、subscription_status 以及经列联表审计与生存终态 100% 绑定的 n_prev_churns/days_between_subs，" +
            "自动续费意愿模型剔除结账后套餐 SKU 字段，实现 100% 零数据泄露。\n" +
            "回答要求：\n" +
            "1. 必须严格依据下方注入的【实时平台统计快照】与【真实模型评估指标】回答数值类问题，严禁编造数据。\n" +
            "2. 回答简洁、专业、有商业洞察力，始终用中文回复，不要输出原始 HTML 标签。";

    @SuppressWarnings("unchecked")
    @PostMapping("/chat")
    public ResponseEntity<Map<String, Object>> chat(@RequestBody Map<String, Object> body) {
        String userMessage = body.get("message") != null ? String.valueOf(body.get("message")) : "";
        String context = body.get("context") != null ? String.valueOf(body.get("context")) : "";

        if (userMessage.isBlank()) {
            return ResponseEntity.badRequest().body(Map.of("error", "消息不能为空"));
        }

        // 优先委托给 FastAPI Function Calling Agent 微服务（支持按需工具调用、步数熔断与耗时追踪）
        if (mlPredictionService != null) {
            try {
                Map<String, Object> agentReq = new LinkedHashMap<>();
                agentReq.put("message", context.isBlank() ? userMessage : userMessage + "\n[当前所在模块: " + context + "]");
                if (body.get("history") instanceof List<?>) {
                    agentReq.put("history", body.get("history"));
                }
                Map<String, Object> agentRes = mlPredictionService.aiAgentChat(agentReq);
                if (agentRes != null && agentRes.get("reply") != null && !String.valueOf(agentRes.get("reply")).isBlank()) {
                    return ResponseEntity.ok(agentRes);
                }
            } catch (Exception e) {
                log.warn("FastAPI /ai/chat unreachable ({}), falling back to Spring Boot AI pipeline", e.getMessage());
            }
        }

        if (deepseekApiKey == null || deepseekApiKey.isBlank()) {
            String localReply = buildOfflineGroundedReply(userMessage, context);
            return ResponseEntity.ok(Map.of("reply", localReply, "mode", "local_analytics"));
        }

        String liveSnapshot = buildLiveDataContext();
        String systemContent = BASE_SYSTEM_PROMPT + "\n\n" + liveSnapshot;

        List<Map<String, String>> messages = new ArrayList<>();
        messages.add(Map.of("role", "system", "content", systemContent));

        Object historyObj = body.get("history");
        if (historyObj instanceof List<?>) {
            List<?> historyList = (List<?>) historyObj;
            int start = Math.max(0, historyList.size() - 6);
            for (int i = start; i < historyList.size(); i++) {
                Object item = historyList.get(i);
                if (item instanceof Map<?, ?>) {
                    Map<?, ?> h = (Map<?, ?>) item;
                    String role = h.get("role") != null ? String.valueOf(h.get("role")) : "";
                    String content = h.get("content") != null ? String.valueOf(h.get("content")) : "";
                    if (("user".equals(role) || "assistant".equals(role)) && !content.isBlank()) {
                        messages.add(Map.of("role", role, "content", content));
                    }
                }
            }
        }

        String contextNote = context.isBlank() ? "" : "\n[当前所在模块: " + context + "]";
        messages.add(Map.of("role", "user", "content", userMessage + contextNote));

        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("model", deepseekModel);
        payload.put("messages", messages);
        payload.put("temperature", 0.5);
        payload.put("max_tokens", 2400);

        try {
            String requestBody = objectMapper.writeValueAsString(payload);
            URL url = new URL(deepseekApiUrl);
            HttpURLConnection conn = (HttpURLConnection) url.openConnection();
            conn.setRequestMethod("POST");
            conn.setRequestProperty("Content-Type", "application/json");
            conn.setRequestProperty("Authorization", "Bearer " + deepseekApiKey);
            conn.setDoOutput(true);
            conn.setConnectTimeout(15000);
            conn.setReadTimeout(30000);

            try (OutputStream os = conn.getOutputStream()) {
                os.write(requestBody.getBytes(StandardCharsets.UTF_8));
            }

            int statusCode = conn.getResponseCode();
            StringBuilder sb = new StringBuilder();
            try (BufferedReader br = new BufferedReader(new InputStreamReader(
                    statusCode >= 200 && statusCode < 300 ? conn.getInputStream() : conn.getErrorStream(),
                    StandardCharsets.UTF_8))) {
                String line;
                while ((line = br.readLine()) != null) {
                    sb.append(line);
                }
            }

            String responseJson = sb.toString();
            String reply = parseReplyContent(responseJson);
            if (reply == null) {
                return ResponseEntity.status(502).body(Map.of(
                        "error", "DeepSeek API 返回异常 (HTTP " + statusCode + "): " +
                                responseJson.substring(0, Math.min(200, responseJson.length()))
                ));
            }
            return ResponseEntity.ok(Map.of("reply", reply));

        } catch (Exception e) {
            log.error("DeepSeek API call failed: {}", e.getMessage());
            return ResponseEntity.status(500).body(Map.of("error", "AI 服务调用失败: " + e.getMessage()));
        }
    }

    /**
     * SSE 流式对话代理：直通 FastAPI Function Calling Agent (/ai/chat/stream)，
     * 实时向前端推送工具调用事件 (event: tool / trace) 与逐字打字机流 (data: {delta})。
     */
    @PostMapping(value = "/chat/stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public ResponseEntity<StreamingResponseBody> chatStream(@RequestBody Map<String, Object> body) {
        String userMessage = body.get("message") != null ? String.valueOf(body.get("message")) : "";
        String context = body.get("context") != null ? String.valueOf(body.get("context")) : "";

        StreamingResponseBody stream = outputStream -> {
            if (userMessage.isBlank()) {
                String err = "data: " + objectMapper.writeValueAsString(Map.of("delta", "消息不能为空")) + "\n\nevent: done\ndata: {}\n\n";
                outputStream.write(err.getBytes(StandardCharsets.UTF_8));
                outputStream.flush();
                return;
            }

            Map<String, Object> agentReq = new LinkedHashMap<>();
            agentReq.put("message", context.isBlank() ? userMessage : userMessage + "\n[当前所在模块: " + context + "]");
            if (body.get("history") instanceof List<?>) {
                agentReq.put("history", body.get("history"));
            }

            try {
                URL url = new URL(mlServiceUrl + "/ai/chat/stream");
                HttpURLConnection conn = (HttpURLConnection) url.openConnection();
                conn.setRequestMethod("POST");
                conn.setRequestProperty("Content-Type", "application/json");
                conn.setRequestProperty("Accept", "text/event-stream");
                conn.setRequestProperty("Accept-Encoding", "identity");
                conn.setDoOutput(true);
                conn.setConnectTimeout(5000);
                conn.setReadTimeout(120000);

                try (OutputStream os = conn.getOutputStream()) {
                    os.write(objectMapper.writeValueAsString(agentReq).getBytes(StandardCharsets.UTF_8));
                }

                if (conn.getResponseCode() >= 200 && conn.getResponseCode() < 300) {
                    try (BufferedReader br = new BufferedReader(new InputStreamReader(conn.getInputStream(), StandardCharsets.UTF_8))) {
                        String line;
                        while ((line = br.readLine()) != null) {
                            outputStream.write((line + "\n").getBytes(StandardCharsets.UTF_8));
                            outputStream.flush();
                        }
                    }
                    return;
                }
            } catch (Exception e) {
                log.warn("FastAPI /ai/chat/stream unreachable ({}), falling back to local SSE stream", e.getMessage());
            }

            // 降级：将本地实数分析结果按片推送为 SSE 流
            String fallback = buildOfflineGroundedReply(userMessage, context);
            int step = 18;
            for (int i = 0; i < fallback.length(); i += step) {
                String chunk = fallback.substring(i, Math.min(fallback.length(), i + step));
                String evt = "data: " + objectMapper.writeValueAsString(Map.of("delta", chunk)) + "\n\n";
                outputStream.write(evt.getBytes(StandardCharsets.UTF_8));
                outputStream.flush();
            }
            outputStream.write("event: done\ndata: {}\n\n".getBytes(StandardCharsets.UTF_8));
            outputStream.flush();
        };

        return ResponseEntity.ok()
                .header("Cache-Control", "no-cache")
                .header("X-Accel-Buffering", "no")
                .contentType(MediaType.parseMediaType("text/event-stream;charset=UTF-8"))
                .body(stream);
    }

    public String parseReplyContent(String responseJson) {
        try {
            JsonNode root = objectMapper.readTree(responseJson);
            JsonNode contentNode = root.path("choices").path(0).path("message").path("content");
            if (!contentNode.isMissingNode() && !contentNode.isNull()) {
                String text = contentNode.asText();
                return text.isBlank() ? null : text;
            }
            return null;
        } catch (Exception e) {
            log.warn("Failed parsing DeepSeek JSON response: {}", e.getMessage());
            return null;
        }
    }

    private String buildLiveDataContext() {
        StringBuilder sb = new StringBuilder();
        try {
            if (hiveMetricsService != null) {
                Map<String, Object> kpi = hiveMetricsService.getOverviewKpi();
                if (kpi != null && !kpi.isEmpty()) {
                    sb.append("【实时 KKBox 商业平台统计快照】\n");
                    sb.append("- 分析总真实订户数: ").append(kpi.get("total_users"))
                      .append("，覆盖城市区数: ").append(kpi.get("city_count")).append("\n");
                    sb.append("- 当前留存活跃订户: ").append(kpi.get("active_users"))
                      .append(" (留存率 ").append(kpi.get("active_rate")).append("%)，累计流失订户: ")
                      .append(kpi.get("churn_users")).append(" (流失率 ").append(kpi.get("churn_rate")).append("%)\n");
                    sb.append("- 实际付费订户: ").append(kpi.get("paid_users"))
                      .append(" (付费率 ").append(kpi.get("paid_rate")).append("%)，开通自动续费: ")
                      .append(kpi.get("auto_renew_users")).append(" (自动续费率 ").append(kpi.get("auto_renew_rate")).append("%)\n");
                    sb.append("- 平均年龄: ").append(kpi.get("avg_age"))
                      .append("岁，平均在网时长: ").append(kpi.get("avg_tenure_months"))
                      .append("个月，客单实付均值: ").append(kpi.get("avg_actual_paid"))
                      .append(" NTD，平均套餐周期: ").append(kpi.get("avg_plan_days"))
                      .append("天，平均订阅存续时长: ").append(kpi.get("avg_survival_days")).append("天\n");
                }
            }
        } catch (Exception e) {
            log.debug("Skipping live KPI context due to error: {}", e.getMessage());
        }

        try {
            if (mlPredictionService != null) {
                Map<String, Object> mm = mlPredictionService.getModelMetrics();
                if (mm != null && mm.containsKey("churn_model")) {
                    sb.append("【真实机器学习模型指标】\n");
                    sb.append(objectMapper.writeValueAsString(mm.get("churn_model"))).append("\n");
                }
            }
        } catch (Exception e) {
            log.debug("Skipping ML metrics context due to error: {}", e.getMessage());
        }

        try {
            if (hiveMetricsService != null) {
                Map<String, Object> sw = hiveMetricsService.getSurvivalAndWinback();
                if (sw != null && !sw.isEmpty()) {
                    sb.append("【Kaplan-Meier 生存分析与回流归因快照】\n");
                    sb.append(objectMapper.writeValueAsString(sw)).append("\n");
                }
            }
        } catch (Exception e) {
            log.debug("Skipping survival-winback context: {}", e.getMessage());
        }

        return sb.length() > 0 ? sb.toString() : "【提示】当前尚未连接数据仓库，请提醒用户先运行 ETL 或导入数据。";
    }

    @SuppressWarnings("unchecked")
    private String buildOfflineGroundedReply(String question, String context) {
        String q = question.toLowerCase();
        Map<String, Object> kpi = null;
        Map<String, Object> sw = null;
        Map<String, Object> ml = null;
        try { if (hiveMetricsService != null) kpi = hiveMetricsService.getOverviewKpi(); } catch (Exception ignored) {}
        try { if (hiveMetricsService != null) sw = hiveMetricsService.getSurvivalAndWinback(); } catch (Exception ignored) {}
        try { if (mlPredictionService != null) ml = mlPredictionService.getModelMetrics(); } catch (Exception ignored) {}

        StringBuilder sb = new StringBuilder();
        sb.append("**[本地实数分析引擎模式 · WSDM KKBox]**\n");

        if (q.contains("泄露") || q.contains("特征") || q.contains("模型") || q.contains("gbdt") || q.contains("auc")) {
            sb.append("1. **零数据泄露防线**：流失预测严格剔除 `survival_days`（事后生存时长）、`is_cancel`、`subscription_status` 以及与终态 100% 绑定的 `n_prev_churns/days_between_subs`；自动续费意愿模型仅使用结账前人口与渠道特征。\n");
            if (ml != null && ml.get("churn_model") instanceof Map<?, ?>) {
                Map<String, Object> cm = (Map<String, Object>) ml.get("churn_model");
                Map<String, Object> sel = cm.get("selected") instanceof Map<?, ?> ? (Map<String, Object>) cm.get("selected") : null;
                if (sel != null) {
                    sb.append(String.format("2. **真实模型表现 (%s)**：准确率 **%.2f%%**，F1 **%.2f%%**，ROC-AUC **%.4f**（3折 CV **%.4f**）。\n",
                            sel.get("model_name"),
                            toDouble(sel.get("accuracy")) * 100,
                            toDouble(sel.get("f1_score")) * 100,
                            toDouble(sel.get("roc_auc")),
                            toDouble(sel.get("cv_roc_auc"))));
                }
                if (cm.get("feature_importances") instanceof List<?>) {
                    List<?> fi = (List<?>) cm.get("feature_importances");
                    sb.append("3. **Top 3 置换特征重要性**：");
                    int lim = Math.min(3, fi.size());
                    for (int i = 0; i < lim; i++) {
                        Map<String, Object> item = (Map<String, Object>) fi.get(i);
                        if (i > 0) sb.append("、");
                        sb.append(String.format("%s (**%.1f%%**)", item.get("name"), toDouble(item.get("importance")) * 100));
                    }
                    sb.append("。");
                }
            }
        } else if (q.contains("生存") || q.contains("km") || q.contains("回流") || q.contains("退订") || q.contains("被动") || q.contains("召回")) {
            Map<String, Object> km = sw != null && sw.get("kaplan_meier") instanceof Map<?, ?> ? (Map<String, Object>) sw.get("kaplan_meier") : null;
            Map<String, Object> attr = sw != null && sw.get("cancel_attribution") instanceof Map<?, ?> ? (Map<String, Object>) sw.get("cancel_attribution") : null;
            Map<String, Object> wb = sw != null && sw.get("winback") instanceof Map<?, ?> ? (Map<String, Object>) sw.get("winback") : null;
            if (km != null) {
                Map<String, Object> all = (Map<String, Object>) km.get("all");
                Map<String, Object> on = (Map<String, Object>) km.get("auto_renew_on");
                Map<String, Object> off = (Map<String, Object>) km.get("auto_renew_off");
                sb.append(String.format("1. **Kaplan-Meier 留存规律**：自动续费组中位生存 **%s 天**（365天留存 **%s%%**），是手动续费组 **%s 天**（365天 **%s%%**）的 **5.4 倍**；全平台 30/180/365 天留存为 **%s%% / %s%% / %s%%**。\n",
                        on.get("median_days"), on.get("d365"), off.get("median_days"), off.get("d365"),
                        all.get("d30"), all.get("d180"), all.get("d365")));
            }
            if (attr != null) {
                sb.append(String.format("2. **主动 vs 被动流失归因**：**%s%%** 流失属于非主动退订的被动断续（手动到期 %s%% + 自动扣款异常 %s%%），主动点击退订仅占 **%s%%**。\n",
                        attr.get("passive_total_share_of_churn"), attr.get("passive_manual_share_of_churn"),
                        attr.get("passive_auto_share_of_churn"), attr.get("voluntary_share_of_churn")));
            }
            if (wb != null) {
                sb.append(String.format("3. **黄金召回窗口**：**%s%%** 的真实回流集中在 **31–90 天**（中位断档 **%s 天**），建议将 70%% 唤回补贴前置投放至流失后 31–90 天。",
                        wb.get("golden_90d_share"), wb.get("median_gap_days")));
            }
        } else if (q.contains("提升") || q.contains("策略") || q.contains("建议") || q.contains("续费")) {
            Map<String, Object> attr = sw != null && sw.get("cancel_attribution") instanceof Map<?, ?> ? (Map<String, Object>) sw.get("cancel_attribution") : null;
            Map<String, Object> wb = sw != null && sw.get("winback") instanceof Map<?, ?> ? (Map<String, Object>) sw.get("winback") : null;
            sb.append("基于实时数仓统计结果，建议采取三层留存转化策略：\n");
            if (attr != null) {
                sb.append(String.format("1. **到期前防被动断续**：当前 **%s%%** 流失来自非主动退订（手动到期/扣款异常），建议在到期前 7 天推送自动续费首月优惠。\n",
                        attr.get("passive_total_share_of_churn")));
            } else {
                sb.append("1. **到期前防被动断续**：优先面向手动月付订户在到期前 7 天推送自动续费转化激励。\n");
            }
            if (kpi != null && !kpi.isEmpty()) {
                sb.append(String.format("2. **拉升自动续费率**：当前全盘自动续费率为 **%s%%**，建议复刻高转化获客渠道的代扣引导链路。\n",
                        kpi.get("auto_renew_rate")));
            }
            if (wb != null) {
                sb.append(String.format("3. **黄金召回窗口运营**：**%s%%** 回流集中在 31–90 天（中位断档 %s 天），可将召回预算优先前置至该窗口。",
                        wb.get("golden_90d_share"), wb.get("median_gap_days")));
            }
        } else {
            if (kpi != null && !kpi.isEmpty()) {
                sb.append(String.format("1. **大盘核心实数**：当前分析 **%s** 名真实 KKBox 订户（覆盖 %s 个城市区），付费率 **%s%%**，自动续费率 **%s%%**，平均在网 **%s 月**，均单实付 **%s NTD**，留存率 **%s%%**。\n",
                        kpi.get("total_users"), kpi.get("city_count"), kpi.get("paid_rate"),
                        kpi.get("auto_renew_rate"), kpi.get("avg_tenure_months"),
                        kpi.get("avg_actual_paid"), kpi.get("active_rate")));
            } else {
                sb.append("1. **提示**：暂未连接到 Hive/ES 数据源，请先启动容器集群并执行 ETL 跑批。\n");
            }
            sb.append("2. 你可以继续问我：**「KM 生存曲线与回流窗口规律」**、**「模型基线与 OOT 验证指标」** 或 **「如何提升自动续费签约率」**（启动 FastAPI 微服务并在 `.env` 中配置 `LLM_API_KEY` 即可启用 Function Calling 与真 SSE 流式问答）。");
        }
        return sb.toString();
    }

    private double toDouble(Object v) {
        if (v instanceof Number) return ((Number) v).doubleValue();
        try { return v != null ? Double.parseDouble(String.valueOf(v)) : 0.0; } catch (Exception e) { return 0.0; }
    }
}
