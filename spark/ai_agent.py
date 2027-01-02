"""
KKBox AI Analytics Agent Module (Function Calling + SSE Streaming + Circuit Breaker)
====================================================================================
将原本静态拼接全盘 KPI 的单次 Prompt，升级为基于 OpenAI/DeepSeek Function Calling 的按需工具调用引擎：
1. 注册 3 个真实业务工具：大盘/分渠道 KPI 查询、实时 GBDT 流失风险预测、模型基线与 OOT 评估报告查询。
2. 支持最大步数熔断 (MAX_TOOL_ROUNDS=3)、单步耗时追踪 (trace) 与 SSE 流式响应。
3. 未配置 DEEPSEEK_API_KEY 时自动降级至本地工具路由引擎，便于本地离线调试与复现。
"""

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, Generator, List, Optional, Tuple

import pandas as pd


def _load_dotenv_file() -> None:
    """Load root .env into os.environ (without overwriting existing vars) so KKBox shares FinSight-Agent .env format."""
    candidates = [
        Path(__file__).resolve().parent.parent / ".env",
        Path(__file__).resolve().parent / ".env",
    ]
    for env_path in candidates:
        if not env_path.is_file():
            continue
        try:
            for raw_line in env_path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = val
        except OSError:
            pass
        break


def normalize_chat_completions_url(raw_url: str) -> str:
    """Normalize OpenAI-compatible base URLs (e.g. FinSight-Agent LLM_BASE_URL) to /chat/completions."""
    url = (raw_url or "").strip().rstrip("/")
    if not url:
        return "https://api.deepseek.com/chat/completions"
    if url.endswith("/chat/completions"):
        return url
    return f"{url}/chat/completions"


def resolve_llm_config() -> Tuple[str, str, str]:
    """Resolve (api_key, chat_completions_url, model) compatible with both FinSight-Agent LLM_* and DEEPSEEK_*."""
    _load_dotenv_file()
    api_key = (os.environ.get("LLM_API_KEY") or os.environ.get("DEEPSEEK_API_KEY") or "").strip()
    if api_key.startswith("sk-your"):
        api_key = ""
    raw_url = (
        os.environ.get("LLM_BASE_URL")
        or os.environ.get("DEEPSEEK_API_URL")
        or "https://api.deepseek.com"
    )
    model = (
        os.environ.get("LLM_MODEL")
        or os.environ.get("DEEPSEEK_MODEL")
        or "deepseek-chat"
    ).strip()
    return api_key, normalize_chat_completions_url(raw_url), model


ES_URL = os.environ.get("ES_URL", os.environ.get("ES_HOST", "http://127.0.0.1:9200")).rstrip("/")
ES_INDEX = os.environ.get("ES_INDEX", "kkbox_users")
MAX_TOOL_ROUNDS = 3
API_TIMEOUT_SEC = 30
ES_TIMEOUT_SEC = 3

