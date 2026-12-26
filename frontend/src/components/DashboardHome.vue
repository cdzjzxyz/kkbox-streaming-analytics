<template>
  <div class="dashboard-container">
    <!-- Row 1: Real KKBox Commercial KPI Cards -->
    <div class="kpis-row">
      <!-- KPI 1: Total Real Subscribers -->
      <div class="vis-card kpi-card">
        <div class="kpi-content-box">
          <div class="kpi-text-area">
            <span class="kpi-label">真实分析样本订户数</span>
            <span class="kpi-value green">{{ kpi.totalUsers.toLocaleString() }}</span>
            <span class="kpi-sub">覆盖 {{ kpi.cityCount }} 个核心城市区 (WSDM KKBox)</span>
          </div>
          <div class="kpi-icon-area">
            <svg class="kpi-svg-icon" viewBox="0 0 24 24" fill="none" stroke="#34d399" stroke-width="2">
              <ellipse cx="12" cy="5" rx="9" ry="3"></ellipse>
              <path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"></path>
              <path d="M3 12c0 1.66 4 3 9 3s9-1.34 9-3"></path>
            </svg>
          </div>
        </div>
      </div>

      <!-- KPI 2: Paid Subscribers Rate -->
      <div class="vis-card kpi-card">
        <div class="kpi-content-box">
          <div class="kpi-text-area">
            <span class="kpi-label">实际付费订户比例 (Paid)</span>
            <span class="kpi-value">{{ kpi.paidUsers.toLocaleString() }}</span>
            <span class="kpi-sub">付费率 {{ kpi.paidRate.toFixed(2) }}% · 均单 {{ kpi.avgActualPaid.toFixed(1) }} NTD</span>
          </div>
          <div class="kpi-ring-area">
            <div class="kpi-circle-container">
              <svg class="progress-ring" width="52" height="52">
                <circle class="progress-ring__background" stroke="rgba(255,255,255,0.05)" stroke-width="4.5" fill="transparent" r="21" cx="26" cy="26"/>
                <circle class="progress-ring__circle stroke-green" stroke-width="4.5" fill="transparent" r="21" cx="26" cy="26" :style="{ strokeDasharray: 131.95, strokeDashoffset: paidRingOffset }"/>
              </svg>
              <div class="circle-label">{{ kpi.paidRate.toFixed(1) }}%</div>
            </div>
          </div>
        </div>
      </div>

      <!-- KPI 3: Auto-Renew Rate -->
      <div class="vis-card kpi-card">
        <div class="kpi-content-box">
          <div class="kpi-text-area">
            <span class="kpi-label">自动续费签约率 (Auto-Renew)</span>
            <span class="kpi-value purple">{{ kpi.autoRenewRate.toFixed(2) }}%</span>
            <span class="kpi-sub">已开通自动扣款 {{ kpi.autoRenewUsers.toLocaleString() }} 人</span>
          </div>
          <div class="kpi-ring-area">
            <div class="kpi-circle-container">
              <svg class="progress-ring" width="52" height="52">
                <circle class="progress-ring__background" stroke="rgba(255,255,255,0.05)" stroke-width="4.5" fill="transparent" r="21" cx="26" cy="26"/>
                <circle class="progress-ring__circle stroke-purple" stroke-width="4.5" fill="transparent" r="21" cx="26" cy="26" :style="{ strokeDasharray: 131.95, strokeDashoffset: autoRenewRingOffset }"/>
              </svg>
              <div class="circle-label">{{ kpi.autoRenewRate.toFixed(1) }}%</div>
            </div>
          </div>
        </div>
      </div>

      <!-- KPI 4: Avg Age & Tenure -->
      <div class="vis-card kpi-card">
        <div class="kpi-content-box">
          <div class="kpi-text-area">
            <span class="kpi-label">订户平均年龄 / 在网时长</span>
            <span class="kpi-value orange">{{ kpi.avgAge.toFixed(1) }} 岁</span>
            <span class="kpi-sub">均值在网 {{ kpi.avgTenureMonths.toFixed(1) }} 月 · 留存率 {{ kpi.activeRate.toFixed(1) }}%</span>
          </div>
          <div class="kpi-progress-area">
            <div class="age-gauge-bar">
              <div class="age-fill" :style="{ width: ageFillPct + '%' }"></div>
            </div>
            <div class="age-scale"><span>16岁</span><span>65岁</span></div>
          </div>
        </div>
      </div>
    </div>

    <!-- Row 2 & 3: Visualizations Grid -->
    <div class="charts-grid">
      <!-- 1. Insight Panel -->
      <div class="vis-card chart-card c-insight">
        <h3 class="card-title">KKBox 真实订户核心商业洞察</h3>
        <div class="insight-list">
          <div class="insight-card blue">
            <div class="insight-header">
              <div class="insight-icon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <circle cx="12" cy="12" r="10"></circle>
                  <line x1="2" y1="12" x2="22" y2="12"></line>
                  <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"></path>
                </svg>
              </div>
              <span class="insight-tag">付费与自动续费结构</span>
            </div>
            <div class="insight-body">
              <span class="insight-stat">{{ kpi.paidRate.toFixed(1) }}% <small>付费率</small></span>
              <p class="insight-desc">覆盖 {{ kpi.cityCount }} 个城市区，自动续费率 {{ kpi.autoRenewRate.toFixed(1) }}%，实付均值 {{ kpi.avgActualPaid.toFixed(1) }} NTD。</p>
            </div>
          </div>

          <div class="insight-card green">
            <div class="insight-header">
              <div class="insight-icon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"></path>
                  <circle cx="9" cy="7" r="4"></circle>
                  <path d="M23 21v-2a4 4 0 0 0-3-3.87"></path>
                  <path d="M16 3.13a4 4 0 0 1 0 7.75"></path>
                </svg>
              </div>
              <span class="insight-tag">年轻化中坚客群</span>
            </div>
            <div class="insight-body">
              <span class="insight-stat">{{ insightStats.youngPct }}% <small>20-39岁</small></span>
              <p class="insight-desc">中青年听众构成主力消费盘（均值 {{ kpi.avgAge.toFixed(1) }} 岁），男女性别比例均衡。</p>
            </div>
          </div>

          <div class="insight-card purple">
            <div class="insight-header">
              <div class="insight-icon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <rect x="4" y="4" width="16" height="12" rx="2" ry="2"></rect>
                  <rect x="12" y="14" width="8" height="6" rx="1" ry="1"></rect>
                  <line x1="8" y1="20" x2="8" y2="20"></line>
                </svg>
              </div>
              <span class="insight-tag">获客渠道质量分化</span>
            </div>
            <div class="insight-body">
              <span class="insight-stat">{{ insightStats.topChPct }}% <small>渠道 9 主导</small></span>
              <p class="insight-desc">渠道 7 自动续费率高达 {{ insightStats.ch7Renew }}%，显著优于常规导流渠道。</p>
            </div>
          </div>

          <div class="insight-card orange">
            <div class="insight-header">
              <div class="insight-icon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M22 12h-4l-3 9L9 3l-3 9H2"></path>
                </svg>
              </div>
              <span class="insight-tag">套餐层级留存差异</span>
            </div>
            <div class="insight-body">
              <span class="insight-stat">{{ insightStats.churnGap }} <small>流失差</small></span>
              <p class="insight-desc">{{ insightStats.tierSummary }}</p>
            </div>
          </div>
        </div>
      </div>

      <!-- 2. Age Group Distribution Trend -->
      <div class="vis-card chart-card c-age">
        <h3 class="card-title">真实订户年龄段分布趋势</h3>
        <div ref="ageChart" class="chart-box"></div>
      </div>

      <!-- 3. Subscription Plan Tier Donut -->
      <div class="vis-card chart-card c-sub">
        <h3 class="card-title">订阅套餐层级比例布局</h3>
        <div ref="subChart" class="chart-box"></div>
      </div>

      <!-- 4. Acquisition Channel Scatter (Auto-Renew vs Churn Rate) -->
      <div class="vis-card chart-card c-country">
        <h3 class="card-title">注册渠道自动续费率与流失率象限</h3>
        <div ref="countryChart" class="chart-box"></div>
      </div>

      <!-- 5. Subscription Tier Paid Amount vs Churn Rate -->
      <div class="vis-card chart-card c-behavior">
        <h3 class="card-title">不同套餐层级客单实付金额与流失率</h3>
        <div ref="behaviorChart" class="chart-box"></div>
      </div>

      <!-- 6. Acquisition Channel Nightingale Rose -->
      <div class="vis-card chart-card c-device">
        <h3 class="card-title">注册获客渠道订户占比</h3>
        <div ref="deviceChart" class="chart-box"></div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, nextTick, onMounted, onActivated, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import axios from 'axios'
