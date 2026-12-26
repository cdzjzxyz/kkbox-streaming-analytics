<template>
  <div class="pref-analysis-container">
    <!-- LEFT PANEL: Commercial Subscription Analyzer & Top Cities -->
    <div class="left-panel-player">
      <div class="player-card">
        <div class="player-glow"></div>
        <div class="player-header">
          <span class="player-title">KKBOX REAL REVENUE &amp; TENURE ANALYZER</span>
          <div class="visualizer-bars">
            <span class="bar bar-1"></span>
            <span class="bar bar-2"></span>
            <span class="bar bar-3"></span>
            <span class="bar bar-4"></span>
            <span class="bar bar-5"></span>
          </div>
        </div>

        <div class="player-album">
          <div class="album-disc">
            <img src="/spotify-logo.svg" class="spotify-logo-rotate" alt="Streaming Disc" />
          </div>
        </div>

        <div class="player-info">
          <h2 class="track-name">WSDM KKBox 真实订户画像</h2>
          <p class="artist-name">数据源：{{ overview.totalUsers.toLocaleString() }} 名清洗真实商业订户</p>
        </div>

        <div class="player-metric progress-section">
          <div class="metric-header">
            <span>订户平均在网时长</span>
            <span class="metric-val">{{ overview.avgTenureMonths.toFixed(1) }} 个月</span>
          </div>
          <div class="player-progress-bar">
            <div class="progress-fill green" :style="{ width: tenureProgressPct + '%' }"></div>
          </div>
          <div class="progress-time"><span>0月</span><span>{{ overview.maxTenureMonths.toFixed(0) }}月 (Max)</span></div>
        </div>

        <div class="player-metric skips-section">
          <div class="skips-display">
            <div class="skips-btn-group">
              <span class="skips-count" style="color:#60a5fa;">{{ overview.avgActualPaid.toFixed(1) }} <small>NTD</small></span>
            </div>
            <span class="skips-label">客单实付金额均值</span>
          </div>
        </div>

        <div class="player-metric rating-section">
          <span class="rating-label">平均订阅存续周期</span>
          <div class="rating-content">
            <span class="rating-num" style="color:#f59e0b;">{{ overview.avgSurvivalDays.toFixed(0) }} <small>天 (均值周期 {{ overview.avgPlanDays.toFixed(0) }}天)</small></span>
          </div>
        </div>
      </div>

      <!-- Top 5 Core City Regions Ranking -->
      <div class="genre-rankings-panel">
        <h3 class="panel-subtitle">核心城市区订户规模与客单价排行 (Top 5)</h3>
        <div class="genre-list">
          <div class="genre-row" v-for="(cityItem, index) in citiesData" :key="index">
            <div class="rank-badge" :class="'rank-' + (index + 1)">{{ index + 1 }}</div>
            <div class="genre-details">
              <div class="genre-main">
                <span class="genre-icon"></span>
                <span class="genre-name-text">{{ cityItem.name }}</span>
              </div>
              <span class="genre-listener-count">{{ cityItem.count.toLocaleString() }} 订户 · 续费 {{ cityItem.autoRenew }}%</span>
            </div>
            <div class="genre-bar-container">
              <div class="genre-bar-wrapper-styled">
                <div class="genre-bar-fill" :style="{ width: cityItem.pct + '%', background: `linear-gradient(90deg, ${cityItem.color} 30%, ${cityItem.color}dd 100%)` }"></div>
              </div>
            </div>
            <div class="rating-capsule-wrapper">
              <div class="rating-capsule" :style="{ borderColor: cityItem.color + '40' }">
                <span class="rating-val-text">¥{{ cityItem.avgPaid }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- RIGHT PANEL: Pricing/Discount Tiers & Tenure-Payment Nebula -->
    <div class="right-panel-analytics">
      <div class="feature-demand-card">
        <div class="card-header-styled">
          <h3 class="card-title-neon">真实付费价格档位与优惠折扣分布分析</h3>
          <div class="mini-insights">
            <span class="insight-pill green">149 NTD 月卡为核心基本盘</span>
            <span class="insight-pill blue">年卡/半年卡贡献高客单值</span>
          </div>
        </div>
        <div ref="featureChart" class="feature-chart-box"></div>
      </div>

      <div class="scatter-nebula-card">
        <div class="card-header-styled">
          <h3 class="card-title-neon">在网时长与实付金额商业价值星云分布</h3>
          <p class="card-subtitle-small">ES 随机抽样：250 名真实 KKBox 订户生命周期散点</p>
        </div>
        <div class="scatter-layout-row">
          <div ref="scatterChart" class="scatter-chart-box"></div>
          <div class="scatter-insights-sidebar">
            <h4 class="sidebar-title">真实商业价值分区舱</h4>
            <div class="zone-cards-list">
              <div class="zone-card green">
                <div class="zone-card-header">
                  <span class="zone-name-tag"><span class="pulse-dot p-green"></span>高客单长周期预付区</span>
                  <span class="zone-pct-tag">{{ zonePcts.highArpu }}%</span>
                </div>
                <div class="zone-stats-row">
                  <span class="stat-badge">实付 &ge; 500 NTD</span>
                  <span class="stat-badge">半年/年卡VIP</span>
                </div>
                <p class="zone-description">一次性大额预付的高价值订阅群，单次客单价超全盘均值 5 倍，到期前 30 天续约关怀回报最高。</p>
              </div>

              <div class="zone-card blue">
                <div class="zone-card-header">
                  <span class="zone-name-tag"><span class="pulse-dot p-blue"></span>资深老客稳健在网区</span>
                  <span class="zone-pct-tag">{{ zonePcts.senior }}%</span>
                </div>
                <div class="zone-stats-row">
                  <span class="stat-badge">在网 &ge; 24 月</span>
                  <span class="stat-badge">月付主力</span>
                </div>
                <p class="zone-description">在网两年以上的中坚老用户，品牌粘性强，引导开启自动续费可大幅降低断缴风险。</p>
              </div>

              <div class="zone-card purple">
                <div class="zone-card-header">
                  <span class="zone-name-tag"><span class="pulse-dot p-purple"></span>新客体验与低价培育区</span>
                  <span class="zone-pct-tag">{{ zonePcts.early }}%</span>
                </div>
                <div class="zone-stats-row">
                  <span class="stat-badge">在网 &lt; 24 月</span>
                  <span class="stat-badge">低客单/免费</span>
                </div>
                <p class="zone-description">涵盖 0 元体验卡与新入网手动月付用户，流失率最高，需重点实施首充签约自动续费立减激励。</p>
              </div>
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
import { cityMapZh } from '../utils/mapping'

export default {
  name: 'PreferenceAnalysis',
  setup() {
    const scatterChart = ref(null)
    const featureChart = ref(null)
    const citiesData = ref([])
    const overview = ref({
      totalUsers: 0,
      avgTenureMonths: 0,
      maxTenureMonths: 155,
      avgActualPaid: 0,
      avgPlanDays: 0,
      avgSurvivalDays: 0
    })
    const zonePcts = ref({ highArpu: '0.0', senior: '0.0', early: '0.0' })

    const tenureProgressPct = computed(() => {
      if (!overview.value.maxTenureMonths) return 0
      return Math.min(100, (overview.value.avgTenureMonths / overview.value.maxTenureMonths) * 100).toFixed(1)
    })

    let charts = []

    const initCharts = async () => {
      try {
        const [kpiRes, cityRes, pricingRes] = await Promise.all([
          axios.get('/api/metrics/overview-kpi'),
          axios.get('/api/metrics/city-distribution'),
          axios.get('/api/metrics/payment-pricing')
        ])
        const kpiRaw = kpiRes.data || {}
        overview.value = {
          totalUsers: Number(kpiRaw.total_users || 0),
          avgTenureMonths: Number(kpiRaw.avg_tenure_months || 0),
          maxTenureMonths: Number(kpiRaw.max_tenure_months || 155),
          avgActualPaid: Number(kpiRaw.avg_actual_paid || 0),
          avgPlanDays: Number(kpiRaw.avg_plan_days || 0),
          avgSurvivalDays: Number(kpiRaw.avg_survival_days || 0)
        }

        const cityData = (cityRes.data || []).sort((a, b) => Number(b.user_count) - Number(a.user_count))
        const maxCount = Math.max(...cityData.map(d => Number(d.user_count || 1)), 1)
        const colors = ['#34d399', '#60a5fa', '#9d50bb', '#f87171', '#f59e0b']
        citiesData.value = cityData.slice(0, 5).map((d, i) => ({
          name: cityMapZh[d.city] || d.city,
          count: Number(d.user_count || 0),
          pct: Math.round((Number(d.user_count || 0) / maxCount) * 100),
          avgPaid: Number(d.avg_actual_paid || 0).toFixed(0),
          autoRenew: Number(d.auto_renew_rate || 0).toFixed(1),
          color: colors[i % colors.length]
        }))

        const pricingRaw = pricingRes.data || []
        const sortedPricing = pricingRaw
          .map(d => ({
            name: d.price_bucket,
            value: Number(d.user_count || 0),
            churnRate: Number(d.churn_rate || 0),
            type: d.bucket_type === 'discount_tier' ? '折扣促销分层' : '实付价格档位'
          }))
          .sort((a, b) => b.value - a.value)
          .slice(0, 8)

        const myFeatureChart = echarts.init(featureChart.value, 'dark')
        myFeatureChart.setOption({
          backgroundColor: 'transparent',
          tooltip: {
            trigger: 'axis', axisPointer: { type: 'shadow' },
            backgroundColor: 'rgba(15,16,22,0.88)', textStyle: { color: '#fff', fontSize: 11 },
            formatter: (params) => {
              const p = params[0]
              if (!p) return ''
              const item = sortedPricing[p.dataIndex]
              return `<strong>${item.name}</strong> (${item.type})<br/>订户数: <strong>${item.value.toLocaleString()}</strong> 人<br/>该档位真实流失率: <strong style="color:#f87171">${item.churnRate.toFixed(1)}%</strong>`
            }
          },
          legend: { data: ['实付价格档位', '折扣促销分层'], textStyle: { color: '#b3b3b3', fontSize: 8 }, bottom: '0%' },
          grid: { left: '3%', right: '11%', top: '8%', bottom: '15%', containLabel: true },
          xAxis: { type: 'value', name: '订户人数 (人)', nameTextStyle: { color: '#b3b3b3', fontSize: 8 }, splitLine: { lineStyle: { color: 'rgba(255,255,255,0.03)' } }, axisLabel: { color: '#b3b3b3', fontSize: 8 } },
          yAxis: { type: 'category', data: sortedPricing.map(x => x.name), inverse: true, axisLine: { lineStyle: { color: 'rgba(255,255,255,0.06)' } }, axisLabel: { color: '#b3b3b3', fontSize: 8 } },
          series: [
            { name: '实付价格档位', type: 'bar', data: [], itemStyle: { color: '#34d399' } },
            { name: '折扣促销分层', type: 'bar', data: [], itemStyle: { color: '#60a5fa' } },
            {
              name: '订户数', type: 'bar', barWidth: '55%',
              data: sortedPricing.map(f => ({
                value: f.value,
                itemStyle: {
                  borderRadius: [0, 4, 4, 0],
                  color: f.type === '实付价格档位'
                    ? new echarts.graphic.LinearGradient(0, 0, 1, 0, [{ offset: 0, color: 'rgba(29,185,84,0.18)' }, { offset: 1, color: '#34d399' }])
                    : new echarts.graphic.LinearGradient(0, 0, 1, 0, [{ offset: 0, color: 'rgba(0,210,255,0.18)' }, { offset: 1, color: '#60a5fa' }])
                }
              })),
              label: { show: true, position: 'right', color: '#fff', fontSize: 8, fontWeight: 'bold', formatter: '{c}' }
            }
          ]
        })
        charts.push(myFeatureChart)

        // Scatter Nebula: Tenure Months vs Actual Paid (from ES random-sample)
        let scatterPoints = []
        try {
          const sampleRes = await axios.get('/api/users/random-sample', { params: { size: 250 } })
          const list = sampleRes.data || []
          scatterPoints = list
            .filter(u => u.tenure_days != null && u.actual_amount_paid != null)
            .map(u => [Number((u.tenure_days / 30.4375).toFixed(1)), Number(u.actual_amount_paid), u.is_auto_renew])
        } catch (e) { console.error(e) }

        if (scatterPoints.length > 0) {
          let highArpu = 0, senior = 0, early = 0
          scatterPoints.forEach(([tm, paid]) => {
            if (paid >= 500) highArpu++
            else if (tm >= 24) senior++
            else early++
          })
          const n = scatterPoints.length
          const pH = parseFloat(((highArpu / n) * 100).toFixed(1))
          const pS = parseFloat(((senior / n) * 100).toFixed(1))
          zonePcts.value = { highArpu: pH.toFixed(1), senior: pS.toFixed(1), early: Math.max(0, 100 - pH - pS).toFixed(1) }
        }

        const myScatterChart = echarts.init(scatterChart.value, 'dark')
        myScatterChart.setOption({
          backgroundColor: 'transparent',
          tooltip: {
            trigger: 'item', backgroundColor: 'rgba(15,16,22,0.88)', textStyle: { color: '#fff', fontSize: 11 },
            formatter: (params) => `在网时长: <strong style="color:#60a5fa">${params.value[0]}</strong> 个月<br/>实付金额: <strong style="color:#34d399">${params.value[1]}</strong> NTD<br/>自动续费: <strong>${params.value[2] === 1 ? '已开启' : '未开启'}</strong>`
          },
          grid: { top: '14%', bottom: '20%', left: '10%', right: '8%', containLabel: true },
          xAxis: { type: 'value', name: '在网时长 (月)', nameLocation: 'middle', nameGap: 18, nameTextStyle: { color: '#60a5fa', fontSize: 8 }, splitLine: { show: false }, axisLabel: { color: '#b3b3b3', fontSize: 8 } },
          yAxis: { type: 'value', name: '实付金额 (NTD)', nameTextStyle: { color: '#34d399', fontSize: 8 }, splitLine: { lineStyle: { color: 'rgba(255,255,255,0.03)' } }, axisLabel: { color: '#b3b3b3', fontSize: 8 } },
          series: [{
            type: 'scatter', symbolSize: 6,
            data: scatterPoints.map(p => ({ value: p, itemStyle: { color: p[2] === 1 ? '#34d399' : '#9d50bb', opacity: 0.7 } }))
          }]
        })
        charts.push(myScatterChart)
      } catch (err) {
        console.error("Failed to load pricing charts:", err)
      }
    }

    const handleResize = () => charts.forEach(c => c && c.resize())
    onMounted(() => { initCharts(); window.addEventListener('resize', handleResize) })
    onActivated(() => { nextTick(() => setTimeout(handleResize, 80)) })
    onUnmounted(() => { window.removeEventListener('resize', handleResize); charts.forEach(c => c && c.dispose()) })

    return { scatterChart, featureChart, citiesData, overview, zonePcts, tenureProgressPct }
  }
}
</script>

<style scoped>
.pref-analysis-container {
  display: flex;
  height: 100%;
  gap: 0.75rem;
  overflow: hidden;
}

/* Left Panel */
.left-panel-player {
  width: 38%;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  height: 100%;
}

.player-card {
  background: linear-gradient(135deg, rgba(29, 185, 84, 0.08) 0%, rgba(20, 22, 32, 0.65) 100%);
  border: 1px solid rgba(29, 185, 84, 0.15);
  border-radius: 16px;
  padding: 1rem 1.25rem;
  display: flex;
  flex-direction: column;
  position: relative;
  overflow: hidden;
  box-shadow: 0 15px 35px rgba(0, 0, 0, 0.4);
}

.player-glow {
  position: absolute;
  top: -30%;
  left: -30%;
  width: 70%;
  height: 70%;
  background: radial-gradient(circle, rgba(29, 185, 84, 0.18) 0%, transparent 70%);
  filter: blur(30px);
  pointer-events: none;
}

.player-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  padding-bottom: 0.4rem;
}

