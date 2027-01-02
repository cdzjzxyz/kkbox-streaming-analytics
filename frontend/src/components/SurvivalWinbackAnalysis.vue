<template>
  <div class="sw-container">
    <!-- Row 1: 4 Real Survival & Win-Back KPI Cards -->
    <div class="sw-kpis-row">
      <div class="vis-card sw-kpi-card">
        <div class="sw-kpi-top">
          <span class="sw-kpi-label">KM 中位生存期 (自动续费 vs 手动)</span>
          <span class="sw-kpi-pill green">{{ kmLiftRatio }}× 留存倍差</span>
        </div>
        <div class="sw-kpi-main">
          <span class="sw-kpi-val green">{{ kmAutoOn.median_days || '--' }}<small>天</small></span>
          <span class="sw-kpi-vs">vs 手动 {{ kmAutoOff.median_days || '--' }} 天</span>
        </div>
        <div class="sw-kpi-sub">全平台中位留存 {{ kmAll.median_days || '--' }} 天 · 基于 50,000 真实右删失样本</div>
      </div>

      <div class="vis-card sw-kpi-card">
        <div class="sw-kpi-top">
          <span class="sw-kpi-label">KM 30 / 180 / 365 天真实留存</span>
          <span class="sw-kpi-pill blue">自动续费 1年 {{ fmt1(kmAutoOn.d365) }}%</span>
        </div>
        <div class="sw-kpi-main">
          <span class="sw-kpi-val blue">{{ fmt1(kmAll.d30) }}%</span>
          <span class="sw-kpi-slash">/</span>
          <span class="sw-kpi-val cyan">{{ fmt1(kmAll.d180) }}%</span>
          <span class="sw-kpi-slash">/</span>
          <span class="sw-kpi-val purple">{{ fmt1(kmAll.d365) }}%</span>
        </div>
        <div class="sw-kpi-sub">手动续费 365 天仅 {{ fmt1(kmAutoOff.d365) }}% · 730 天差 {{ km730Gap }}pp</div>
      </div>

      <div class="vis-card sw-kpi-card">
        <div class="sw-kpi-top">
          <span class="sw-kpi-label">被动断续占总流失比例</span>
          <span class="sw-kpi-pill orange">is_cancel 归因</span>
        </div>
        <div class="sw-kpi-main">
          <span class="sw-kpi-val orange">{{ fmt2(cancelAttr.passive_total_share_of_churn) }}%</span>
          <span class="sw-kpi-vs">主动退订仅 {{ (cancelAttr.voluntary_cancel_churn || 0).toLocaleString() }} 人</span>
        </div>
        <div class="sw-kpi-sub">被动断续 {{ passiveTotalCount.toLocaleString() }} 人 · 主动取消转化流失率 {{ fmt1(cancelAttr.cancel_churn_rate) }}%</div>
      </div>

      <div class="vis-card sw-kpi-card">
        <div class="sw-kpi-top">
          <span class="sw-kpi-label">31–90 天黄金召回窗占比</span>
          <span class="sw-kpi-pill purple">中位断档 {{ winback.median_gap_days || '--' }} 天</span>
        </div>
        <div class="sw-kpi-main">
          <span class="sw-kpi-val purple">{{ fmt1(winback.golden_90d_share) }}%</span>
          <span class="sw-kpi-vs">回流均单 {{ fmt1(winback.avg_winback_paid) }} NTD</span>
        </div>
        <div class="sw-kpi-sub">含断档回流 {{ (winback.winback_with_gap_users || 0).toLocaleString() }} 人 · 历史多周期复购 {{ (winback.repeat_returner_users || 0).toLocaleString() }} 人</div>
      </div>
    </div>

    <!-- Row 2 & 3: Main Bento Grid -->
    <div class="sw-main-grid">
      <!-- Panel 1 (Top Left): Kaplan-Meier Survival Curve -->
      <div class="vis-card sw-panel sw-km-panel">
        <div class="sw-panel-head">
          <div>
            <h3 class="card-title">Kaplan-Meier 真实生存留存衰减曲线 (Survival Analysis)</h3>
            <p class="sw-sub">基于 Elasticsearch 精确逐日 Product-Limit 估计 · 标注 30/90/180/365 天关键留存节点</p>
          </div>
          <div class="sw-toggle-group">
            <button :class="['sw-toggle-btn', { active: kmMode === 'auto' }]" @click="switchKmMode('auto')">按自动续费分组</button>
            <button :class="['sw-toggle-btn', { active: kmMode === 'plan' }]" @click="switchKmMode('plan')">按套餐层级分组</button>
          </div>
        </div>
        <div ref="kmChartRef" class="sw-chart-box"></div>
        <div class="sw-milestone-bar">
          <div class="ms-item" v-for="m in milestoneRows" :key="m.label">
            <span class="ms-dot" :style="{ background: m.color }"></span>
            <span class="ms-name">{{ m.label }}</span>
            <span class="ms-val">30d <b>{{ fmt1(m.d30) }}%</b></span>
            <span class="ms-val">365d <b>{{ fmt1(m.d365) }}%</b></span>
            <span class="ms-med">中位{{ m.median }}d</span>
          </div>
        </div>
      </div>

      <!-- Panel 2 (Top Right): Voluntary Cancel vs Passive Churn Attribution -->
      <div class="vis-card sw-panel sw-attr-panel">
        <div class="sw-panel-head">
          <div>
            <h3 class="card-title">主动退订 vs 被动断续 · 流失归因拆解</h3>
            <p class="sw-sub">联合剖析 is_cancel × is_auto_renew × is_churn（共 {{ (cancelAttr.total_churn || 0).toLocaleString() }} 名流失订户）</p>
          </div>
        </div>
        <div class="sw-attr-body">
          <div ref="attrChartRef" class="sw-attr-chart"></div>
          <div class="sw-attr-legend">
            <div class="attr-row orange">
              <div class="attr-head">
                <span class="attr-title">手动到期被动断续</span>
                <span class="attr-pct">{{ fmt1(cancelAttr.passive_manual_share_of_churn) }}%</span>
              </div>
              <div class="attr-meta">{{ (cancelAttr.passive_manual_churn || 0).toLocaleString() }} 人 · 未主动退订、到期未续费</div>
            </div>
            <div class="attr-row purple">
              <div class="attr-head">
                <span class="attr-title">自动扣款异常/断续</span>
                <span class="attr-pct">{{ fmt1(cancelAttr.passive_auto_share_of_churn) }}%</span>
              </div>
              <div class="attr-meta">{{ (cancelAttr.passive_auto_churn || 0).toLocaleString() }} 人 · 自动续费扣款失败或卡过期</div>
            </div>
            <div class="attr-row red">
              <div class="attr-head">
                <span class="attr-title">主动点击退订流失</span>
                <span class="attr-pct">{{ fmt2(cancelAttr.voluntary_share_of_churn) }}%</span>
              </div>
              <div class="attr-meta">{{ (cancelAttr.voluntary_cancel_churn || 0).toLocaleString() }} 人（另有 {{ cancelAttr.voluntary_cancel_pending || 0 }} 人取消待到期）</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Panel 3 (Bottom Left): Win-Back Golden Recall Window -->
      <div class="vis-card sw-panel sw-wb-panel">
        <div class="sw-panel-head">
          <div>
            <h3 class="card-title">沉默回流黄金召回窗口 (Win-Back Window)</h3>
            <p class="sw-sub">统计 days_between_subs &gt; 30 天真实回流样本 · 断档越短客单价与留存越高</p>
          </div>
          <div class="sw-toggle-group">
            <button :class="['sw-toggle-btn', { active: wbLineMetric === 'paid' }]" @click="switchWbMetric('paid')">叠加回流均单 (NTD)</button>
            <button :class="['sw-toggle-btn', { active: wbLineMetric === 'surv' }]" @click="switchWbMetric('surv')">叠加回流存续 (天)</button>
          </div>
        </div>
        <div ref="winbackChartRef" class="sw-chart-box"></div>
      </div>

      <!-- Panel 4 (Bottom Right): Repeat Churners + Actionable Lifecycle Playbook -->
      <div class="vis-card sw-panel sw-repeat-panel">
        <div class="sw-panel-head">
          <div>
            <h3 class="card-title">多周期反复回流分布与精细化运营策略</h3>
            <p class="sw-sub">基于 n_prev_churns &gt; 0（{{ (winback.repeat_returner_users || 0).toLocaleString() }} 人，占全盘 {{ fmt1(winback.repeat_returner_rate) }}%）</p>
          </div>
        </div>
        <div class="sw-repeat-body">
          <div ref="repeatChartRef" class="sw-repeat-chart"></div>
          <div class="sw-playbook">
            <div class="pb-card green">
              <span class="pb-tag">防被动断续</span>
              <p>98.7% 流失属非主动退订：在套餐到期前 7 天推送一键签约自动扣款立减，并对自动续费扣款失败提供 72h 宽限重试，目标将中位留存由 77 天推向 413 天。</p>
            </div>
            <div class="pb-card blue">
              <span class="pb-tag">31–90天黄金窗</span>
              <p>流失后 31–45 天召回订户均单高达 205.3 NTD（365天+沉睡户的 4.1 倍），建议将 70% 召回补贴预算前置投放在流失后第 31–90 天窗口。</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, nextTick, onMounted, onActivated, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import axios from 'axios'

