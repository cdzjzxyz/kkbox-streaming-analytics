<template>
  <div class="dw-page">
    <section class="dw-header">
      <div>
        <h1 class="dw-title">离线数仓治理看板</h1>
        <p class="dw-sub">
          SCD2 拉链表 · dws_user_sub_nd 多窗口消融 · Cohort 年度留存 · MRR / LTV 拆解 · 自动 DQ 守恒门禁
        </p>
      </div>
      <div class="dw-head-right">
        <span class="dw-pill">
          <span :class="['dw-dot', dqPassed ? 'dot-teal' : 'dot-rose']"></span>
          <span>{{ dqPassed ? `DQ 门禁 ${passedCount}/${totalChecks} 通过` : 'DQ 校验存在异常' }}</span>
        </span>
        <span class="dw-pill mono">基准日 {{ analytics.anchor_date || '2017-03-31' }}</span>
      </div>
    </section>

    <div v-if="errorMsg" class="dw-err">加载数仓治理数据失败：{{ errorMsg }}</div>

    <!-- KPI 指标带 -->
    <section class="dw-kpi-grid">
      <div class="dw-kpi">
        <div class="dw-kpi-top"><span>总 MRR</span><span class="dw-dot dot-sky"></span></div>
        <div class="dw-kpi-val">{{ fmtM(mrr.total_mrr_ntd) }}<small>NTD</small></div>
      </div>
      <div class="dw-kpi">
        <div class="dw-kpi-top"><span>ARPU / ARPPU</span><span class="dw-dot dot-teal"></span></div>
        <div class="dw-kpi-val">{{ fmt1(mrr.arpu_ntd) }}<small>/ {{ fmt1(mrr.arppu_ntd) }}</small></div>
      </div>
      <div class="dw-kpi">
        <div class="dw-kpi-top"><span>估算 LTV</span><span class="dw-dot dot-sky"></span></div>
        <div class="dw-kpi-val">{{ fmt1(mrr.estimated_ltv_ntd) }}<small>NTD</small></div>
      </div>
      <div class="dw-kpi">
        <div class="dw-kpi-top"><span>DWD → DWS 误差</span><span class="dw-dot dot-teal"></span></div>
        <div class="dw-kpi-val">{{ fmt1(revDiff) }}<small>NTD</small></div>
      </div>
      <div class="dw-kpi">
        <div class="dw-kpi-top"><span>Cohort 队列数</span><span class="dw-dot dot-amber"></span></div>
        <div class="dw-kpi-val">{{ cohorts.length }}<small>年</small></div>
      </div>
      <div class="dw-kpi">
        <div class="dw-kpi-top"><span>SCD2 追踪列</span><span class="dw-dot dot-lav"></span></div>
        <div class="dw-kpi-val">{{ trackedCols.length }}<small>列</small></div>
      </div>
    </section>

    <!-- 2 列主图：MRR 拆解 + RFM 分层 -->
    <section class="dw-two-col">
      <div class="dw-card">
        <div class="dw-card-head">
          <h3>MRR 经常性收入拆解</h3>
          <span class="dw-card-sub">净留存率 {{ fmt1(mrr.net_mrr_retention_pct) }}%</span>
        </div>
        <div ref="mrrChartRef" class="dw-chart"></div>
      </div>

      <div class="dw-card">
        <div class="dw-card-head">
          <h3>RFM 订阅分层规模与流失率</h3>
          <span class="dw-card-sub">{{ rfmSegments.length }} 个价值象限</span>
        </div>
        <div ref="rfmChartRef" class="dw-chart"></div>
      </div>
    </section>

    <!-- 2 列治理详情：消融实验 + DQ 门禁明细 -->
    <section class="dw-two-col">
      <div class="dw-card">
        <div class="dw-card-head">
          <h3>dws_user_sub_nd 多窗口特征消融</h3>
          <span class="dw-card-sub">GBDT · 80/20 分层</span>
        </div>
        <div class="ablation-grid">
          <div class="ab-box">
            <span class="ab-label">基线特征 ({{ ablation.baseline_features || 13 }} 维)</span>
            <strong class="ab-val mono">{{ ablation.baseline_roc_auc ?? '--' }}</strong>
            <span class="ab-sub mono">PR-AUC {{ ablation.baseline_pr_auc ?? '--' }}</span>
          </div>
          <div class="ab-box">
            <span class="ab-label">+ nd 滚动特征 ({{ ablation.nd_features || 27 }} 维)</span>
            <strong class="ab-val mono">{{ ablation.nd_roc_auc ?? '--' }}</strong>
            <span class="ab-sub mono">PR-AUC {{ ablation.nd_pr_auc ?? '--' }}</span>
          </div>
          <div class="ab-box">
            <span class="ab-label">Δ ROC-AUC</span>
            <strong class="ab-val mono" :class="(ablation.delta_roc_auc || 0) >= 0 ? 'txt-teal' : 'txt-amber'">
              {{ fmtDelta(ablation.delta_roc_auc) }}
            </strong>
            <span class="ab-sub">保留精简 13 维</span>
          </div>
        </div>
        <p class="dw-note">{{ ablation.note || '单快照 CSV 缺少多期逐笔交易流水，故线上模型保持 13 维零泄露基线。' }}</p>
        <div class="scd-row">
          <span class="scd-key">SCD2 拉链表</span>
          <span class="mono scd-val">{{ zipper.table || 'dim_user_zipper' }} · 样本 {{ zipper.sample_records || 0 }} 行 ({{ trackedCols.join(', ') }})</span>
        </div>
      </div>

      <div class="dw-card">
        <div class="dw-card-head">
          <h3>自动数据质量门禁 (DQ Checks)</h3>
          <span class="dw-card-sub">DWD {{ (dq.dwd_rows || 0).toLocaleString() }} 行</span>
        </div>
        <div class="table-wrap">
          <table class="obs-table">
            <thead>
              <tr>
                <th>校验项</th>
                <th>规则说明</th>
                <th class="num">结果</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="c in (dq.checks || [])" :key="c.check">
                <td class="mono dq-key">{{ c.check }}</td>
                <td class="muted dq-desc">{{ c.detail }}</td>
                <td class="num">
                  <span :class="['tag', c.passed ? 'tag-teal' : 'tag-rose']">{{ c.passed ? 'PASS' : 'FAIL' }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- 全宽 Cohort 留存矩阵 -->
    <section class="dw-card">
      <div class="dw-card-head">
        <h3>Cohort 年度订阅留存矩阵 (2005–2017)</h3>
        <span class="dw-card-sub">M0 / M1 / M2 / M3 / M6 / M12 生存率 (%)</span>
      </div>
      <div class="table-wrap">
        <table class="obs-table cohort-table">
          <thead>
            <tr>
              <th>队列</th>
              <th class="num">人数</th>
              <th class="num">自动续费率</th>
              <th class="num">流失率</th>
              <th class="num">M0</th>
              <th class="num">M1</th>
              <th class="num">M2</th>
              <th class="num">M3</th>
              <th class="num">M6</th>
              <th class="num">M12</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in cohorts" :key="row.cohort">
              <td class="mono bold">{{ row.cohort }}</td>
              <td class="num mono">{{ row.users.toLocaleString() }}</td>
              <td class="num mono">{{ row.auto_renew_pct.toFixed(1) }}%</td>
              <td class="num mono muted">{{ row.churn_rate_pct.toFixed(1) }}%</td>
              <td v-for="k in ['m0', 'm1', 'm2', 'm3', 'm6', 'm12']" :key="k" class="num mono" :style="heatStyle(row[k])">
                {{ row[k].toFixed(1) }}%
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<script>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from 'vue'
import axios from 'axios'
import * as echarts from 'echarts'

export default {
  name: 'DwGovernance',
  setup() {
    const dq = ref({})
    const analytics = ref({})
    const errorMsg = ref('')
    const mrrChartRef = ref(null)
    const rfmChartRef = ref(null)
    let mrrChart = null
    let rfmChart = null
    let resizeHandler = null

    const mrr = computed(() => analytics.value.mrr_bridge || {})
    const cohorts = computed(() => analytics.value.cohort_retention || [])
    const rfmSegments = computed(() => analytics.value.rfm_segments || [])
    const zipper = computed(() => analytics.value.scd2_zipper_sample || {})
    const trackedCols = computed(() => zipper.value.tracked_columns || [])
    const ndSummary = computed(() => analytics.value.dws_user_sub_nd_summary || {})
    const ablation = computed(() => ndSummary.value.feature_ablation || {})

    const dqPassed = computed(() => Boolean(dq.value.passed))
    const totalChecks = computed(() => (dq.value.checks || []).length)
    const passedCount = computed(() => (dq.value.checks || []).filter(c => c.passed).length)
    const revDiff = computed(() => {
      const c = (dq.value.checks || []).find(x => x.check === 'dwd_to_dws_revenue_conservation')
      return c ? Number(c.value) : 0
    })

    const fmt1 = (v) => {
      const n = Number(v)
      return Number.isFinite(n) ? n.toLocaleString('en-US', { minimumFractionDigits: 1, maximumFractionDigits: 2 }) : '--'
    }
    const fmtM = (v) => {
      const n = Number(v)
      return Number.isFinite(n) ? `${(n / 1_000_000).toFixed(2)}M` : '--'
    }
    const fmtDelta = (v) => {
      const n = Number(v)
      if (!Number.isFinite(n)) return '--'
      return `${n >= 0 ? '+' : ''}${n.toFixed(4)}`
    }
    const heatStyle = (pct) => {
      const alpha = Math.max(0.04, Math.min(0.42, (Number(pct) || 0) / 240))
      return { background: `rgba(52, 211, 153, ${alpha.toFixed(2)})` }
    }

    const renderCharts = () => {
      if (mrrChartRef.value && mrr.value.total_mrr_ntd) {
        if (!mrrChart) mrrChart = echarts.init(mrrChartRef.value)
        const items = [
          { name: '总 MRR', value: mrr.value.total_mrr_ntd || 0, color: '#60a5fa' },
          { name: '已流失', value: mrr.value.churned_mrr_ntd || 0, color: '#f87171' },
          { name: '留存总计', value: mrr.value.retained_mrr_ntd || 0, color: '#34d399' },
          { name: '自动续费稳固', value: mrr.value.auto_renew_mrr_ntd || 0, color: '#22c55e' },
          { name: '手动高危', value: mrr.value.manual_at_risk_mrr_ntd || 0, color: '#f59e0b' }
        ]
        mrrChart.setOption({
          tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, backgroundColor: '#18181b', borderColor: 'rgba(255,255,255,0.12)', textStyle: { color: '#fafafa', fontSize: 12 } },
          grid: { left: 12, right: 20, top: 18, bottom: 26, containLabel: true },
          xAxis: { type: 'category', data: items.map(i => i.name), axisLabel: { color: '#a1a1aa', fontSize: 11, interval: 0 }, axisLine: { lineStyle: { color: 'rgba(255,255,255,0.08)' } } },
          yAxis: { type: 'value', axisLabel: { color: '#71717a', fontSize: 10.5, formatter: v => `${(v / 1_000_000).toFixed(1)}M` }, splitLine: { lineStyle: { color: 'rgba(255,255,255,0.05)' } } },
          series: [{
            type: 'bar',
            barMaxWidth: 40,
            data: items.map(i => ({ value: Math.round(i.value), itemStyle: { color: i.color, borderRadius: [5, 5, 0, 0] } })),
            label: { show: true, position: 'top', color: '#a1a1aa', fontSize: 10.5, fontFamily: 'JetBrains Mono, monospace', formatter: ({ value }) => `${(value / 1_000_000).toFixed(2)}M` }
          }]
        })
      }

      if (rfmChartRef.value && rfmSegments.value.length) {
        if (!rfmChart) rfmChart = echarts.init(rfmChartRef.value)
        rfmChart.setOption({
          tooltip: { trigger: 'axis', backgroundColor: '#18181b', borderColor: 'rgba(255,255,255,0.12)', textStyle: { color: '#fafafa', fontSize: 12 } },
          legend: { top: 0, right: 8, textStyle: { color: '#a1a1aa', fontSize: 11 }, itemWidth: 10, itemHeight: 8 },
          grid: { left: 12, right: 14, top: 34, bottom: 26, containLabel: true },
          xAxis: { type: 'category', data: rfmSegments.value.map(s => s.segment), axisLabel: { color: '#a1a1aa', fontSize: 10.5, interval: 0, rotate: 12 }, axisLine: { lineStyle: { color: 'rgba(255,255,255,0.08)' } } },
          yAxis: [
            { type: 'value', axisLabel: { color: '#71717a', fontSize: 10 }, splitLine: { lineStyle: { color: 'rgba(255,255,255,0.05)' } } },
            { type: 'value', min: 0, max: 100, axisLabel: { color: '#71717a', fontSize: 10, formatter: '{value}%' }, splitLine: { show: false } }
          ],
          series: [
            { name: '订户数', type: 'bar', barMaxWidth: 30, itemStyle: { color: '#60a5fa', borderRadius: [4, 4, 0, 0] }, data: rfmSegments.value.map(s => s.users) },
            { name: '流失率 (%)', type: 'line', yAxisIndex: 1, smooth: true, symbolSize: 6, itemStyle: { color: '#f87171' }, lineStyle: { width: 2, color: '#f87171' }, data: rfmSegments.value.map(s => s.churn_rate_pct) }
          ]
        })
      }
    }

    const loadData = async () => {
      try {
        const res = await axios.get('/api/predict/dw-governance')
        dq.value = res.data?.dq_report || {}
        analytics.value = res.data?.analytics || {}
        await nextTick()
        renderCharts()
      } catch (e) {
        errorMsg.value = e?.message || '无法读取数仓治理接口'
      }
    }

    onMounted(() => {
      loadData()
      resizeHandler = () => {
        mrrChart && mrrChart.resize()
        rfmChart && rfmChart.resize()
      }
      window.addEventListener('resize', resizeHandler)
    })

    onBeforeUnmount(() => {
      window.removeEventListener('resize', resizeHandler)
      mrrChart && mrrChart.dispose()
      rfmChart && rfmChart.dispose()
    })

    return {
      dq, analytics, errorMsg, mrrChartRef, rfmChartRef,
      mrr, cohorts, rfmSegments, zipper, trackedCols, ablation,
      dqPassed, totalChecks, passedCount, revDiff,
      fmt1, fmtM, fmtDelta, heatStyle
    }
  }
}
</script>