.player-title {
  font-size: 0.65rem;
  font-weight: 700;
  color: var(--spotify-green);
  letter-spacing: 1px;
}

.visualizer-bars {
  display: flex;
  align-items: flex-end;
  gap: 2.5px;
  height: 14px;
}

.visualizer-bars .bar {
  width: 2.5px;
  background: var(--spotify-green);
  border-radius: 1px;
  animation: bounce 1.2s ease-in-out infinite alternate;
}

.bar-1 { animation-delay: 0.1s !important; }
.bar-2 { animation-delay: 0.4s !important; height: 10px; }
.bar-3 { animation-delay: 0.2s !important; height: 14px; }
.bar-4 { animation-delay: 0.6s !important; height: 8px; }
.bar-5 { animation-delay: 0.3s !important; height: 12px; }

@keyframes bounce {
  10% { height: 4px; }
  50% { height: 14px; }
  100% { height: 6px; }
}

.player-album {
  display: flex;
  justify-content: center;
  margin: 0.3rem 0;
}

.album-disc {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  background: #121214;
  border: 4px solid #000;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.5);
  position: relative;
}

.album-disc::after {
  content: '';
  position: absolute;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #18191d;
  border: 2px solid #000;
}

.spotify-logo-rotate {
  width: 36px;
  height: 36px;
  filter: drop-shadow(0 0 5px rgba(29, 185, 84, 0.8));
  animation: spin 8s linear infinite;
}