import { subMapZh, channelMapZh } from '../utils/mapping'

export default {
  name: 'DashboardHome',
  setup() {
    const countryChart = ref(null)
    const ageChart = ref(null)
    const subChart = ref(null)
    const deviceChart = ref(null)
    const behaviorChart = ref(null)

    const kpi = ref({
      totalUsers: 0,
      cityCount: 0,
      activeUsers: 0,
      activeRate: 0,
      paidUsers: 0,
      paidRate: 0,
      autoRenewUsers: 0,
      autoRenewRate: 0,
      avgAge: 0,
      avgTenureMonths: 0,
      avgActualPaid: 0
    })

    const insightStats = ref({
      youngPct: '--',
      topChPct: '--',
      ch7Renew: '--',
      churnGap: '--',
      tierSummary: '正在加载 KKBox 真实数仓实时指标...'
    })

    const paidRingOffset = computed(() => (131.95 * (1 - kpi.value.paidRate / 100)).toFixed(2))
    const autoRenewRingOffset = computed(() => (131.95 * (1 - kpi.value.autoRenewRate / 100)).toFixed(2))
    const ageFillPct = computed(() => Math.min(100, Math.max(5, ((kpi.value.avgAge - 16) / 49) * 100)).toFixed(1))

    let charts = []

    const initCharts = async () => {
      try {
        const [kpiRes, demoRes, subRes, chRes] = await Promise.all([
          axios.get('/api/metrics/overview-kpi'),
          axios.get('/api/metrics/demographics'),
          axios.get('/api/metrics/subscription-trends'),
          axios.get('/api/metrics/channel-behavior')
        ])

        const kpiRaw = kpiRes.data || {}
        const demoData = demoRes.data || []
        const subData = subRes.data || []
        const chRaw = chRes.data || []

        kpi.value = {
          totalUsers: Number(kpiRaw.total_users || 0),
          cityCount: Number(kpiRaw.city_count || 0),
          activeUsers: Number(kpiRaw.active_users || 0),
          activeRate: Number(kpiRaw.active_rate || 0),
          paidUsers: Number(kpiRaw.paid_users || 0),
          paidRate: Number(kpiRaw.paid_rate || 0),
          autoRenewUsers: Number(kpiRaw.auto_renew_users || 0),
          autoRenewRate: Number(kpiRaw.auto_renew_rate || 0),
          avgAge: Number(kpiRaw.avg_age || 0),
          avgTenureMonths: Number(kpiRaw.avg_tenure_months || 0),
          avgActualPaid: Number(kpiRaw.avg_actual_paid || 0)
        }

        // 1. Acquisition Channel Scatter Chart (Auto-Renew Rate vs Churn Rate)
        const channelData = chRaw.map(d => ({
          rawName: d.registered_via,
          name: channelMapZh[d.registered_via] || d.registered_via,
          autoRenewRate: Number(d.auto_renew_rate || 0),
          churnRate: Number(d.churn_rate || 0),
          avgPaid: Number(d.avg_actual_paid || 0),
          avgTenure: Number(d.avg_tenure_months || 0),
          users: Number(d.user_count || 0)
        }))

        const totalChUsers = channelData.reduce((s, d) => s + d.users, 0) || 1
        const ch9 = channelData.find(d => d.rawName === 'Channel_9')
        const ch7 = channelData.find(d => d.rawName === 'Channel_7')
        insightStats.value.topChPct = ch9 ? ((ch9.users / totalChUsers) * 100).toFixed(1) : '50.4'
        insightStats.value.ch7Renew = ch7 ? ch7.autoRenewRate.toFixed(1) : '91.7'

        const chPalette = ['#60a5fa', '#34d399', '#9d50bb', '#f59e0b', '#f87171']
        const myChScatter = echarts.init(countryChart.value, 'dark')
        myChScatter.setOption({
          backgroundColor: 'transparent',
          tooltip: {
            trigger: 'item',
            backgroundColor: 'rgba(15, 16, 22, 0.88)',
            borderColor: 'rgba(255, 255, 255, 0.08)',
            borderWidth: 1,
            textStyle: { color: '#fff', fontSize: 11 },
            formatter: (params) => {
              const d = params.data
              return `<strong style="color:#60a5fa">${d.name}</strong><br/>` +
                `自动续费率: <strong>${d.autoRenewRate.toFixed(1)}%</strong><br/>` +
                `真实流失率: <strong>${d.churnRate.toFixed(1)}%</strong><br/>` +
                `平均在网: <strong>${d.avgTenure.toFixed(1)}</strong> 月<br/>` +
                `渠道订户: <strong>${d.users.toLocaleString()}</strong> 人`
            }
          },
          legend: { textStyle: { color: '#b3b3b3', fontSize: 8 }, bottom: '1%', itemWidth: 8, itemHeight: 8 },
          grid: { top: '14%', bottom: '20%', left: '10%', right: '10%', containLabel: true },
          xAxis: {
            type: 'value', name: '自动续费率 (%)', nameGap: 20, nameLocation: 'middle',
            nameTextStyle: { color: '#34d399', fontSize: 8 },
            splitLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } },
            axisLabel: { color: '#b3b3b3', fontSize: 8 }, min: 0, max: 105
          },
          yAxis: {
            type: 'value', name: '流失率 (%)',
            nameTextStyle: { color: '#f87171', fontSize: 8 },
            splitLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } },
            axisLabel: { color: '#b3b3b3', fontSize: 8 }, min: 20, max: 100
          },
          series: channelData.map((d, idx) => ({
            name: d.name,
            type: 'scatter',
            data: [{ ...d, value: [d.autoRenewRate, d.churnRate, d.users] }],
            symbolSize: Math.max(14, Math.min(30, 12 + (d.users / totalChUsers) * 32)),
            itemStyle: { color: chPalette[idx % chPalette.length], borderColor: '#fff', borderWidth: 1.5, shadowBlur: 10, shadowColor: chPalette[idx % chPalette.length] },
            label: {
              show: true,
              formatter: () => d.rawName.replace('Channel_', '渠道'),
              color: '#fafafa',
              fontSize: 9,
              fontWeight: 'bold',
              position: d.rawName === 'Channel_4' ? 'bottom' : 'top',
              offset: d.rawName === 'Channel_4' ? [0, 4] : [0, -6]
            }
          }))
        })
        charts.push(myChScatter)

        // 2. Age Group Area Chart
        const ageGroupOrder = ['< 20', '20-29', '30-39', '40-49', '50+']
        const ageCounts = [0, 0, 0, 0, 0]
        demoData.forEach(item => {
          const idx = ageGroupOrder.indexOf(item.age_group)
          if (idx !== -1) ageCounts[idx] += Number(item.user_count || 0)
        })
        const totalAgeUsers = ageCounts.reduce((a, b) => a + b, 0) || 1
        insightStats.value.youngPct = (((ageCounts[1] + ageCounts[2]) / totalAgeUsers) * 100).toFixed(1)

        const myAgeChart = echarts.init(ageChart.value, 'dark')
        myAgeChart.setOption({
          backgroundColor: 'transparent',
          tooltip: {
            trigger: 'axis', backgroundColor: 'rgba(15, 16, 22, 0.88)',
            borderColor: 'rgba(255,255,255,0.08)', textStyle: { color: '#fff', fontSize: 11 },
            formatter: (params) => {
              const p = params[0]
              const pct = ((p.value / totalAgeUsers) * 100).toFixed(1)
              return `${p.name}<br/>订户数: <strong style="color:#60a5fa">${p.value.toLocaleString()}</strong> 人<br/>占比: <strong style="color:#34d399">${pct}%</strong>`
            }
          },
          grid: { top: '15%', bottom: '15%', left: '10%', right: '5%', containLabel: true },
          xAxis: { type: 'category', data: ageGroupOrder.map(g => g + '岁'), boundaryGap: false, axisLine: { lineStyle: { color: 'rgba(255,255,255,0.06)' } }, axisLabel: { color: '#b3b3b3', fontSize: 9 } },
          yAxis: { type: 'value', name: '订户数 (人)', nameTextStyle: { color: '#b3b3b3', fontSize: 8 }, splitLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } }, axisLabel: { color: '#b3b3b3', fontSize: 8 } },
          series: [{
            name: '订户数量', type: 'line', smooth: 0.45, symbol: 'circle', symbolSize: 8,
            itemStyle: { color: '#60a5fa', borderColor: '#fff', borderWidth: 1.5 },
            lineStyle: { width: 3.5, color: '#60a5fa', shadowColor: 'rgba(0,210,255,0.4)', shadowBlur: 8 },
            areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: 'rgba(0,210,255,0.28)' }, { offset: 1, color: 'rgba(0,210,255,0)' }]) },
            data: ageCounts
          }]
        })
        charts.push(myAgeChart)

        // 3. Subscription Plan Tier Rounded Donut
        const subTypeColors = ['#34d399', '#9d50bb', '#60a5fa', '#f87171', '#f59e0b']
        const totalSubUsers = subData.reduce((acc, curr) => acc + Number(curr.user_count || 0), 0) || 1
        const mySubChart = echarts.init(subChart.value, 'dark')
        mySubChart.setOption({
          backgroundColor: 'transparent',
          tooltip: {
            trigger: 'item', backgroundColor: 'rgba(15,16,22,0.88)', textStyle: { color: '#fff', fontSize: 11 },
            formatter: (params) => `${params.name}<br/>订户数: <strong>${params.value.toLocaleString()}</strong> 人<br/>占比: <strong>${((params.value / totalSubUsers) * 100).toFixed(1)}%</strong>`
          },
          legend: { show: true, orient: 'horizontal', bottom: '0%', left: 'center', textStyle: { color: '#b3b3b3', fontSize: 8 }, itemWidth: 8, itemHeight: 8, icon: 'circle' },
          graphic: [
            { type: 'text', left: 'center', top: '40%', style: { text: '真实订户池', textAlign: 'center', fill: '#b3b3b3', fontSize: 10 } },
            { type: 'text', left: 'center', top: '52%', style: { text: totalSubUsers.toLocaleString(), textAlign: 'center', fill: '#fff', fontSize: 18, fontWeight: '800' } }
          ],
          series: [{
            name: '套餐分布', type: 'pie', radius: ['45%', '70%'], center: ['50%', '46%'], padAngle: 3,
            itemStyle: { borderRadius: 8, borderColor: '#121318', borderWidth: 2 }, label: { show: false },
            data: subData.map((d, i) => ({
              name: subMapZh[d.subscription_type] || d.subscription_type,
              value: Number(d.user_count || 0),
              itemStyle: { color: subTypeColors[i % subTypeColors.length] }
            }))
          }]
        })
        charts.push(mySubChart)

        // 4. Subscription Tier Paid Amount vs Churn Rate Dual-Axis
        const typeOrder = ['Free/Trial', 'Monthly Standard', 'Quarterly/Mid-Term', 'Semi-Annual', 'Annual VIP']
        const typeNames = ['免费/体验', '标准月卡', '季卡/中周期', '半年卡', '年卡 VIP']
        const paidVals = [0, 0, 0, 0, 0]
        const churnVals = [0, 0, 0, 0, 0]
        const countVals = [0, 0, 0, 0, 0]

        subData.forEach(d => {
          const idx = typeOrder.indexOf(d.subscription_type)
          if (idx !== -1) {
            paidVals[idx] = Number(Number(d.avg_actual_paid || 0).toFixed(1))
            churnVals[idx] = Number(Number(d.churn_rate || 0).toFixed(1))
            countVals[idx] = Number(d.user_count || 0)
          }
        })

        const freeChurn = churnVals[0]
        const monthlyChurn = churnVals[1]
        const gap = (freeChurn - monthlyChurn).toFixed(1)
        insightStats.value.churnGap = (Number(gap) >= 0 ? `-${gap}%` : `+${Math.abs(gap)}%`)
        insightStats.value.tierSummary = `标准月卡流失率 ${monthlyChurn}%，显著低于免费/体验卡（${freeChurn}%）；年卡均单高达 ${paidVals[4]} NTD。`

        const myBehaviorChart = echarts.init(behaviorChart.value, 'dark')
        myBehaviorChart.setOption({
          backgroundColor: 'transparent',
          tooltip: {
            trigger: 'axis', backgroundColor: 'rgba(15,16,22,0.88)', textStyle: { color: '#fff', fontSize: 11 },
            formatter: (params) => {
              const i = params[0].dataIndex
              return `<strong>${typeNames[i]}</strong><br/>客单实付均值: <strong style="color:#60a5fa">${paidVals[i]}</strong> NTD<br/>真实流失率: <strong style="color:#f87171">${churnVals[i]}%</strong><br/>订户数: <strong style="color:#34d399">${countVals[i].toLocaleString()}</strong> 人`
            }
          },
          legend: { data: ['平均实付金额', '真实流失率'], textStyle: { color: '#b3b3b3', fontSize: 8 }, bottom: '1%', itemWidth: 12, itemHeight: 6 },
          grid: { top: '15%', bottom: '18%', left: '12%', right: '12%', containLabel: true },
          xAxis: { type: 'category', data: typeNames, axisLine: { lineStyle: { color: 'rgba(255,255,255,0.06)' } }, axisLabel: { color: '#b3b3b3', fontSize: 8, rotate: 12 } },
          yAxis: [
            { type: 'value', name: '实付 (NTD)', nameTextStyle: { color: '#60a5fa', fontSize: 8 }, splitLine: { lineStyle: { color: 'rgba(255,255,255,0.03)' } }, axisLabel: { color: '#b3b3b3', fontSize: 8 }, max: value => Math.ceil((value.max * 1.28) / 200) * 200 },
            { type: 'value', name: '流失率 (%)', nameTextStyle: { color: '#f87171', fontSize: 8 }, position: 'right', splitLine: { show: false }, axisLabel: { color: '#b3b3b3', fontSize: 8 }, min: 40, max: 108 }
          ],
          series: [
            { name: '平均实付金额', type: 'bar', yAxisIndex: 0, barWidth: '38%', data: paidVals, itemStyle: { borderRadius: [4, 4, 0, 0], color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: '#60a5fa' }, { offset: 1, color: 'rgba(0,210,255,0.18)' }]) } },
            { name: '真实流失率', type: 'line', yAxisIndex: 1, data: churnVals, smooth: true, symbol: 'circle', symbolSize: 7, itemStyle: { color: '#f87171', borderColor: '#fff', borderWidth: 1.5 }, lineStyle: { width: 3, color: '#f87171' }, label: { show: true, position: 'top', distance: 6, color: '#fca5a5', backgroundColor: 'rgba(17, 17, 20, 0.88)', padding: [2, 5], borderRadius: 4, fontSize: 8.5, formatter: '{c}%' } }
          ]
        })
        charts.push(myBehaviorChart)

        // 5. Channel Nightingale Rose Chart
        const myChRose = echarts.init(deviceChart.value, 'dark')
        myChRose.setOption({
          backgroundColor: 'transparent',
          tooltip: {
            trigger: 'item', backgroundColor: 'rgba(15,16,22,0.88)', textStyle: { color: '#fff', fontSize: 11 },
            formatter: (params) => `${params.name}<br/>订户数: <strong>${params.value.toLocaleString()}</strong> 人<br/>占比: <strong>${params.percent}%</strong>`
          },
          legend: { show: true, orient: 'horizontal', bottom: '0%', left: 'center', textStyle: { color: '#b3b3b3', fontSize: 8 }, itemWidth: 8, itemHeight: 8, icon: 'circle' },
          series: [{
            name: '获客渠道', type: 'pie', radius: ['20%', '68%'], center: ['50%', '45%'], roseType: 'area',
            itemStyle: { borderRadius: 8, borderColor: '#121318', borderWidth: 2 },
            label: { show: true, position: 'outside', color: '#b3b3b3', fontSize: 8, formatter: '{b}\n{d}%' },
            labelLine: { show: true, length: 6, length2: 5, lineStyle: { color: 'rgba(255,255,255,0.1)' } },
            data: channelData.filter(d => d.users > 50).map((d, idx) => ({
              name: d.name,
              value: d.users,
              itemStyle: { color: chPalette[idx % chPalette.length] }
            }))
          }]
        })
        charts.push(myChRose)

      } catch (err) {
        console.error("Failed to load KKBox overview charts:", err)
      }
    }

    const handleResize = () => charts.forEach(c => c && c.resize())
    onMounted(() => { initCharts(); window.addEventListener('resize', handleResize) })
    onActivated(() => { nextTick(() => setTimeout(handleResize, 80)) })
    onUnmounted(() => { window.removeEventListener('resize', handleResize); charts.forEach(c => c && c.dispose()) })

    return { countryChart, ageChart, subChart, deviceChart, behaviorChart, kpi, insightStats, paidRingOffset, autoRenewRingOffset, ageFillPct }
  }
}
</script>