<style scoped>
.dw-page { display: flex; flex-direction: column; gap: 14px; padding: 16px 20px 28px; min-width: 0; }
.dw-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 14px; flex-wrap: wrap; }
.dw-title { margin: 0; font-size: 19px; font-weight: 600; color: #fafafa; letter-spacing: -0.02em; }
.dw-sub { margin: 4px 0 0; font-size: 12px; color: #71717a; }
.dw-head-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.dw-pill { display: inline-flex; align-items: center; gap: 6px; height: 28px; padding: 0 11px; border-radius: 999px; border: 1px solid rgba(255,255,255,0.08); background: #111114; color: #d4d4d8; font-size: 11.5px; white-space: nowrap; }
.dw-dot { width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0; }
.dot-teal { background: #34d399; }
.dot-sky { background: #60a5fa; }
.dot-amber { background: #f59e0b; }
.dot-rose { background: #f87171; }
.dot-lav { background: #a78bfa; }

.dw-err { padding: 10px 14px; border-radius: 8px; background: rgba(248,113,113,0.1); border: 1px solid rgba(248,113,113,0.25); color: #f87171; font-size: 12px; }

.dw-kpi-grid { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 12px; }
.dw-kpi { background: #111114; border: 1px solid rgba(255,255,255,0.07); border-radius: 11px; padding: 14px 16px; min-width: 0; }
.dw-kpi-top { display: flex; align-items: center; justify-content: space-between; font-size: 11.5px; color: #71717a; margin-bottom: 8px; }
.dw-kpi-val { font-family: 'JetBrains Mono', monospace; font-size: 22px; font-weight: 600; color: #fafafa; font-variant-numeric: tabular-nums; }
.dw-kpi-val small { font-size: 11px; font-weight: 400; color: #71717a; margin-left: 4px; }

.dw-two-col { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 14px; }
.dw-card { background: #111114; border: 1px solid rgba(255,255,255,0.07); border-radius: 12px; padding: 16px 18px; min-width: 0; }
.dw-card-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 12px; }
.dw-card-head h3 { margin: 0; font-size: 13.5px; font-weight: 600; color: #fafafa; }
.dw-card-sub { font-size: 11px; color: #71717a; white-space: nowrap; }
.dw-chart { width: 100%; height: 248px; }

.ablation-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.ab-box { background: #09090b; border: 1px solid rgba(255,255,255,0.06); border-radius: 9px; padding: 11px 12px; display: flex; flex-direction: column; gap: 4px; }
.ab-label { font-size: 11px; color: #71717a; }
.ab-val { font-size: 18px; color: #fafafa; font-weight: 600; }
.ab-sub { font-size: 10.5px; color: #a1a1aa; }
.txt-teal { color: #34d399; }
.txt-amber { color: #f59e0b; }

.dw-note { margin: 12px 0 10px; font-size: 11.5px; line-height: 1.5; color: #a1a1aa; background: rgba(245,158,11,0.06); border: 1px solid rgba(245,158,11,0.18); border-radius: 8px; padding: 9px 11px; }
.scd-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.06); font-size: 11.5px; flex-wrap: wrap; }
.scd-key { color: #71717a; }
.scd-val { color: #d4d4d8; }

.table-wrap { width: 100%; overflow-x: auto; }
.obs-table { width: 100%; border-collapse: collapse; font-size: 12px; }
.obs-table th { text-align: left; padding: 7px 9px; color: #71717a; font-weight: 500; font-size: 11px; border-bottom: 1px solid rgba(255,255,255,0.09); white-space: nowrap; }
.obs-table td { padding: 7px 9px; border-bottom: 1px solid rgba(255,255,255,0.05); color: #d4d4d8; white-space: nowrap; }
.cohort-table td { text-align: right; }
.cohort-table td:first-child { text-align: left; }
.dq-key { font-size: 11px; white-space: nowrap; }
.dq-desc { white-space: normal !important; line-height: 1.4; }
.num { text-align: right !important; }
.mono { font-family: 'JetBrains Mono', monospace; font-variant-numeric: tabular-nums; }
.muted { color: #71717a !important; }
.bold { font-weight: 600; color: #fafafa !important; }
.tag { display: inline-flex; padding: 2px 7px; border-radius: 5px; font-family: 'JetBrains Mono', monospace; font-size: 10.5px; font-weight: 600; }
.tag-teal { background: rgba(52,211,153,0.14); color: #34d399; }
.tag-rose { background: rgba(248,113,113,0.14); color: #f87171; }

@media (max-width: 1180px) { .dw-kpi-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 920px) { .dw-two-col { grid-template-columns: minmax(0, 1fr); } }
@media (max-width: 640px) { .dw-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } .ablation-grid { grid-template-columns: minmax(0, 1fr); } }
</style>