@keyframes spin {
  100% { transform: rotate(360deg); }
}

.player-info {
  text-align: center;
  margin-bottom: 0.5rem;
}

.track-name {
  font-size: 1rem;
  font-weight: 800;
  color: #fff;
}

.artist-name {
  font-size: 0.65rem;
  color: var(--text-muted);
}

.player-metric {
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(255, 255, 255, 0.04);
  border-radius: 10px;
  padding: 0.5rem 0.75rem;
  margin-bottom: 0.4rem;
}

.player-metric:last-child {
  margin-bottom: 0;
}

.metric-header {
  display: flex;
  justify-content: space-between;
  font-size: 0.68rem;
  font-weight: 600;
  color: var(--text-secondary);
}

.metric-val {
  color: var(--spotify-green);
  font-weight: 800;
}

.player-progress-bar {
  height: 6px;
  background: rgba(255, 255, 255, 0.06);
  border-radius: 3px;
  overflow: hidden;
  margin: 5px 0 3px;
}

.progress-fill {
  height: 100%;
  border-radius: 3px;
}

.progress-fill.green {
  background: linear-gradient(90deg, #34d399, #1ed760);
  box-shadow: 0 0 5px var(--spotify-green);
}

.progress-time {
  display: flex;
  justify-content: space-between;
  font-size: 0.55rem;
  color: var(--text-muted);
}

.skips-display {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.skips-btn-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.skip-btn {
  width: 14px;
  height: 14px;
  color: var(--text-muted);
  cursor: pointer;
  transition: color 0.3s;
}

.skip-btn:hover {
  color: #ff5858;
}

.skips-count {
  font-size: 1rem;
  font-weight: 800;
  color: #ff5858;
}

.skips-count small {
  font-size: 0.65rem;
  font-weight: 500;
  color: var(--text-muted);
}

.skips-label {
  font-size: 0.68rem;
  font-weight: 600;
  color: var(--text-secondary);
}

.rating-section {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.rating-label {
  font-size: 0.68rem;
  font-weight: 600;
  color: var(--text-secondary);
}

.rating-content {
  display: flex;
  align-items: center;
  gap: 6px;
}

.rating-content .stars {
  display: flex;
  gap: 2px;
}

.rating-content .star {
  width: 11px;
  height: 11px;
}

.rating-content .star.filled {
  fill: #f59e0b;
  filter: drop-shadow(0 0 2px #f59e0b);
}

.rating-content .star.half {
  fill: #f59e0b;
}

.rating-content .star.empty {
  fill: rgba(255, 255, 255, 0.1);
}

.rating-num {
  font-size: 1rem;
  font-weight: 800;
  color: #f59e0b;
}

.rating-num small {
  font-size: 0.65rem;
  font-weight: 500;
  color: var(--text-muted);
}

/* Custom Genre Rankings List */
.genre-rankings-panel {
  background: var(--bg-card);
  border: 1px solid rgba(255, 255, 255, 0.04);
  border-radius: 16px;
  padding: 0.75rem 1rem;
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  box-shadow: 0 15px 35px rgba(0, 0, 0, 0.3);
}

.panel-subtitle {
  font-size: 0.75rem;
  font-weight: 700;
  color: #fff;
  margin-bottom: 0.6rem;
  display: flex;
  align-items: center;
}

.panel-subtitle::after {
  content: '';
  flex: 1;
  height: 1px;
  background: rgba(255, 255, 255, 0.05);
  margin-left: 8px;
}

.genre-list {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  flex: 1;
  min-height: 0;
  gap: 5px;
}

.genre-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0.35rem 0.5rem;
  background: rgba(255, 255, 255, 0.01);
  border: 1px solid rgba(255, 255, 255, 0.02);
  border-radius: 10px;
  transition: all 0.25s ease;
}

.genre-row:hover {
  background: rgba(255, 255, 255, 0.025);
  border-color: rgba(255, 255, 255, 0.05);
  transform: scale(1.01);
}

/* Rank Badges */
.rank-badge {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.6rem;
  font-weight: 900;
  color: #fff;
  flex-shrink: 0;
  background: rgba(255, 255, 255, 0.08);
}

.rank-1 {
  background: linear-gradient(135deg, #ffd700, #ffa500) !important;
  color: #000 !important;
  box-shadow: 0 0 6px rgba(255, 215, 0, 0.4);
}

.rank-2 {
  background: linear-gradient(135deg, #e0e0e0, #a0a0a0) !important;
  color: #000 !important;
  box-shadow: 0 0 5px rgba(224, 224, 224, 0.3);
}

.rank-3 {
  background: linear-gradient(135deg, #cd7f32, #8b4513) !important;
  color: #fff !important;
  box-shadow: 0 0 5px rgba(205, 127, 50, 0.3);
}

/* Genre Details */
.genre-details {
  display: flex;
  flex-direction: column;
  width: 85px;
  flex-shrink: 0;
  gap: 1px;
}

.genre-main {
  display: flex;
  align-items: center;
  gap: 4px;
}

.genre-icon {
  font-size: 0.75rem;
  line-height: 1;
}

.genre-name-text {
  font-size: 0.68rem;
  font-weight: 700;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.genre-listener-count {
  font-size: 0.55rem;
  color: var(--text-muted);
}

/* Genre Progress Bar */
.genre-bar-container {
  flex: 1;
  display: flex;
  align-items: center;
}

.genre-bar-wrapper-styled {
  width: 100%;
  height: 6px;
  background: rgba(255, 255, 255, 0.03);
  border-radius: 3px;
  overflow: hidden;
  position: relative;
}

.genre-bar-fill {
  height: 100%;
  border-radius: 3px;
  transition: width 1s cubic-bezier(0.1, 0.8, 0.2, 1);
}

/* Rating Capsule */
.rating-capsule-wrapper {
  width: 50px;
  flex-shrink: 0;
  display: flex;
  justify-content: flex-end;
}

.rating-capsule {
  display: flex;
  align-items: center;
  gap: 3px;
  padding: 1px 5px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.01);
  border: 1px solid rgba(255, 255, 255, 0.06);
  transition: all 0.3s;
}

.genre-row:hover .rating-capsule {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.12);
}

.star-mini {
  font-size: 0.55rem;
  color: #f59e0b;
  filter: drop-shadow(0 0 1px #f59e0b);
}

.rating-val-text {
  font-size: 0.62rem;
  font-weight: 800;
  color: #fff;
}

/* Right Panel */
.right-panel-analytics {
  width: 62%;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  height: 100%;
}

.feature-demand-card {
  height: 48%;
  background: var(--bg-card);
  border: 1px solid rgba(255, 255, 255, 0.04);
  border-radius: 16px;
  padding: 0.75rem 1rem;
  display: flex;
  flex-direction: column;
  box-shadow: 0 15px 35px rgba(0, 0, 0, 0.3);
}

.card-header-styled {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
  flex-shrink: 0;
}

.card-title-neon {
  font-size: 0.8rem;
  font-weight: 700;
  color: #fff;
}

.mini-insights {
  display: flex;
  gap: 6px;
}

.insight-pill {
  font-size: 0.58rem;
  padding: 1px 6px;
  border-radius: 10px;
  font-weight: 700;
}

.insight-pill.purple {
  background: rgba(157, 80, 187, 0.12);
  color: #9d50bb;
  border: 1px solid rgba(157, 80, 187, 0.2);
}

.insight-pill.blue {
  background: rgba(0, 210, 255, 0.12);
  color: #60a5fa;
  border: 1px solid rgba(0, 210, 255, 0.2);
}

.feature-chart-box {
  flex: 1;
  width: 100%;
  min-height: 0;
}

.scatter-nebula-card {
  height: 52%;
  background: var(--bg-card);
  border: 1px solid rgba(255, 255, 255, 0.04);
  border-radius: 16px;
  padding: 0.75rem 1rem;
  display: flex;
  flex-direction: column;
  box-shadow: 0 15px 35px rgba(0, 0, 0, 0.3);
}

.card-subtitle-small {
  font-size: 0.6rem;
  color: var(--text-muted);
  margin-top: 1px;
}

.scatter-layout-row {
  display: flex;
  flex: 1;
  min-height: 0;
  gap: 0.75rem;
}

.scatter-chart-box {
  width: 65%;
  height: 100%;
  min-height: 0;
}

.scatter-insights-sidebar {
  width: 35%;
  background: rgba(20, 22, 32, 0.4);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 12px;
  padding: 0.6rem;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  overflow: hidden;
}

.sidebar-title {
  font-size: 0.75rem !important;
  font-weight: 800;
  color: var(--text-primary);
  letter-spacing: 0.5px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  padding-bottom: 0.3rem;
  flex-shrink: 0;
}

.zone-cards-list {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  flex: 1;
  overflow-y: auto;
  padding-right: 2px;
}

.zone-card {
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 10px;
  padding: 0.45rem 0.6rem;
  display: flex;
  flex-direction: column;
  gap: 4px;
  transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
  position: relative;
  overflow: hidden;
}

.zone-card::after {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 3px;
}

.zone-card.purple::after { background: #9d50bb; }
.zone-card.green::after { background: #34d399; }
.zone-card.blue::after { background: #60a5fa; }

.zone-card:hover {
  transform: translateX(3px);
  background: rgba(255, 255, 255, 0.035);
  border-color: rgba(255, 255, 255, 0.06);
}

.zone-card.purple:hover { box-shadow: -2px 0 8px rgba(157, 80, 187, 0.1); }
.zone-card.green:hover { box-shadow: -2px 0 8px rgba(29, 185, 84, 0.1); }
.zone-card.blue:hover { box-shadow: -2px 0 8px rgba(0, 210, 255, 0.1); }

.zone-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.zone-name-tag {
  font-size: 0.68rem;
  font-weight: 700;
  color: var(--text-primary);
  display: flex;
  align-items: center;
  gap: 6px;
}

.pulse-dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  position: relative;
}

.pulse-dot::after {
  content: '';
  position: absolute;
  width: 100%;
  height: 100%;
  border-radius: 50%;
  top: 0;
  left: 0;
  animation: pulse-ring 1.5s cubic-bezier(0.215, 0.610, 0.355, 1) infinite;
}

.pulse-dot.p-purple { background: #9d50bb; }
.pulse-dot.p-purple::after { background: #9d50bb; }
.pulse-dot.p-green { background: #34d399; }
.pulse-dot.p-green::after { background: #34d399; }
.pulse-dot.p-blue { background: #60a5fa; }
.pulse-dot.p-blue::after { background: #60a5fa; }

@keyframes pulse-ring {
  0% { transform: scale(1); opacity: 0.9; }
  100% { transform: scale(2.8); opacity: 0; }
}

.zone-pct-tag {
  font-size: 0.62rem;
  font-weight: 800;
  padding: 1px 4px;
  border-radius: 4px;
  color: var(--text-muted);
}

.zone-card.purple .zone-pct-tag { color: #ee9ca7; background: rgba(157, 80, 187, 0.1); }
.zone-card.green .zone-pct-tag { color: #a8ff78; background: rgba(29, 185, 84, 0.1); }
.zone-card.blue .zone-pct-tag { color: #60a5fa; background: rgba(0, 210, 255, 0.1); }

.zone-stats-row {
  display: flex;
  gap: 6px;
  margin-top: 1px;
}

.stat-badge {
  font-size: 0.55rem;
  font-weight: 600;
  padding: 1px 5px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.04);
  color: var(--text-secondary);
}

.zone-description {
  font-size: 0.6rem;
  line-height: 1.35;
  color: var(--text-secondary);
  text-align: justify;
}
</style>