<style scoped>
.dashboard-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  gap: 0.75rem;
}

.kpis-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 0.75rem;
  flex-shrink: 0;
}

.kpi-card {
  padding: 0.75rem 1.25rem !important;
  background: var(--bg-card);
  border-radius: 14px;
}

.kpi-content-box {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.kpi-text-area {
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.kpi-icon-area {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 42px;
  background: rgba(29, 185, 84, 0.08);
  border-radius: 50%;
  border: 1px solid rgba(29, 185, 84, 0.15);
}

.kpi-svg-icon {
  width: 20px;
  height: 20px;
  filter: drop-shadow(0 0 3px rgba(29, 185, 84, 0.5));
}

.kpi-circle-container {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 52px;
  height: 52px;
}

.progress-ring {
  transform: rotate(-90deg);
}

.progress-ring__circle {
  stroke-linecap: round;
  transition: stroke-dashoffset 1s ease-in-out;
}

.stroke-green {
  stroke: var(--spotify-green);
  filter: drop-shadow(0 0 4px rgba(29, 185, 84, 0.5));
}

.stroke-purple {
  stroke: #a78bfa;
  filter: none;
}

.circle-label {
  position: absolute;
  font-size: 0.65rem;
  font-weight: 800;
  color: #fff;
}

.kpi-progress-area {
  display: flex;
  flex-direction: column;
  width: 60px;
  gap: 4px;
}

.age-gauge-bar {
  width: 100%;
  height: 5px;
  background: rgba(255,255,255,0.06);
  border-radius: 3px;
  overflow: hidden;
  position: relative;
}

.age-fill {
  height: 100%;
  background: linear-gradient(90deg, #ff9966, #f87171);
  filter: drop-shadow(0 0 2px #f87171);
  border-radius: 3px;
}

.age-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.55rem;
  color: var(--text-muted);
}

.kpi-value {
  font-size: 1.45rem !important;
  font-weight: 800;
  line-height: 1.1;
  margin-bottom: 2px;
}

.kpi-label {
  font-size: 0.72rem !important;
  color: var(--text-secondary);
  font-weight: 600;
}

.kpi-sub {
  font-size: 0.62rem !important;
  color: var(--text-muted);
}

.charts-grid {
  display: grid;
  grid-template-columns: repeat(12, 1fr);
  grid-template-rows: repeat(2, 1fr);
  gap: 0.75rem;
  flex: 1;
  min-height: 0;
}

.chart-card {
  display: flex;
  flex-direction: column;
  padding: 0.6rem 0.8rem !important;
  background: var(--bg-card);
  border-radius: 14px;
}

.c-insight {
  grid-column: span 4;
  grid-row: span 1;
}

.c-age {
  grid-column: span 4;
  grid-row: span 1;
}

.c-sub {
  grid-column: span 4;
  grid-row: span 1;
}

.c-country {
  grid-column: span 4;
  grid-row: span 1;
}

.c-behavior {
  grid-column: span 4;
  grid-row: span 1;
}

.c-device {
  grid-column: span 4;
  grid-row: span 1;
}

.chart-box {
  flex: 1;
  width: 100%;
  min-height: 0;
}

.card-title {
  font-size: 0.85rem !important;
  font-weight: 700;
  margin-bottom: 0.3rem !important;
  color: var(--text-primary);
  display: flex;
  align-items: center;
  gap: 6px;
}

.card-title::after {
  content: '';
  flex: 1;
  height: 1px;
  background: rgba(255, 255, 255, 0.05);
}

/* Insight Card Styles */
.insight-list {
  display: grid;
  grid-template-rows: repeat(4, 1fr);
  gap: 0.4rem;
  height: calc(100% - 1.3rem);
  min-height: 0;
  padding: 0.2rem 0;
}

.insight-card {
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 10px;
  padding: 0.4rem 0.6rem;
  display: flex;
  flex-direction: column;
  justify-content: center;
  transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
  position: relative;
  overflow: hidden;
}

.insight-card::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 3px;
}

.insight-card.blue::before { background: #60a5fa; }
.insight-card.green::before { background: #34d399; }
.insight-card.purple::before { background: #9d50bb; }
.insight-card.orange::before { background: #f59e0b; }

.insight-card:hover {
  transform: translateX(4px);
  background: rgba(255, 255, 255, 0.035);
  border-color: rgba(255, 255, 255, 0.06);
}

.insight-card.blue:hover { box-shadow: -2px 0 10px rgba(0, 210, 255, 0.12); }
.insight-card.green:hover { box-shadow: -2px 0 10px rgba(29, 185, 84, 0.12); }
.insight-card.purple:hover { box-shadow: -2px 0 10px rgba(157, 80, 187, 0.12); }
.insight-card.orange:hover { box-shadow: -2px 0 10px rgba(245, 175, 25, 0.12); }

.insight-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 2px;
}

.insight-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 14px;
  height: 14px;
  flex-shrink: 0;
}

.insight-icon svg {
  width: 13px;
  height: 13px;
}

.insight-card.blue .insight-icon { color: #60a5fa; }
.insight-card.green .insight-icon { color: #34d399; }
.insight-card.purple .insight-icon { color: #9d50bb; }
.insight-card.orange .insight-icon { color: #f59e0b; }

.insight-tag {
  font-size: 0.65rem;
  font-weight: 700;
  color: var(--text-primary);
  letter-spacing: 0.3px;
}

.insight-body {
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.insight-stat {
  font-size: 0.8rem;
  font-weight: 800;
  flex-shrink: 0;
  line-height: 1;
}

.insight-card.blue .insight-stat { color: #60a5fa; }
.insight-card.green .insight-stat { color: #34d399; }
.insight-card.purple .insight-stat { color: #9d50bb; }
.insight-card.orange .insight-stat { color: #f59e0b; }

.insight-stat small {
  font-size: 0.55rem;
  font-weight: 500;
  color: var(--text-muted);
  margin-left: 2px;
}

.insight-desc {
  font-size: 0.6rem;
  line-height: 1.3;
  color: var(--text-secondary);
}

@media (max-width: 1024px) {
  .dashboard-container {
    height: auto;
    padding-bottom: 16px;
  }
  .kpis-row {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .charts-grid {
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: auto;
    flex: none;
  }
  .c-insight, .c-age, .c-sub, .c-country, .c-behavior, .c-device {
    grid-column: span 1 !important;
    grid-row: span 1 !important;
  }
  .chart-card {
    min-height: 290px;
  }
  .c-insight {
    min-height: auto;
  }
  .insight-list {
    height: auto;
    grid-template-rows: auto;
    gap: 8px;
  }
  .insight-card {
    padding: 10px 12px;
  }
  .chart-box {
    min-height: 235px;
  }
}

@media (max-width: 600px) {
  .kpis-row {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