export default {
  name: 'SurvivalWinbackAnalysis',
  setup() {
    const kmChartRef = ref(null)
    const attrChartRef = ref(null)
    const winbackChartRef = ref(null)
    const repeatChartRef = ref(null)

    const rawData = ref(null)
    const kmMode = ref('auto')
    const wbLineMetric = ref('paid')

    let kmChart = null
    let attrChart = null
    let winbackChart = null
    let repeatChart = null

    const kmAll = computed(() => rawData.value?.kaplan_meier?.all || {})
    const kmAutoOn = computed(() => rawData.value?.kaplan_meier?.auto_renew_on || {})
    const kmAutoOff = computed(() => rawData.value?.kaplan_meier?.auto_renew_off || {})
    const cancelAttr = computed(() => rawData.value?.cancel_attribution || {})
    const winback = computed(() => rawData.value?.winback || {})

    const kmLiftRatio = computed(() => {
      const on = Number(kmAutoOn.value.median_days || 0)
      const off = Number(kmAutoOff.value.median_days || 0)
      return off > 0 ? (on / off).toFixed(1) : '--'
    })

    const km730Gap = computed(() => {
      const on = Number(kmAutoOn.value.d730 || 0)
      const off = Number(kmAutoOff.value.d730 || 0)
      return (on - off).toFixed(1)
    })

    const passiveTotalCount = computed(() =>
      Number(cancelAttr.value.passive_manual_churn || 0) + Number(cancelAttr.value.passive_auto_churn || 0)
    )

    const milestoneRows = computed(() => {
      if (!rawData.value?.kaplan_meier) return []
      if (kmMode.value === 'auto') {
        return [
          { label: '自动续费', color: '#34d399', d30: kmAutoOn.value.d30, d180: kmAutoOn.value.d180, d365: kmAutoOn.value.d365, median: kmAutoOn.value.median_days },
          { label: '全平台', color: '#60a5fa', d30: kmAll.value.d30, d180: kmAll.value.d180, d365: kmAll.value.d365, median: kmAll.value.median_days },
          { label: '手动续费', color: '#f87171', d30: kmAutoOff.value.d30, d180: kmAutoOff.value.d180, d365: kmAutoOff.value.d365, median: kmAutoOff.value.median_days }
        ]
      }
      const bp = rawData.value.kaplan_meier.by_plan || {}
      const annual = bp['Annual VIP'] || {}
      const monthly = bp['Monthly Standard'] || {}
      const trial = bp['Free/Trial'] || {}
      return [
        { label: '年卡 VIP', color: '#f59e0b', d30: annual.d30, d180: annual.d180, d365: annual.d365, median: annual.median_days },
        { label: '标准月卡', color: '#34d399', d30: monthly.d30, d180: monthly.d180, d365: monthly.d365, median: monthly.median_days },
        { label: '免费/体验卡', color: '#f87171', d30: trial.d30, d180: trial.d180, d365: trial.d365, median: trial.median_days }
      ]
    })

    const fmt1 = (v) => (v == null || Number.isNaN(Number(v))) ? '--' : Number(v).toFixed(1)
    const fmt2 = (v) => (v == null || Number.isNaN(Number(v))) ? '--' : Number(v).toFixed(2)

    const renderKmChart = () => {
      if (!kmChartRef.value || !rawData.value?.kaplan_meier) return
      if (!kmChart) kmChart = echarts.init(kmChartRef.value, 'dark')

      const gridDays = rawData.value.grid_days || []
      const km = rawData.value.kaplan_meier
      let seriesList = []

      if (kmMode.value === 'auto') {
        seriesList = [
          {
            name: '自动续费组',
            type: 'line',
            step: 'end',
            showSymbol: false,
            data: (km.auto_renew_on?.curve || []).map((v, i) => [gridDays[i], v]),
            lineStyle: { color: '#34d399', width: 2.6 },
            itemStyle: { color: '#34d399' },
            areaStyle: {
              color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: 'rgba(29, 185, 84, 0.22)' },
                { offset: 1, color: 'rgba(29, 185, 84, 0.01)' }
              ])
            },
            markLine: {
              silent: true,
              symbol: 'none',
              lineStyle: { color: 'rgba(255,255,255,0.16)', type: 'dashed', width: 1 },
              label: { color: '#999', fontSize: 9, position: 'insideEndTop' },
              data: [
                { yAxis: 50, name: '50%中位线', label: { formatter: '50% 中位留存线', position: 'insideEndTop' } },
                { xAxis: 30, label: { formatter: '30天', position: 'insideEndBottom', offset: [0, -8] } },
                { xAxis: 90, label: { formatter: '90天', position: 'insideEndBottom', offset: [0, -8] } },
                { xAxis: 180, label: { formatter: '180天', position: 'insideEndBottom', offset: [0, -8] } },
                { xAxis: 365, label: { formatter: '365天', position: 'insideEndBottom', offset: [0, -8] } }
              ]
            }
          },
          {
            name: '全平台基线',
            type: 'line',
            step: 'end',
            showSymbol: false,
            data: (km.all?.curve || []).map((v, i) => [gridDays[i], v]),
            lineStyle: { color: '#60a5fa', width: 2, type: 'dashed' },
            itemStyle: { color: '#60a5fa' }
          },
          {
            name: '手动续费组',
            type: 'line',
            step: 'end',
            showSymbol: false,
            data: (km.auto_renew_off?.curve || []).map((v, i) => [gridDays[i], v]),
            lineStyle: { color: '#f87171', width: 2.4 },
            itemStyle: { color: '#f87171' },
            areaStyle: {
              color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: 'rgba(255, 94, 98, 0.14)' },
                { offset: 1, color: 'rgba(255, 94, 98, 0.01)' }
              ])
            }
          }
        ]
      } else {
        const bp = km.by_plan || {}
        seriesList = [
          {
            name: '年卡 VIP',
            type: 'line',
            step: 'end',
            showSymbol: false,
            data: (bp['Annual VIP']?.curve || []).map((v, i) => [gridDays[i], v]),
            lineStyle: { color: '#f59e0b', width: 2.5 },
            itemStyle: { color: '#f59e0b' },
            markLine: {
              silent: true,
              symbol: 'none',
              lineStyle: { color: 'rgba(255,255,255,0.16)', type: 'dashed', width: 1 },
              label: { color: '#999', fontSize: 9, position: 'insideEndTop' },
              data: [
                { yAxis: 50, label: { formatter: '50% 中位线' } },
                { xAxis: 30, label: { formatter: '30天' } },
                { xAxis: 180, label: { formatter: '180天' } },
                { xAxis: 365, label: { formatter: '365天' } }
              ]
            }
          },
          {
            name: '标准月卡',
            type: 'line',
            step: 'end',
            showSymbol: false,
            data: (bp['Monthly Standard']?.curve || []).map((v, i) => [gridDays[i], v]),
            lineStyle: { color: '#34d399', width: 2.4 },
            itemStyle: { color: '#34d399' }
          },
          {
            name: '免费/体验卡',
            type: 'line',
            step: 'end',
            showSymbol: false,
            data: (bp['Free/Trial']?.curve || []).map((v, i) => [gridDays[i], v]),
            lineStyle: { color: '#f87171', width: 2.4 },
            itemStyle: { color: '#f87171' }
          }
        ]
      }

      kmChart.setOption({
        backgroundColor: 'transparent',
        tooltip: {
          trigger: 'axis',
          backgroundColor: 'rgba(15, 16, 22, 0.92)',
          borderColor: 'rgba(255,255,255,0.08)',
          textStyle: { color: '#fff', fontSize: 11 },
          formatter: (params) => {
            if (!params || !params.length) return ''
            const day = params[0].value[0]
            let html = `<strong style="color:#60a5fa">第 ${day} 天 Kaplan-Meier 留存率</strong><br/>`
            params.forEach(p => {
              html += `${p.marker} ${p.seriesName}: <strong>${Number(p.value[1]).toFixed(2)}%</strong><br/>`
            })
            return html
          }
        },
        legend: {
          top: 0,
          right: 8,
          textStyle: { color: '#b3b3b3', fontSize: 10 },
          itemWidth: 14,
          itemHeight: 8
        },
        grid: { top: 28, bottom: 26, left: 42, right: 18 },
        xAxis: {
          type: 'value',
          min: 0,
          max: 820,
          interval: 120,
          name: '存续天数',
          nameGap: 18,
          nameLocation: 'middle',
          nameTextStyle: { color: '#888', fontSize: 9 },
          axisLabel: { color: '#b3b3b3', fontSize: 9, formatter: '{value}天' },
          splitLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } }
        },
        yAxis: {
          type: 'value',
          min: 0,
          max: 100,
          axisLabel: { color: '#b3b3b3', fontSize: 9, formatter: '{value}%' },
          splitLine: { lineStyle: { color: 'rgba(255,255,255,0.05)' } }
        },
        series: seriesList
      }, true)
    }

    const renderAttrChart = () => {
      if (!attrChartRef.value || !rawData.value?.cancel_attribution) return
      if (!attrChart) attrChart = echarts.init(attrChartRef.value, 'dark')

      const a = rawData.value.cancel_attribution
      attrChart.setOption({
        backgroundColor: 'transparent',
        tooltip: {
          trigger: 'item',
          backgroundColor: 'rgba(15, 16, 22, 0.92)',
          textStyle: { color: '#fff', fontSize: 11 },
          formatter: (p) => `<strong>${p.name}</strong><br/>人数: <strong>${p.value.toLocaleString()}</strong> 人<br/>占总流失: <strong>${p.percent}%</strong>`
        },
        title: {
          text: `${(a.total_churn || 0).toLocaleString()}`,
          subtext: '总流失订户',
          left: 'center',
          top: '40%',
          textStyle: { color: '#fff', fontSize: 16, fontWeight: 800 },
          subtextStyle: { color: '#888', fontSize: 10 }
        },
        series: [{
          name: '流失归因',
          type: 'pie',
          radius: ['56%', '80%'],
          center: ['50%', '50%'],
          avoidLabelOverlap: true,
          itemStyle: { borderRadius: 5, borderColor: '#111114', borderWidth: 2 },
          label: { show: false },
          data: [
            { value: a.passive_manual_churn || 0, name: '手动到期被动断续', itemStyle: { color: '#f59e0b' } },
            { value: a.passive_auto_churn || 0, name: '自动扣款异常/断续', itemStyle: { color: '#9d50bb' } },
            { value: a.voluntary_cancel_churn || 0, name: '主动点击退订流失', itemStyle: { color: '#f87171' } }
          ]
        }]
      }, true)
    }

    const renderWinbackChart = () => {
      if (!winbackChartRef.value || !rawData.value?.winback?.windows) return
      if (!winbackChart) winbackChart = echarts.init(winbackChartRef.value, 'dark')

      const windows = rawData.value.winback.windows
      const labels = windows.map(w => w.window)
      const counts = windows.map(w => Number(w.user_count || 0))
      const isPaid = wbLineMetric.value === 'paid'
      const lineVals = windows.map(w => isPaid ? Number(w.avg_actual_paid || 0) : Number(w.avg_survival_days || 0))
      const lineName = isPaid ? '回流均单 (NTD)' : '回流后留存 (天)'
      const lineColor = isPaid ? '#f59e0b' : '#60a5fa'

      winbackChart.setOption({
        backgroundColor: 'transparent',
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'shadow' },
          backgroundColor: 'rgba(15, 16, 22, 0.92)',
          textStyle: { color: '#fff', fontSize: 11 },
          formatter: (params) => {
            if (!params || !params.length) return ''
            const idx = params[0].dataIndex
            const w = windows[idx]
            return `<strong style="color:#34d399">断档窗口：${w.window}</strong><br/>` +
              `回流人数: <strong>${Number(w.user_count).toLocaleString()}</strong> 人 (${w.share_pct}%)<br/>` +
              `回流均单实付: <strong style="color:#f59e0b">${w.avg_actual_paid} NTD</strong><br/>` +
              `回流后均留存: <strong style="color:#60a5fa">${w.avg_survival_days} 天</strong><br/>` +
              `回流自动续费率: <strong>${w.auto_renew_rate}%</strong>`
          }
        },
        legend: {
          top: 0,
          left: 'center',
          textStyle: { color: '#b3b3b3', fontSize: 10 },
          itemWidth: 12,
          itemHeight: 8
        },
        grid: { top: 44, bottom: 24, left: 42, right: 44 },
        xAxis: {
          type: 'category',
          data: labels,
          axisLabel: { color: '#c8c8c8', fontSize: 9 },
          axisLine: { lineStyle: { color: 'rgba(255,255,255,0.08)' } }
        },
        yAxis: [
          {
            type: 'value',
            name: '人数',
            nameTextStyle: { color: '#34d399', fontSize: 9 },
            axisLabel: { color: '#b3b3b3', fontSize: 9 },
            splitLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } }
          },
          {
            type: 'value',
            name: isPaid ? 'NTD' : '天',
            nameTextStyle: { color: lineColor, fontSize: 9 },
            axisLabel: { color: '#b3b3b3', fontSize: 9 },
            splitLine: { show: false }
          }
        ],
        series: [
          {
            name: '回流订户数',
            type: 'bar',
            barWidth: '46%',
            data: counts.map((v, idx) => ({
              value: v,
              itemStyle: {
                borderRadius: [5, 5, 0, 0],
                color: idx < 3
                  ? new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: '#34d399' }, { offset: 1, color: 'rgba(29,185,84,0.22)' }])
                  : new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: '#5c6bc0' }, { offset: 1, color: 'rgba(92,107,192,0.2)' }])
              }
            })),
            markArea: {
              silent: true,
              itemStyle: { color: 'rgba(29, 185, 84, 0.06)' },
              label: { show: true, position: 'top', offset: [0, -4], color: '#34d399', fontSize: 9, fontWeight: 'bold' },
              data: [[{ name: '31-90天 黄金召回窗 (51.7%)', xAxis: '31-45天' }, { xAxis: '61-90天' }]]
            }
          },
          {
            name: lineName,
            type: 'line',
            yAxisIndex: 1,
            smooth: true,
            symbol: 'circle',
            symbolSize: 7,
            data: lineVals,
            lineStyle: { color: lineColor, width: 2.4 },
            itemStyle: { color: lineColor, borderColor: '#fff', borderWidth: 1.5 },
            label: { show: true, position: 'top', color: lineColor, fontSize: 9, fontWeight: 'bold', formatter: p => Number(p.value).toFixed(0) }
          }
        ]
      }, true)
    }

    const renderRepeatChart = () => {
      if (!repeatChartRef.value || !rawData.value?.winback?.repeat_distribution) return
      if (!repeatChart) repeatChart = echarts.init(repeatChartRef.value, 'dark')

      const rawDist = rawData.value.winback.repeat_distribution
      let cnt1 = 0, cnt2 = 0, cnt3 = 0, cnt4Plus = 0
      rawDist.forEach(item => {
        const k = Number(item.prev_churns || 0)
        const c = Number(item.user_count || 0)
        if (k === 1) cnt1 += c
        else if (k === 2) cnt2 += c
        else if (k === 3) cnt3 += c
        else if (k >= 4) cnt4Plus += c
      })
      const items = [
        { name: '1 次历史回流', value: cnt1, color: '#34d399' },
        { name: '2 次历史回流', value: cnt2, color: '#60a5fa' },
        { name: '3 次历史回流', value: cnt3, color: '#9d50bb' },
        { name: '4 次及以上回流', value: cnt4Plus, color: '#f59e0b' }
      ]

      repeatChart.setOption({
        backgroundColor: 'transparent',
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'shadow' },
          backgroundColor: 'rgba(15, 16, 22, 0.92)',
          textStyle: { color: '#fff', fontSize: 11 }
        },
        grid: { top: 6, bottom: 8, left: 6, right: 54, containLabel: true },
        xAxis: { type: 'value', show: false },
        yAxis: {
          type: 'category',
          inverse: true,
          data: items.map(x => x.name),
          axisLine: { show: false },
          axisTick: { show: false },
          axisLabel: { color: '#c8c8c8', fontSize: 10 }
        },
        series: [{
          type: 'bar',
          barWidth: 12,
          data: items.map(x => ({
            value: x.value,
            itemStyle: { color: x.color, borderRadius: [0, 6, 6, 0] }
          })),
          label: {
            show: true,
            position: 'right',
            color: '#fff',
            fontSize: 10,
            fontWeight: 'bold',
            formatter: p => `${Number(p.value).toLocaleString()} 人`
          }
        }]
      }, true)
    }

    const switchKmMode = (mode) => {
      kmMode.value = mode
      nextTick(() => renderKmChart())
    }

    const switchWbMetric = (metric) => {
      wbLineMetric.value = metric
      nextTick(() => renderWinbackChart())
    }

    const handleResize = () => {
      ;[kmChart, attrChart, winbackChart, repeatChart].forEach(c => c && c.resize())
    }

    const loadData = async () => {
      try {
        const res = await axios.get('/api/metrics/survival-winback')
        rawData.value = res.data || {}
        await nextTick()
        renderKmChart()
        renderAttrChart()
        renderWinbackChart()
        renderRepeatChart()
      } catch (err) {
        console.error('Failed to load survival & win-back metrics:', err)
      }
    }

    onMounted(() => {
      loadData()
      window.addEventListener('resize', handleResize)
    })

    onActivated(() => {
      nextTick(() => setTimeout(handleResize, 80))
    })

    onUnmounted(() => {
      window.removeEventListener('resize', handleResize)
      ;[kmChart, attrChart, winbackChart, repeatChart].forEach(c => c && c.dispose())
    })

    return {
      kmChartRef, attrChartRef, winbackChartRef, repeatChartRef,
      kmMode, wbLineMetric, kmAll, kmAutoOn, kmAutoOff, cancelAttr, winback,
      kmLiftRatio, km730Gap, passiveTotalCount, milestoneRows,
      fmt1, fmt2, switchKmMode, switchWbMetric
    }
  }
}
</script>

