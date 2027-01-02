# KKBox Pulse：音乐流媒体用户行为分析与流失预测平台

[![KKBox Pulse Analytics CI](https://github.com/cdzjzxyz/kkbox-streaming-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/cdzjzxyz/kkbox-streaming-analytics/actions/workflows/ci.yml)
[![Spark](https://img.shields.io/badge/Apache_Spark-3.1-orange.svg)](https://spark.apache.org/)
[![Hive](https://img.shields.io/badge/Apache_Hive-4--Layer_DW-yellow.svg)](https://hive.apache.org/)
[![Elasticsearch](https://img.shields.io/badge/Elasticsearch-7.x-005571.svg)](https://www.elastic.co/)
[![FastAPI](https://img.shields.io/badge/FastAPI-ML_%26_SSE_Agent-009688.svg)](https://fastapi.tiangolo.com/)
[![Spring Boot](https://img.shields.io/badge/Spring_Boot-2.7-6DB33F.svg)](https://spring.io/projects/spring-boot)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg)](https://www.docker.com/)

全栈大数据与 AI 分析平台：基于真实 **WSDM 2017 KKBox** 商业订阅数据集，打通 **Hadoop / Hive 4 层数仓（ODS → DWD → DWS → ADS 上卷复用）+ Spark 分布式 ETL + 防目标泄露机器学习（含 OOT 时间切分验证与局部边际归因）+ Elasticsearch 毫秒检索 + FastAPI Function Calling / SSE 流式智能体 + Spring Boot 业务安全网关 + Vue 3 Obsidian Minimal 前端工作台**。

---

## 界面预览

### 1. 全平台数据大盘（50,000 名真实 WSDM 商业订户）
![KKBox Pulse 全平台数据大盘](docs/screenshots/kkbox-dashboard.png)

> Obsidian Minimal 暗色工作台：50,000 名真实商业订户 KPI、套餐层级分布、注册渠道流失象限与实时业务洞察。

### 2. 防泄露流失预警、单样本局部边际归因与 K-Means 价值分群
![KKBox Pulse 算法实时预测与边际归因](docs/screenshots/kkbox-prediction.png)

> FastAPI 实时推理（Random Forest 流失风险 + GBDT 自动续费意愿 + K-Means 商业分群）、单样本介入式局部归因 Top 因子与特征偏差雷达对比。

### 3. DeepInsight AI 真流式 Function Calling 与 Markdown 表格洞察
![KKBox DeepInsight AI 真流式智能助手](docs/screenshots/kkbox-ai-drawer.png)

> 端到端真 SSE 流式输出（`stream=True` + Function Calling 3 工具实时耗时追踪）与完整 GFM Markdown 标题/表格渲染，支持统一 `.env` 接入硅基流动 / DeepSeek / OpenAI 兼容模型。

### 4. 离线数仓治理看板（SCD2 / `dws_user_sub_nd` 消融 / Cohort / MRR / RFM / DQ 5/5）
![KKBox Pulse 离线数仓治理看板](docs/screenshots/kkbox-governance.png)

> 侧边栏直达 `数仓治理`（经 Spring Boot `/api/predict/dw-governance` 代理 FastAPI `/dw/governance`，支持本地 JSON 降级），完整可视化 MRR 收入桥、RFM 分层流失率、`dws_user_sub_nd` 诚实消融对比、DQ 5/5 校验门禁与 2005–2017 Cohort 留存热力表。

---

## 1. 真实商业数据源与防目标泄露

- **数据集来源**：WSDM 2017 KKBox Churn Prediction Challenge 官方商业订阅数据集（Kvamme et al., *JMLR* 2019 / `pytorch-survival/kkbox`）。
- **清洗与数仓流水线（支持 PySpark 全量 178 万原生清洗 + 5 万开箱 CSV 双模式）**：
  - 原始 Parquet（`data/kkbox_wsdm_real.parquet`）：**1,786,358** 条商业订阅记录，覆盖 **1,582,202** 名唯一订户 (`msno`)。
  - **PySpark 分布式清洗**（`spark/spark_etl_process.py` 自动检测 `RAW_PARQUET_PATH` 或 `data/kkbox_wsdm_real.parquet`）：零 UDF 原生 `expm1` 反变换、质量过滤与 `Window.partitionBy("msno")` 最新周期去重 → **613,684** 名完整画像唯一订户直接入 Hive 四层 ORC 数仓。
  - **50,000 行分层抽样开箱模式**（`spark/prepare_kkbox_real_dataset.py` 导出 `spark/kkbox_real_user_behavior_50000_rows.csv`）：未挂载 105MB Parquet 时 `spark_etl_process.py` 自动平滑回退至 50,000 名真实订户标准 CSV，兼顾 GitHub 仓库体量与本地零门槛复现。
- **防目标泄露（Target Leakage）与时间外验证（OOT）**：
  - **流失预警模型**：按唯一订户 `msno` 去重，剔除生存目标时长 `survival_days`（`r = -0.5567`）、主动退订标记 `is_cancel`、状态标签及历史绑定字段，仅使用 13 维事前可观测商业特征；补充按 `signup_date` 排序的 **80/20 Out-of-Time（OOT）** 跨时间泛化验证。
  - **自动续费预测模型**：剔除结账后账单 SKU 字段，仅保留结账前人口画像、在网时长与获客渠道。

> 注：原始 105MB Parquet 文件已通过 `.gitignore` 排除，如需从原始数据重新抽样可放入 `data/` 目录运行 `prepare_kkbox_real_dataset.py`；仓库保留 50,000 行标准抽样 CSV 供开箱运行。

---

## 2. 系统总体架构

```text
WSDM 2017 KKBox 原始商业 Parquet (1,786,358 条真实订阅记录)
        │  spark/prepare_kkbox_real_dataset.py (清洗 / expm1 无损反变换 / 分层抽样)
        ▼
50,000 名完整画像真实订户数据集 (spark/kkbox_real_user_behavior_50000_rows.csv)
        │
        ▼
[Spark 3.1 4 层数仓 ETL] (spark/spark_etl_process.py)
  ├─ Hive ODS (ods_kkbox_user_behavior, ORC)
  ├─ Hive DWD (去重 / 异常过滤 / 折扣率 / 日均客单价 / 价值象限衍生, ORC)
  ├─ Hive DWS (城市×套餐×渠道轻度汇总宽表，保留可加性 sum_* 中间量, ORC)
  ├─ Hive ADS (8 张大盘集市表，其中 5 张核心集市基于 DWS 上卷聚合, ORC)
  └─ Elasticsearch 分布式 mapPartitions 批量写入 (显式 MultiField Mapping + errors 校验)
        │
        ├──► [ML 推理与 AI Agent 服务 (:5000)] (spark/ml_service.py + ai_agent.py)
        │      ├─ Task 1 商业流失预警 (LR 基线 AUC=0.7776 → 优选模型 AUC=0.8021, PR-AUC=0.9249, F1=87.49% | OOT AUC=0.7481)
        │      ├─ Task 2 自动续费签约预测 (GBDT AUC=0.7921 | Spark GBT AUC=0.7892)
        │      ├─ Task 3 K-Means 价值分群 (K=4, Silhouette=0.5563 | Spark=0.6854)
        │      ├─ 单样本局部边际归因 (Interventional Marginal Attribution)
        │      └─ DeepInsight Agent：Function Calling 3 工具 + 3 轮熔断 + SSE 流式 + ES 分布式聚合优先（CSV 自动兜底）
        │
        └──► [Spring Boot 2.7 业务与安全网关 (:8088)]
               ├─ HS256 JWT 鉴权 + RBAC 拦截 + PBKDF2-HMAC-SHA256 随机盐密码哈希
               ├─ HiveServer2 JDBC 查询 + Spring Cache + 全 8 个大盘接口 ES 无感降级
               ├─ Elasticsearch 多维检索 + Percentiles 真实分位 + CSV 导入导出
               └─ AI 代理网关（透传 FastAPI SSE 流式输出，未配 API Key 自动离线工具路由降级）
                      │
                      ▼
               [Vue 3 + ECharts 5 Obsidian Minimal 工作台 (:3000)]（详见 DESIGN.md）
```

---

## 3. 项目目录结构

```plaintext
.
├── backend/                     # Spring Boot 2.7 业务网关（JWT、ES/Hive 查询、JUnit 单测）
├── frontend/                    # Vue 3 + Vite + ECharts 5 前端（Obsidian Minimal 风格）
├── spark/
│   ├── prepare_kkbox_real_dataset.py  # 原始 Parquet 清洗与 50,000 行分层抽样
│   ├── spark_etl_process.py           # Spark 4 层数仓 ETL 与 ES 分布式写入
│   ├── spark_ml_train.py              # 防泄露模型训练、基线对比与 OOT 评估
│   ├── pyspark_mllib_train.py         # PySpark MLlib 分布式训练基准对比
│   ├── ml_service.py                  # FastAPI 模型推理、局部归因与 /dw/governance 接口 (:5000)
│   ├── ai_agent.py                    # DeepInsight Function Calling + 真 SSE 流式 Agent（ES 聚合优先）
│   ├── dw_offline_governance.py       # SCD2 拉链表、Cohort 留存、MRR 拆解、RFM 与 DQ/金额守恒门禁
│   ├── dw_dq_report.json              # 自动 DQ 与金额守恒对账报告（5/5 通过，误差 0.0 NTD）
│   ├── dw_advanced_analytics.json     # Cohort / MRR / RFM 高级订阅分析产出
│   └── tests/                         # pytest 自动化测试（11 项：ML/Agent 6 + PySpark 2 + 数仓治理 3）
├── orchestration/
│   ├── dags/kkbox_offline_dw_dag.py          # Apache Airflow 2.9 日调度 DAG（支持 dt 回溯）
│   └── dolphinscheduler/kkbox_dw_workflow.json # DolphinScheduler 3.x 同构工作流定义
├── docker/                      # Hadoop / Hive / Spark / Elasticsearch / ML 容器编排
├── scripts/start_backend.bat    # Windows 后端一键编译启动脚本
├── .github/workflows/ci.yml     # GitHub Actions CI（Maven JUnit + pytest + Vite Build）
├── .env.example                 # 环境变量模板（ES/Hive/JWT/DeepSeek）
└── DESIGN.md                    # 前端视觉令牌与三端响应式布局规范
```

---

## 4. 快速启动与复现

### (1) 环境变量配置
参考 [.env.example](.env.example) 在根目录配置 `.env`（兼容 OpenAI 协议的 `LLM_API_KEY / LLM_BASE_URL / LLM_MODEL`，与 `FinSight-Agent` 及历史 `DEEPSEEK_*` 通用；未配置时自动降级为本地真实数据工具路由）：
```powershell
copy .env.example .env
```

### (2) 启动大数据基础设施并执行 Spark 4 层 ETL
```bash
cd docker
docker compose up -d --build
docker exec -it kkbox-spark-master /spark/bin/spark-submit --master spark://spark-master:7077 /app/spark_etl_process.py
```
> 若仅快速本地验证检索与推理，也可直接运行 `python spark/load_kkbox_to_es.py` 将 50,000 条真实订户灌入 Elasticsearch。

### (3) 启动 Python ML & AI 服务 (:5000)
```bash
cd spark
pip install -r requirements.txt
python -m uvicorn ml_service:app --host 127.0.0.1 --port 5000
```

### (4) 启动 Spring Boot 后端 (:8088) 与 Vue 3 前端 (:3000)
```bash
cd backend
mvn spring-boot:run
```
```bash
cd frontend
npm install
npm run dev
```
- 浏览器访问：**http://127.0.0.1:3000/**
- 管理员演示账号：`admin` / `admin123`（可通过 `ADMIN_USERNAME` / `ADMIN_PASSWORD` 环境变量覆盖）
- 真实订户画像演示账号：任意数字 ID（`1` ~ `50000`），默认演示密码 `123456`

---

## 5. 自动化测试与 CI

```bash
# Java 鉴权、AI 解析与 Hive 快速熔断单测（4/4 通过）
cd backend && mvn test

# Python ML 推理、局部归因、Agent 真流式、PySpark 清洗与离线数仓治理测试（12/12 通过）
cd spark && pytest -v

# 前端生产构建验证
cd frontend && npm run build
```
- **自动化测试与 CI**
  - 详见 `.github/workflows/ci.yml`：Push / PR 自动执行后端 JUnit、Python pytest 与前端 Vite 构建检查。

---

## 6. 企业级离线数仓治理扩展（SCD2 / Cohort / MRR / DQ / DAG）

在原有 4 层 Hive 数仓之上，新增 [spark/dw_offline_governance.py](spark/dw_offline_governance.py) 与标准调度编排：

1. **SCD Type-2 拉链表（`dim_user_zipper`）**：在 [spark/dw_offline_governance.py](spark/dw_offline_governance.py) 实现 `build_scd2_zipper` 与历史时点点查 `query_zipper_as_of(date)`，并在 [spark/spark_etl_process.py](spark/spark_etl_process.py) 末尾写入 Hive ORC `kkbox_db.dim_user_zipper`。
2. **多窗口滚动特征（`dws_user_sub_nd`）与诚实消融实验**：零目标泄露构建 `tenure` 多时间窗标记（`7d/14d/30d/90d/365d`）、渠道/套餐相对消费比、滞后 1 期注册月 `3m/12m` 滚动均值及衰减比（`avg_cohort_auto_decay_3m_vs_12m = 0.9719`）。**真实消融结论**（`GBDT`，80/20 分层切分）：13 维基线 **`ROC-AUC = 0.8024 / PR-AUC = 0.9253`** vs 27 维 **`ROC-AUC = 0.8020 (-0.0004) / PR-AUC = 0.9247 (-0.0006)`**——因单快照 CSV 缺少多期逐笔交易流水，故生产模型保持更精简的 13 维特征，避免无效膨胀。
3. **Cohort 年度留存队列（`ads_cohort_retention`）**：基于 50,000 名真实订户 `signup_date` 与 `survival_days` 输出 `2005–2017` 共 13 个队列的 `M0 / M1 / M2 / M3 / M6 / M12` 留存矩阵（见 [spark/dw_advanced_analytics.json](spark/dw_advanced_analytics.json)）。
4. **订阅 MRR 拆解与 RFM 分层**：
   - 总 MRR **`6,160,252.08 NTD`**（`ARPU = 123.21 NTD`、`ARPPU = 154.21 NTD`、估算 `LTV = 204.13 NTD`）；留存 MRR `1,670,662.23 NTD`（自动续费稳固 `1,123,827.77`、手动高危 `546,834.45`）。
   - RFM 洞察：**成长自动续费**群体流失率仅 **`44.2%`**，而**高值待召回**（客均 `633.87 NTD`，占 `23.22%`）流失率达 **`83.14%`**。
5. **自动数据质量门禁与金额守恒对账**（[spark/dw_dq_report.json](spark/dw_dq_report.json)）：5/5 校验全部通过——主键 `msno` 零重复、关键列空值率 `0.0%`、`ODS → DWD → DWS` 实付总额 `13,172,095.0 NTD` **误差 `0.0 NTD`**；`spark_etl_process.py` 末尾已接入 `msno` 唯一性与 `DWD → DWS` (`sum_actual_paid`) 守恒阻断断言。
6. **标准调度编排**：新增 Apache Airflow 2.9 DAG（[orchestration/dags/kkbox_offline_dw_dag.py](orchestration/dags/kkbox_offline_dw_dag.py)，支持 `dt` 回溯与失败告警）与 DolphinScheduler 工作流（[orchestration/dolphinscheduler/kkbox_dw_workflow.json](orchestration/dolphinscheduler/kkbox_dw_workflow.json)）。
7. **API 与前端治理看板**：FastAPI 暴露 `GET /dw/governance`，Spring Boot 新增 `/api/predict/dw-governance` 代理（带本地 JSON 降级），Vue 3 侧边栏新增 **`数仓治理`** 看板（[frontend/src/components/DwGovernance.vue](frontend/src/components/DwGovernance.vue)），可视化 MRR 拆解、RFM 分层、`dws_user_sub_nd` 消融、DQ 门禁与 2005–2017 Cohort 留存热力表。

```bash
# 重新生成离线数仓治理报告与高级分析指标
python spark/dw_offline_governance.py

# 运行治理与 DAG 结构单测
cd spark && pytest tests/test_dw_governance.py -v
```