SYSTEM_PROMPT = (
    "你是音乐流媒体商业订阅分析平台的 AI 智能助手「DeepInsight」。\n"
    "你可以按需调用工具获取真实的 KKBox 业务统计指标、实时 Random Forest 流失预测结果以及模型 OOT 评估报告。\n"
    "规则：\n"
    "1. 回答任何数值、渠道对比、单用户风险预测或模型评估问题前，必须先调用对应工具获取真实数据，严禁编造数字。\n"
    "2. 回答简洁、结构化、具备业务洞察，使用中文 Markdown 输出。"
)

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "get_platform_kpi_summary",
            "description": "查询 KKBox 50,000 名真实商业订户的大盘统计指标，支持按获客渠道 (registered_via) 或套餐类型 (subscription_type) 筛选。",
            "parameters": {
                "type": "object",
                "properties": {
                    "registered_via": {
                        "type": "string",
                        "description": "可选，获客渠道过滤，例如 Channel_7、Channel_9、Channel_3。",
                    },
                    "subscription_type": {
                        "type": "string",
                        "description": "可选，套餐类型过滤，例如 Monthly Standard、Annual VIP、Free/Trial。",
                    },
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "predict_subscriber_churn",
            "description": "调用已加载的优选生产模型实时预测单个订户的流失概率与风险等级。",
            "parameters": {
                "type": "object",
                "properties": {
                    "age": {"type": "integer", "description": "用户年龄 (16-65)"},
                    "tenure_months": {"type": "number", "description": "账号在网时长（月）"},
                    "payment_plan_days": {"type": "integer", "description": "套餐周期（天），如 30、180、365"},
                    "plan_list_price": {"type": "integer", "description": "套餐标价 (NTD)"},
                    "actual_amount_paid": {"type": "integer", "description": "实付金额 (NTD)"},
                    "is_auto_renew": {"type": "integer", "description": "是否开启自动续费 (1=开启, 0=关闭)"},
                    "registered_via": {"type": "string", "description": "获客渠道，默认 Channel_9"},
                },
                "required": ["age", "tenure_months", "is_auto_renew"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_model_evaluation_report",
            "description": "获取流失预警模型的真实评估报告，包含 LR 基线 vs RF vs GBDT 对比指标、OOT 时间切分泛化 AUC 以及 Top 置换特征重要性。",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
]


class KKBoxAnalyticsAgent:
    def __init__(
        self,
        csv_path: str,
        metrics_getter: Callable[[], Dict[str, Any]],
        churn_predictor: Callable[[Dict[str, Any]], Dict[str, Any]],
    ):
        self.csv_path = csv_path
        self.metrics_getter = metrics_getter
        self.churn_predictor = churn_predictor
        self._df_cache: Optional[pd.DataFrame] = None

    def _load_df(self) -> Optional[pd.DataFrame]:
        if self._df_cache is None and os.path.exists(self.csv_path):
            self._df_cache = pd.read_csv(self.csv_path)
        return self._df_cache

    def _query_es_platform_kpi(
        self, channel: Optional[str], sub_type: Optional[str]
    ) -> Optional[Dict[str, Any]]:
        """优先通过 Elasticsearch 分布式聚合接口查询大盘/分渠道 KPI，避免单机全表加载 CSV 内存瓶颈。"""
        must_filters: List[Dict[str, Any]] = []
        if channel:
            must_filters.append({"term": {"registered_via.keyword": str(channel)}})
        if sub_type:
            must_filters.append({"term": {"subscription_type.keyword": str(sub_type)}})

        aggs: Dict[str, Any] = {
            "avg_churn": {"avg": {"field": "is_churn"}},
            "avg_auto_renew": {"avg": {"field": "is_auto_renew"}},
            "paid_users": {"filter": {"range": {"actual_amount_paid": {"gt": 0}}}},
            "avg_paid": {"avg": {"field": "actual_amount_paid"}},
            "avg_age": {"avg": {"field": "age"}},
            "avg_tenure_days": {"avg": {"field": "tenure_days"}},
        }
        if not channel:
            aggs["top_channels"] = {
                "terms": {"field": "registered_via.keyword", "size": 5},
                "aggs": {
                    "churn_rate": {"avg": {"field": "is_churn"}},
                    "auto_renew": {"avg": {"field": "is_auto_renew"}},
                },
            }

        body = {
            "size": 0,
            "track_total_hits": True,
            "query": {"bool": {"filter": must_filters}} if must_filters else {"match_all": {}},
            "aggs": aggs,
        }
        req = urllib.request.Request(
            f"{ES_URL}/{ES_INDEX}/_search",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=ES_TIMEOUT_SEC) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception:
            return None

        total_hits = data.get("hits", {}).get("total", {})
        matched = int(total_hits.get("value", 0) if isinstance(total_hits, dict) else total_hits or 0)
        if matched <= 0:
            if must_filters:
                return {"data_source": "elasticsearch", "matched_users": 0, "message": "未匹配到符合筛选条件的订户"}
            return None

        agg_res = data.get("aggregations", {})
        paid_cnt = int(agg_res.get("paid_users", {}).get("doc_count", 0))
        result: Dict[str, Any] = {
            "data_source": "elasticsearch",
            "filter": {"registered_via": channel, "subscription_type": sub_type},
            "matched_users": matched,
            "churn_rate_pct": round(float((agg_res.get("avg_churn", {}).get("value") or 0.0) * 100), 2),
            "auto_renew_rate_pct": round(float((agg_res.get("avg_auto_renew", {}).get("value") or 0.0) * 100), 2),
            "paid_rate_pct": round((paid_cnt / matched) * 100, 2),
            "avg_actual_paid_ntd": round(float(agg_res.get("avg_paid", {}).get("value") or 0.0), 1),
            "avg_age": round(float(agg_res.get("avg_age", {}).get("value") or 0.0), 1),
            "avg_tenure_days": round(float(agg_res.get("avg_tenure_days", {}).get("value") or 0.0), 1),
        }
        if not channel:
            buckets = agg_res.get("top_channels", {}).get("buckets", [])
            result["top_channels"] = [
                {
                    "channel": b["key"],
                    "users": int(b["doc_count"]),
                    "churn_rate_pct": round(float((b["churn_rate"]["value"] or 0.0) * 100), 1),
                    "auto_renew_rate_pct": round(float((b["auto_renew"]["value"] or 0.0) * 100), 1),
                }
                for b in buckets
            ]
        return result

    def _tool_get_platform_kpi(self, args: Dict[str, Any]) -> Dict[str, Any]:
        channel = args.get("registered_via")
        sub_type = args.get("subscription_type")

        es_result = self._query_es_platform_kpi(channel, sub_type)
        if es_result is not None:
            return es_result

        df = self._load_df()
        if df is None or df.empty:
            return {"error": "Elasticsearch 不可达且本地兜底数据集未找到"}

        sub = df
        if channel:
            sub = sub[sub["registered_via"].astype(str).str.lower() == str(channel).lower()]
        if sub_type:
            sub = sub[sub["subscription_type"].astype(str).str.lower() == str(sub_type).lower()]

        if sub.empty:
            return {"data_source": "csv_fallback", "matched_users": 0, "message": "未匹配到符合筛选条件的订户"}

        result = {
            "data_source": "csv_fallback",
            "filter": {"registered_via": channel, "subscription_type": sub_type},
            "matched_users": int(len(sub)),
            "churn_rate_pct": round(float(sub["is_churn"].mean() * 100), 2),
            "auto_renew_rate_pct": round(float(sub["is_auto_renew"].mean() * 100), 2),
            "paid_rate_pct": round(float((sub["actual_amount_paid"] > 0).mean() * 100), 2),
            "avg_actual_paid_ntd": round(float(sub["actual_amount_paid"].mean()), 1),
            "avg_age": round(float(sub["age"].mean()), 1),
            "avg_tenure_days": round(float(sub["tenure_days"].mean()), 1) if "tenure_days" in sub.columns else None,
        }
        if not channel:
            ch_stats = (
                df.groupby("registered_via")
                .agg(users=("is_churn", "count"), churn_rate=("is_churn", "mean"), auto_renew=("is_auto_renew", "mean"))
                .reset_index()
            )
            result["top_channels"] = [
                {
                    "channel": row["registered_via"],
                    "users": int(row["users"]),
                    "churn_rate_pct": round(float(row["churn_rate"] * 100), 1),
                    "auto_renew_rate_pct": round(float(row["auto_renew"] * 100), 1),
                }
                for _, row in ch_stats.sort_values("users", ascending=False).head(5).iterrows()
            ]
        return result

    def _tool_predict_churn(self, args: Dict[str, Any]) -> Dict[str, Any]:
        payload = {
            "age": int(args.get("age", 28)),
            "tenure_months": float(args.get("tenure_months", 12.0)),
            "payment_plan_days": int(args.get("payment_plan_days", 30)),
            "plan_list_price": int(args.get("plan_list_price", 149)),
            "actual_amount_paid": int(args.get("actual_amount_paid", 149)),
            "is_auto_renew": int(args.get("is_auto_renew", 0)),
            "registered_via": str(args.get("registered_via", "Channel_9")),
            "city": str(args.get("city", "City_13")),
            "gender": str(args.get("gender", "male")),
        }
        return self.churn_predictor(payload)

    def _tool_get_model_report(self, _args: Dict[str, Any]) -> Dict[str, Any]:
        metrics = self.metrics_getter() or {}
        cm = metrics.get("churn_model", {})
        return {
            "dataset_rows": metrics.get("dataset_rows"),
            "leakage_guard": metrics.get("leakage_guard"),
            "selected_model": cm.get("selected"),
            "oot_validation": cm.get("oot_validation"),
            "model_comparison": [
                {
                    "model_name": m.get("model_name"),
                    "roc_auc": m.get("roc_auc"),
                    "pr_auc": m.get("pr_auc"),
                    "f1_score": m.get("f1_score"),
                    "cv_roc_auc": m.get("cv_roc_auc"),
                }
                for m in cm.get("comparison", [])
            ],
            "top_features": cm.get("feature_importances", [])[:5],
        }

    def execute_tool(self, name: str, raw_args: Any) -> Dict[str, Any]:
        if isinstance(raw_args, str):
            try:
                args = json.loads(raw_args) if raw_args.strip() else {}
            except json.JSONDecodeError:
                args = {}
        elif isinstance(raw_args, dict):
            args = raw_args
        else:
            args = {}

        dispatch = {
            "get_platform_kpi_summary": self._tool_get_platform_kpi,
            "predict_subscriber_churn": self._tool_predict_churn,
            "get_model_evaluation_report": self._tool_get_model_report,
        }
        fn = dispatch.get(name)
        if fn is None:
            return {"error": f"未知工具: {name}"}
        try:
            return fn(args)
        except Exception as e:
            return {"error": f"工具执行失败: {e}"}

    def _call_llm(
        self,
        messages: List[Dict[str, Any]],
        api_key: str,
        api_url: str,
        model: str,
        stream: bool = False,
    ):
        payload: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": 0.4,
            "max_tokens": 900,
            "stream": stream,
        }
        if not stream:
            payload["tools"] = TOOLS_SCHEMA
            payload["tool_choice"] = "auto"

        req = urllib.request.Request(
            api_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        return urllib.request.urlopen(req, timeout=API_TIMEOUT_SEC)

    def _offline_tool_fallback(self, question: str) -> Dict[str, Any]:
        q = question.lower()
        trace = []
        t0 = time.time()

        if any(k in q for k in ("预测", "风险", "自动续费关闭", "单用户", "归因")):
            res = self.execute_tool("predict_subscriber_churn", {"age": 26, "tenure_months": 6, "is_auto_renew": 0})
            trace.append({"tool": "predict_subscriber_churn", "duration_ms": round((time.time() - t0) * 1000, 1)})
            drivers = res.get("local_attribution") or []
            driver_text = "、".join(
                f"{d['name']}={d['value']} ({'+' if d['impact_pct'] > 0 else ''}{d['impact_pct']}%)"
                for d in drivers[:3]
            )
            reply = (
                f"**[本地工具调用模式]** 已调用实时 {res.get('model_name', '优选')} 流失预测与局部归因引擎：\n"
                f"- 示例画像（26岁、在网6个月、关闭自动续费）流失概率：**{res.get('churn_risk_probability', 0)*100:.1f}%**（风险等级：**{res.get('risk_level')}**，决策阈值 {res.get('decision_threshold', 0.5)}）。\n"
                + (f"- **核心单样本归因因子**：{driver_text}。\n" if driver_text else "")
                + "- 建议优先推送自动续费首月折扣激励以降低被动断续风险。"
            )
            return {"reply": reply, "trace": trace, "mode": "offline_tool_router"}

        if any(k in q for k in ("模型", "auc", "基线", "oot", "泄露", "特征")):
            rep = self.execute_tool("get_model_evaluation_report", {})
            trace.append({"tool": "get_model_evaluation_report", "duration_ms": round((time.time() - t0) * 1000, 1)})
            sel = rep.get("selected_model") or {}
            oot = rep.get("oot_validation") or {}
            feats = "、".join(f"{f['name']}({f['importance']*100:.1f}%)" for f in rep.get("top_features", [])[:3])
            reply = (
                f"**[本地工具调用模式]** 真实模型评估摘要：\n"
                f"- 优选模型：**{sel.get('model_name')}**（测试集 ROC-AUC **{sel.get('roc_auc')}**，PR-AUC **{sel.get('pr_auc')}**，F1 **{sel.get('f1_score')}**）。\n"
                f"- OOT 时间切分泛化验证（{oot.get('oot_date_range')}）：ROC-AUC **{oot.get('oot_roc_auc')}**，F1 **{oot.get('oot_f1')}**。\n"
                f"- Top 3 特征重要性：{feats}。"
            )
            return {"reply": reply, "trace": trace, "mode": "offline_tool_router"}

        kpi = self.execute_tool("get_platform_kpi_summary", {})
        trace.append({"tool": "get_platform_kpi_summary", "duration_ms": round((time.time() - t0) * 1000, 1)})
        top_channels = kpi.get("top_channels") or []

        if any(k in q for k in ("渠道", "channel", "对比", "自动续费", "流失率")) and top_channels:
            rows_md = "\n".join(
                f"| {c['channel']} | {c['users']:,} | {c['auto_renew_rate_pct']}% | {c['churn_rate_pct']}% |"
                for c in top_channels
            )
            best_ch = min(top_channels, key=lambda x: x["churn_rate_pct"])
            worst_ch = max(top_channels, key=lambda x: x["churn_rate_pct"])
            reply = (
                f"**[本地工具调用模式]** KKBox 各注册获客渠道核心指标对比（样本 `{kpi.get('matched_users'):,}` 人，来源 `{kpi.get('data_source')}`）：\n\n"
                "| 注册渠道 | 订户数 | 自动续费率 | 流失率 |\n"
                "| :--- | ---: | ---: | ---: |\n"
                f"{rows_md}\n\n"
                f"- **核心洞察**：`{best_ch['channel']}` 表现最优（自动续费率 **{best_ch['auto_renew_rate_pct']}%**、流失率仅 **{best_ch['churn_rate_pct']}%**），"
                f"而 `{worst_ch['channel']}` 流失率高达 **{worst_ch['churn_rate_pct']}%**（自动续费率仅 {worst_ch['auto_renew_rate_pct']}%），建议重点对低续费渠道推广首月续费激励。\n"
                "- 配置 `.env` 中的 `LLM_API_KEY`（与 FinSight-Agent 通用）即可切换在线大模型深度分析。"
            )
            return {"reply": reply, "trace": trace, "mode": "offline_tool_router"}

        reply = (
            f"**[本地工具调用模式]** KKBox 真实订户大盘指标：\n"
            f"- 订户样本：**{kpi.get('matched_users')}** 人，流失率 **{kpi.get('churn_rate_pct')}%**，自动续费率 **{kpi.get('auto_renew_rate_pct')}%**，付费率 **{kpi.get('paid_rate_pct')}%**，客单实付均值 **{kpi.get('avg_actual_paid_ntd')} NTD**。\n"
            f"- 在 `.env` 中配置 `LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL`（与 FinSight-Agent 通用）即可启用大模型多轮自主工具调用与真流式生成。"
        )
        return {"reply": reply, "trace": trace, "mode": "offline_tool_router"}

    def chat(self, message: str, history: Optional[List[Dict[str, str]]] = None) -> Dict[str, Any]:
        t_start = time.time()
        api_key, api_url, model = resolve_llm_config()
        if not api_key:
            out = self._offline_tool_fallback(message)
            out["latency_ms"] = round((time.time() - t_start) * 1000, 1)
            return out

        messages: List[Dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
        if history:
            for item in history[-6:]:
                if item.get("role") in ("user", "assistant") and item.get("content"):
                    messages.append({"role": item["role"], "content": item["content"]})
        messages.append({"role": "user", "content": message})

        trace = []
        for _step in range(MAX_TOOL_ROUNDS):
            with self._call_llm(messages, api_key, api_url, model, stream=False) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            choice_msg = data["choices"][0]["message"]
            tool_calls = choice_msg.get("tool_calls") or []

            if not tool_calls:
                return {
                    "reply": (choice_msg.get("content") or "").strip(),
                    "trace": trace,
                    "mode": "deepseek_function_calling",
                    "latency_ms": round((time.time() - t_start) * 1000, 1),
                }

            messages.append(choice_msg)
            for tc in tool_calls:
                fn_name = tc["function"]["name"]
                fn_args = tc["function"].get("arguments", "{}")
                t_tool = time.time()
                tool_res = self.execute_tool(fn_name, fn_args)
                trace.append({
                    "tool": fn_name,
                    "arguments": fn_args,
                    "duration_ms": round((time.time() - t_tool) * 1000, 1),
                })
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": json.dumps(tool_res, ensure_ascii=False),
                })

        # 触发最大步数熔断时强制生成汇总回复
        with self._call_llm(messages, api_key, api_url, model, stream=False) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return {
            "reply": (data["choices"][0]["message"].get("content") or "").strip(),
            "trace": trace,
            "mode": "deepseek_function_calling_capped",
            "latency_ms": round((time.time() - t_start) * 1000, 1),
        }

    def chat_stream(self, message: str, history: Optional[List[Dict[str, str]]] = None) -> Generator[str, None, None]:
        """SSE 流式接口：先完成按需工具调用并推送 trace 事件，再流式输出最终回答。"""
        api_key, api_url, model = resolve_llm_config()
        if not api_key:
            out = self._offline_tool_fallback(message)
            yield f"event: trace\ndata: {json.dumps(out['trace'], ensure_ascii=False)}\n\n"
            for chunk in [out["reply"][i:i + 16] for i in range(0, len(out["reply"]), 16)]:
                yield f"data: {json.dumps({'delta': chunk}, ensure_ascii=False)}\n\n"
            yield "event: done\ndata: {}\n\n"
            return

        messages: List[Dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
        if history:
            for item in history[-6:]:
                if item.get("role") in ("user", "assistant") and item.get("content"):
                    messages.append({"role": item["role"], "content": item["content"]})
        messages.append({"role": "user", "content": message})

        trace = []
        for _step in range(MAX_TOOL_ROUNDS):
            with self._call_llm(messages, api_key, api_url, model, stream=False) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            choice_msg = data["choices"][0]["message"]
            tool_calls = choice_msg.get("tool_calls") or []
            if not tool_calls:
                content = (choice_msg.get("content") or "").strip()
                yield f"event: trace\ndata: {json.dumps(trace, ensure_ascii=False)}\n\n"
                for chunk in [content[i:i + 20] for i in range(0, len(content), 20)]:
                    yield f"data: {json.dumps({'delta': chunk}, ensure_ascii=False)}\n\n"
                yield "event: done\ndata: {}\n\n"
                return

            messages.append(choice_msg)
            for tc in tool_calls:
                fn_name = tc["function"]["name"]
                fn_args = tc["function"].get("arguments", "{}")
                t_tool = time.time()
                tool_res = self.execute_tool(fn_name, fn_args)
                step_info = {
                    "tool": fn_name,
                    "arguments": fn_args,
                    "duration_ms": round((time.time() - t_tool) * 1000, 1),
                }
                trace.append(step_info)
                yield f"event: tool\ndata: {json.dumps(step_info, ensure_ascii=False)}\n\n"
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": json.dumps(tool_res, ensure_ascii=False),
                })

        # 最终轮流式输出大模型回答
        yield f"event: trace\ndata: {json.dumps(trace, ensure_ascii=False)}\n\n"
        with self._call_llm(messages, api_key, api_url, model, stream=True) as resp:
            for raw_line in resp:
                line = raw_line.decode("utf-8", errors="ignore").strip()
                if not line.startswith("data:"):
                    continue
                payload_str = line[5:].strip()
                if payload_str == "[DONE]":
                    break
                try:
                    evt = json.loads(payload_str)
                    delta = evt["choices"][0].get("delta", {}).get("content", "")
                    if delta:
                        yield f"data: {json.dumps({'delta': delta}, ensure_ascii=False)}\n\n"
                except Exception:
                    continue
        yield "event: done\ndata: {}\n\n"