<style scoped>
.sw-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  gap: 0.65rem;
  overflow: hidden;
}

.sw-kpis-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 0.65rem;
  flex-shrink: 0;
}

.sw-kpi-card {
  padding: 0.65rem 1rem !important;
  display: flex;
  flex-direction: column;
  gap: 4px;
  border-radius: 12px;
}

.sw-kpi-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 6px;
}

.sw-kpi-label {
  font-size: 0.72rem;
  color: #b3b3b3;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sw-kpi-pill {
  font-size: 0.64rem;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 12px;
  white-space: nowrap;
}
.sw-kpi-pill.green { background: rgba(29, 185, 84, 0.16); color: #34d399; }
.sw-kpi-pill.blue { background: rgba(0, 210, 255, 0.15); color: #60a5fa; }
.sw-kpi-pill.orange { background: rgba(245, 175, 25, 0.16); color: #f59e0b; }
.sw-kpi-pill.purple { background: rgba(157, 80, 187, 0.18); color: #c77dff; }

.sw-kpi-main {
  display: flex;
  align-items: baseline;
  gap: 6px;
}

.sw-kpi-val {
  font-size: 1.38rem;
  font-weight: 800;
  line-height: 1.1;
  color: #fff;
}
.sw-kpi-val small { font-size: 0.72rem; font-weight: 600; margin-left: 2px; opacity: 0.85; }
.sw-kpi-val.green { color: #34d399; }
.sw-kpi-val.blue { color: #60a5fa; }
.sw-kpi-val.cyan { color: #4dd0e1; }
.sw-kpi-val.purple { color: #c77dff; }
.sw-kpi-val.orange { color: #f59e0b; }
.sw-kpi-slash { color: #555; font-size: 0.95rem; font-weight: 700; }
.sw-kpi-vs { font-size: 0.72rem; color: #9a9a9a; font-weight: 600; }
.sw-kpi-sub { font-size: 0.66rem; color: #7a7a7a; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* Main Bento Grid */
.sw-main-grid {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 1.35fr 1fr;
  grid-template-rows: 1.12fr 1fr;
  gap: 0.65rem;
}

.sw-panel {
  padding: 0.75rem 1rem !important;
  border-radius: 12px;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}

.sw-panel-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 8px;
  flex-shrink: 0;
  margin-bottom: 4px;
}

.sw-panel-head .card-title {
  margin: 0;
  font-size: 0.88rem;
}

.sw-sub {
  margin: 2px 0 0;
  font-size: 0.68rem;
  color: #777;
}

.sw-toggle-group {
  display: flex;
  gap: 4px;
  flex-shrink: 0;
}

.sw-toggle-btn {
  padding: 3px 10px;
  border-radius: 16px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: #222;
  color: #aaa;
  font-size: 0.68rem;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.2s;
}
.sw-toggle-btn:hover { color: #fff; background: #2d2d2d; }
.sw-toggle-btn.active {
  background: #34d399;
  border-color: #34d399;
  color: #000;
}

.sw-chart-box {
  flex: 1;
  min-height: 0;
  width: 100%;
}

/* KM Milestone Strip */
.sw-milestone-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  flex-shrink: 0;
  margin-top: 4px;
  padding-top: 6px;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
}

.ms-item {
  flex: 1 1 200px;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px;
  padding: 4px 8px;
  background: rgba(255, 255, 255, 0.03);
  border-radius: 8px;
  font-size: 0.64rem;
  color: #b3b3b3;
  white-space: nowrap;
}
.ms-dot { width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0; }
.ms-name { color: #fff; font-weight: 700; }
.ms-val b { color: #e5e5e5; }
.ms-med { margin-left: auto; color: #34d399; font-weight: 700; }

/* Attribution Panel */
.sw-attr-body {
  flex: 1;
  min-height: 0;
  display: flex;
  align-items: center;
  gap: 10px;
}

.sw-attr-chart {
  width: 44%;
  height: 100%;
  min-height: 0;
}

.sw-attr-legend {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 0;
}

.attr-row {
  padding: 8px 10px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.03);
  border-left: 3px solid transparent;
}
.attr-row.orange { border-left-color: #f59e0b; }
.attr-row.purple { border-left-color: #9d50bb; }
.attr-row.red { border-left-color: #f87171; }

.attr-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.attr-title { font-size: 0.76rem; font-weight: 700; color: #fff; }
.attr-pct { font-size: 0.82rem; font-weight: 800; color: #fff; }
.attr-row.orange .attr-pct { color: #f59e0b; }
.attr-row.purple .attr-pct { color: #c77dff; }
.attr-row.red .attr-pct { color: #f87171; }
.attr-meta { font-size: 0.66rem; color: #8c8c8c; margin-top: 2px; }

/* Repeat & Playbook Panel */
.sw-repeat-body {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.sw-repeat-chart {
  flex: 1.1;
  min-height: 0;
  width: 100%;
}

.sw-playbook {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  flex-shrink: 0;
}

.pb-card {
  padding: 7px 9px;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.05);
}
.pb-card.green { border-color: rgba(29, 185, 84, 0.22); background: rgba(29, 185, 84, 0.05); }
.pb-card.blue { border-color: rgba(0, 210, 255, 0.22); background: rgba(0, 210, 255, 0.05); }
.pb-tag {
  display: inline-block;
  font-size: 0.64rem;
  font-weight: 800;
  padding: 1px 6px;
  border-radius: 8px;
  margin-bottom: 3px;
}
.pb-card.green .pb-tag { background: rgba(29, 185, 84, 0.2); color: #34d399; }
.pb-card.blue .pb-tag { background: rgba(0, 210, 255, 0.2); color: #60a5fa; }
.pb-card p {
  margin: 0;
  font-size: 0.65rem;
  line-height: 1.38;
  color: #b8b8b8;
}
</style>
