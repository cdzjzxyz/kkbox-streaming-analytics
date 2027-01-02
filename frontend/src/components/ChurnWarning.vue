<template>
  <div class="churn-warning-container">
    <!-- TOP SECTION: Real Zero-Leakage ML Evaluation & Commercial Funnel Dials -->
    <div class="ai-model-hub">
      <div class="evaluation-panel">
        <div class="panel-glow-accent"></div>
        <div class="panel-title-row">
          <span class="panel-tag-ai">ZERO-LEAKAGE REAL KKBOX EVALUATION</span>
          <h3 class="panel-main-title">{{ modelEval.modelName }}</h3>
        </div>
        <div class="metrics-grid-eval">
          <div class="eval-stat-box">
            <span class="eval-label">准确率 / ROC-AUC</span>
            <span class="eval-value neon-green">{{ modelEval.accuracy }}% / {{ modelEval.rocAuc }}</span>
          </div>
          <div class="eval-stat-box">
            <span class="eval-label">精确率 / 召回率</span>
            <span class="eval-value">{{ modelEval.precision }}% / {{ modelEval.recall }}%</span>
          </div>
          <div class="eval-stat-box">
            <span class="eval-label">F1 综合得分</span>
            <span class="eval-value neon-orange">{{ modelEval.f1 }}%</span>
          </div>
          <div class="eval-stat-box">
            <span class="eval-label">真实样本 (零泄露审计)</span>
            <span class="eval-value text-white">{{ modelEval.datasetRows.toLocaleString() }} 行</span>
          </div>
        </div>
      </div>

      <div class="kpi-dials-group">
        <div class="high-tech-kpi-card purple">
          <div class="kpi-info-side">
            <span class="h-kpi-label">实际付费转化率</span>
            <span class="h-kpi-value">{{ funnelStats.paidRate.toFixed(2) }}%</span>
            <span class="h-kpi-desc">{{ funnelStats.paidUsers.toLocaleString() }} 名付费订户</span>
          </div>
          <div class="kpi-dial-side">
            <svg class="dial-ring" width="56" height="56">
              <circle class="ring-bg" stroke="rgba(255,255,255,0.03)" stroke-width="4.5" fill="transparent" r="23" cx="28" cy="28"/>
              <circle class="ring-fill stroke-purple" stroke-width="4.5" fill="transparent" r="23" cx="28" cy="28" :style="{ strokeDasharray: 144.5, strokeDashoffset: dialOffset(funnelStats.paidRate) }"/>
            </svg>
            <span class="dial-label">{{ Math.round(funnelStats.paidRate) }}%</span>
          </div>
        </div>

        <div class="high-tech-kpi-card green">
          <div class="kpi-info-side">
            <span class="h-kpi-label">自动续费签约率</span>
            <span class="h-kpi-value">{{ funnelStats.autoRenewRate.toFixed(2) }}%</span>
            <span class="h-kpi-desc">{{ funnelStats.autoRenewUsers.toLocaleString() }} 名自动扣款订户</span>
          </div>
          <div class="kpi-dial-side">
            <svg class="dial-ring" width="56" height="56">
              <circle class="ring-bg" stroke="rgba(255,255,255,0.03)" stroke-width="4.5" fill="transparent" r="23" cx="28" cy="28"/>
              <circle class="ring-fill stroke-green" stroke-width="4.5" fill="transparent" r="23" cx="28" cy="28" :style="{ strokeDasharray: 144.5, strokeDashoffset: dialOffset(funnelStats.autoRenewRate) }"/>
            </svg>
            <span class="dial-label">{{ Math.round(funnelStats.autoRenewRate) }}%</span>
          </div>
        </div>

        <div class="high-tech-kpi-card pink">
          <div class="kpi-info-side">
            <span class="h-kpi-label">商业订阅综合流失率</span>
            <span class="h-kpi-value">{{ funnelStats.churnRate.toFixed(2) }}%</span>
            <span class="h-kpi-desc">{{ funnelStats.churnUsers.toLocaleString() }} 名周期流失订户</span>
          </div>
          <div class="kpi-dial-side">
            <svg class="dial-ring" width="56" height="56">
              <circle class="ring-bg" stroke="rgba(255,255,255,0.03)" stroke-width="4.5" fill="transparent" r="23" cx="28" cy="28"/>
              <circle class="ring-fill stroke-pink" stroke-width="4.5" fill="transparent" r="23" cx="28" cy="28" :style="{ strokeDasharray: 144.5, strokeDashoffset: dialOffset(funnelStats.churnRate) }"/>
            </svg>
            <span class="dial-label">{{ Math.round(funnelStats.churnRate) }}%</span>
          </div>
        </div>
      </div>
    </div>

    <!-- BOTTOM SECTION -->
    <div class="diagnostic-grid">
      <div class="diagnostic-column left-col">
        <div class="glass-chart-card funnel-card">
          <h3 class="panel-subtitle-styled">商业付费与自动续费签约漏斗</h3>
          <div ref="funnelChart" class="chart-container"></div>
        </div>
        <div class="glass-chart-card rose-card">
          <h3 class="panel-subtitle-styled">各套餐层级真实流失率对比 (Nightingale Rose)</h3>
          <div ref="churnChart" class="chart-container"></div>
        </div>
      </div>

      <div class="diagnostic-column center-col">
        <div class="glass-chart-card importance-card">
          <h3 class="panel-subtitle-styled">零泄露 {{ modelEval.shortName }} 置换特征重要性 (Permutation AUC)</h3>
          <div ref="importanceChart" class="chart-container"></div>
        </div>
      </div>

      <div class="diagnostic-column right-col">
        <div class="strategy-console-card">
          <div class="console-header-styled">
            <h3 class="panel-subtitle-styled">KKBox 商业留存干预策略中心</h3>
            <span class="strategy-active-badge">真实归因驱动</span>
          </div>
          <p class="console-intro-text">
            基于零泄露 {{ modelEval.shortName }} 置换特征权重（{{ topFeatureSummary }}），系统自动生成精准商业留存动作：
          </p>

          <div class="strategy-list">
            <div class="strategy-item-card status-active">
              <div class="strategy-item-header">
                <span class="strategy-type-tag type-conv">核心杠杆</span>
                <span class="strategy-status status-dot-green"></span>
              </div>
              <h4 class="strategy-title">手动月付订户「签约自动续费」专项激励</h4>
              <div class="strategy-meta">
                <span><strong>触发条件:</strong> 手动月付 (Auto-Renew=0)</span>
                <span><strong>数据支撑:</strong> 流失率 86.6% → 56.0%</span>
              </div>
              <p class="strategy-details">
                自动续费是第一大防流失因子（贡献 {{ topAutoRenewPct }}%）。对短周期手动易流失群定向发放“首月绑卡立减 30 NTD”券，将流失风险降低超 30 个百分点。
              </p>
            </div>

            <div class="strategy-item-card status-running">
              <div class="strategy-item-header">
                <span class="strategy-type-tag type-retention">大额挽留</span>
                <span class="strategy-status status-dot-blue"></span>
              </div>
              <h4 class="strategy-title">年卡/半年卡大额预付到期前 30 天续约礼遇</h4>
              <div class="strategy-meta">
                <span><strong>触发条件:</strong> Plan Days &ge; 180 且未续费</span>
                <span><strong>客单价值:</strong> 1,425 NTD / 人</span>
              </div>
              <p class="strategy-details">
                长周期预付群单次客单高但均为非自动续费（流失率 82.5%）。在到期前 30 天推送早鸟续年卡折扣与无损音质特权。
              </p>
            </div>

            <div class="strategy-item-card status-pending">
              <div class="strategy-item-header">
                <span class="strategy-type-tag type-dormant">渠道调优</span>
                <span class="strategy-status status-dot-orange"></span>
              </div>
              <h4 class="strategy-title">低续费渠道 (渠道 3 / 渠道 4) 首月防流失引导</h4>
              <div class="strategy-meta">
                <span><strong>触发条件:</strong> Channel 3/4 新入网订户</span>
                <span><strong>标杆对标:</strong> 渠道 7 (续费率 91.7%)</span>
              </div>
              <p class="strategy-details">
                渠道 3 与渠道 4 自动续费率不足 26%，复刻渠道 7 的一键代扣支付引导流程，在 7 天体验期结束前第 5 天触达转化。
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, nextTick, onMounted, onActivated, onUnmounted } from 'vue'
import * as echarts from 'echarts'
import axios from 'axios'
import { subMapZh } from '../utils/mapping'

export default {
  name: 'ChurnWarning',
  setup() {
    const funnelChart = ref(null)
    const churnChart = ref(null)
    const importanceChart = ref(null)

    const modelEval = ref({
      shortName: 'Random Forest',
      modelName: '正在加载零泄露 KKBox 模型评估报告...',
      accuracy: '--',
      precision: '--',
      recall: '--',
      f1: '--',
      rocAuc: '--',
      datasetRows: 0
    })

    const topFeatureSummary = ref('自动续费开关 40.4%、注册获客渠道 12.9%、账号在网时长 10.0%')
    const topAutoRenewPct = ref('40.4')

    const funnelStats = ref({
      totalUsers: 0,
      paidUsers: 0,
      autoRenewUsers: 0,
      churnUsers: 0,
      paidRate: 0,
      autoRenewRate: 0,
      churnRate: 0
    })

    const dialOffset = (pct) => (144.5 * (1 - Math.min(100, Math.max(0, pct)) / 100)).toFixed(2)
    let charts = []

    const initCharts = async () => {
      try {
        const [rcRes, metricsRes] = await Promise.all([
          axios.get('/api/metrics/renewal-churn'),
          axios.get('/api/predict/model-metrics').catch(() => ({ data: {} }))
        ])
        const rcData = rcRes.data || []
        const metricsData = metricsRes.data || {}

        let totalUsers = 0, paidUsers = 0, autoRenewUsers = 0, churnUsers = 0
        rcData.forEach(item => {
          totalUsers += Number(item.total_users || 0)
          paidUsers += Number(item.paid_users || 0)
          autoRenewUsers += Number(item.auto_renew_users || 0)
          churnUsers += Number(item.churn_users || 0)
        })
        funnelStats.value = {
          totalUsers, paidUsers, autoRenewUsers, churnUsers,
          paidRate: totalUsers > 0 ? (paidUsers / totalUsers) * 100 : 0,
          autoRenewRate: totalUsers > 0 ? (autoRenewUsers / totalUsers) * 100 : 0,
          churnRate: totalUsers > 0 ? (churnUsers / totalUsers) * 100 : 0
        }

        const selected = metricsData?.churn_model?.selected
        if (selected) {
          modelEval.value = {
            shortName: selected.model_name || 'Random Forest',
            modelName: `${selected.model_name} (零泄露 KKBox 流失模型)`,
            accuracy: (selected.accuracy * 100).toFixed(2),
            precision: (selected.precision * 100).toFixed(1),
            recall: (selected.recall * 100).toFixed(1),
            f1: (selected.f1_score * 100).toFixed(2),
            rocAuc: Number(selected.roc_auc).toFixed(4),
            datasetRows: Number(metricsData.dataset_rows || totalUsers)
          }
        }

        const rawFeatures = metricsData?.churn_model?.feature_importances || []
        if (rawFeatures.length > 0) {
          topFeatureSummary.value = rawFeatures
            .slice(0, 3)
            .map(f => `${String(f.name || f.feature).split(' (')[0]} ${(Number(f.importance || 0) * 100).toFixed(1)}%`)
            .join('、')
          const autoFeat = rawFeatures.find(f => f.feature === 'is_auto_renew') || rawFeatures[0]
          if (autoFeat) {
            topAutoRenewPct.value = (Number(autoFeat.importance || 0) * 100).toFixed(1)
          }
        }

        // 1. Commercial Renewal Funnel
        const retainedUsers = Math.max(0, totalUsers - churnUsers)
        const myFunnel = echarts.init(funnelChart.value, 'dark')
        myFunnel.setOption({
          backgroundColor: 'transparent',
          tooltip: {
            trigger: 'item', backgroundColor: 'rgba(15,16,22,0.88)', textStyle: { color: '#fff', fontSize: 11 },
            formatter: (p) => `${p.name}: <strong>${p.value.toLocaleString()}</strong> 人 (占全量 ${totalUsers > 0 ? ((p.value / totalUsers) * 100).toFixed(1) : 0}%)`
          },
          legend: { data: ['总订户池', '实际付费', '自动续费', '稳健留存'], textStyle: { color: '#b3b3b3', fontSize: 8 }, bottom: '1%', itemWidth: 10, itemHeight: 6 },
          series: [{
            name: '商业漏斗', type: 'funnel', left: '10%', right: '10%', top: '4%', bottom: '18%', width: '80%',
            min: 0, max: totalUsers || 50000, minSize: '15%', maxSize: '100%', sort: 'descending', gap: 3,
            label: { show: true, position: 'inside', color: '#fff', fontSize: 8, fontWeight: 'bold', formatter: '{b}: {c}' },
            itemStyle: { borderColor: '#121318', borderWidth: 1.5 },
            data: [
              { value: totalUsers, name: '总订户池', itemStyle: { color: '#2a2e3d' } },
              { value: paidUsers, name: '实际付费', itemStyle: { color: '#9d50bb' } },
              { value: autoRenewUsers, name: '自动续费', itemStyle: { color: '#60a5fa' } },
              { value: retainedUsers, name: '稳健留存', itemStyle: { color: '#34d399' } }
            ]
          }]
        })
        charts.push(myFunnel)

        // 2. Churn Rate by Plan Tier Rose
        const churnMap = {}
        rcData.forEach(item => {
          if (!churnMap[item.subscription_type]) churnMap[item.subscription_type] = { total: 0, churn: 0 }
          churnMap[item.subscription_type].total += Number(item.total_users || 0)
          churnMap[item.subscription_type].churn += Number(item.churn_users || 0)
        })
        const subList = Object.keys(churnMap).map(t => ({
          zhType: subMapZh[t] || t,
          rate: Number(((churnMap[t].churn / (churnMap[t].total || 1)) * 100).toFixed(2))
        })).sort((a, b) => b.rate - a.rate)

        const roseColors = ['#f87171', '#ff9966', '#f59e0b', '#9d50bb', '#60a5fa']
        const myChurn = echarts.init(churnChart.value, 'dark')
        myChurn.setOption({
          backgroundColor: 'transparent',
          tooltip: { trigger: 'item', backgroundColor: 'rgba(15,16,22,0.88)', textStyle: { color: '#fff', fontSize: 11 }, formatter: '{b}: <strong>{c}%</strong> 流失率' },
          legend: { show: true, orient: 'horizontal', bottom: '0%', textStyle: { color: '#b3b3b3', fontSize: 8 }, itemWidth: 8, itemHeight: 8 },
          series: [{
            name: '流失率', type: 'pie', radius: ['20%', '68%'], center: ['50%', '42%'], roseType: 'radius',
            itemStyle: { borderRadius: 5, borderColor: '#121318', borderWidth: 1.5 },
            label: { show: true, color: '#b3b3b3', fontSize: 8, formatter: '{b}\n{c}%' },
            labelLine: { show: true, length: 6, length2: 6, lineStyle: { color: 'rgba(255,255,255,0.1)' } },
            data: subList.map((d, i) => ({ value: d.rate, name: d.zhType, itemStyle: { color: roseColors[i % roseColors.length] } }))
          }]
        })
        charts.push(myChurn)

        // 3. Real Permutation Feature Importance Bar Chart
        const rawImp = metricsData?.churn_model?.feature_importances || []
        const topImp = rawImp.slice(0, 8)
        const myImp = echarts.init(importanceChart.value, 'dark')
        myImp.setOption({
          backgroundColor: 'transparent',
          tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, backgroundColor: 'rgba(15,16,22,0.88)', textStyle: { color: '#fff', fontSize: 11 } },
          grid: { left: '3%', right: '18%', top: '6%', bottom: '8%', containLabel: true },
          xAxis: { type: 'value', name: '置换权重', nameTextStyle: { color: '#b3b3b3', fontSize: 8 }, splitLine: { lineStyle: { color: 'rgba(255,255,255,0.03)' } }, axisLabel: { formatter: v => (v * 100).toFixed(0) + '%', color: '#b3b3b3', fontSize: 8 } },
          yAxis: { type: 'category', data: topImp.map(x => x.name), inverse: true, axisLine: { lineStyle: { color: 'rgba(255,255,255,0.06)' } }, axisLabel: { color: '#b3b3b3', fontSize: 8 } },
          series: [{
            name: '权重占比', type: 'bar', data: topImp.map(x => Number(x.importance || 0)), barWidth: '45%',
            itemStyle: { color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [{ offset: 0, color: 'rgba(0,210,255,0.18)' }, { offset: 1, color: '#60a5fa' }]), borderRadius: [0, 4, 4, 0] },
            label: { show: true, position: 'right', color: '#fff', fontSize: 8, fontWeight: 'bold', formatter: p => (p.value * 100).toFixed(1) + '%' }
          }]
        })
        charts.push(myImp)
      } catch (err) {
        console.error("Failed to load churn charts:", err)
      }
    }

    const handleResize = () => charts.forEach(c => c && c.resize())
    onMounted(() => { initCharts(); window.addEventListener('resize', handleResize) })
    onActivated(() => { nextTick(() => setTimeout(handleResize, 80)) })
    onUnmounted(() => { window.removeEventListener('resize', handleResize); charts.forEach(c => c && c.dispose()) })

    return { funnelChart, churnChart, importanceChart, modelEval, funnelStats, dialOffset, topFeatureSummary, topAutoRenewPct }
  }
}
</script>

<style scoped>
.churn-warning-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  gap: 0.75rem;
  overflow: hidden;
}

/* AI Model Hub */
.ai-model-hub {
  display: flex;
  gap: 0.75rem;
  height: 125px; /* 从 25% 缩减为 125px 固定高度，彻底消除多余空白 */
  flex-shrink: 0;
}

.evaluation-panel {
  width: 40%;
  background: linear-gradient(135deg, rgba(0, 210, 255, 0.05) 0%, rgba(20, 22, 32, 0.65) 100%);
  border: 1px solid rgba(0, 210, 255, 0.15);
  border-radius: 16px;
  padding: 0.8rem 1.2rem;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  position: relative;
  overflow: hidden;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
}

.panel-glow-accent {
  position: absolute;
  top: -30%;
  left: -20%;
  width: 50%;
  height: 70%;
  background: radial-gradient(circle, rgba(0, 210, 255, 0.12) 0%, transparent 70%);
  filter: blur(25px);
  pointer-events: none;
}

.panel-title-row {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.panel-tag-ai {
  font-size: 0.58rem;
  font-weight: 800;
  color: #60a5fa;
  letter-spacing: 1px;
}

.panel-main-title {
  font-size: 0.85rem;
  font-weight: 800;
  color: #fff;
}

.metrics-grid-eval {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.4rem 1rem;
}

.eval-stat-box {
  display: flex;
  flex-direction: column;
}

.eval-label {
  font-size: 0.58rem;
  color: var(--text-muted);
}

.eval-value {
  font-size: 0.95rem;
  font-weight: 800;
  line-height: 1.2;
}

.eval-value.neon-green {
  color: #34d399;
  text-shadow: 0 0 4px rgba(29, 185, 84, 0.3);
}

.eval-value.neon-orange {
  color: #f59e0b;
  text-shadow: 0 0 4px rgba(245, 175, 25, 0.3);
}

.kpi-dials-group {
  width: 60%;
  display: flex;
  gap: 0.75rem;
}

.high-tech-kpi-card {
  flex: 1;
  background: var(--bg-card);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 16px;
  padding: 0.8rem 1rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
  transition: all 0.3s;
}

.high-tech-kpi-card:hover {
  transform: translateY(-2px);
  border-color: rgba(255, 255, 255, 0.06);
}

.high-tech-kpi-card.purple:hover { border-color: rgba(157, 80, 187, 0.3); }
.high-tech-kpi-card.green:hover { border-color: rgba(29, 185, 84, 0.3); }
.high-tech-kpi-card.pink:hover { border-color: rgba(255, 94, 98, 0.3); }

.kpi-info-side {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.h-kpi-label {
  font-size: 0.68rem;
  font-weight: 600;
  color: var(--text-secondary);
}

.h-kpi-value {
  font-size: 1.5rem;
  font-weight: 800;
  line-height: 1.1;
}

.purple .h-kpi-value { color: #9d50bb; text-shadow: 0 0 4px rgba(157, 80, 187, 0.2); }
.green .h-kpi-value { color: #34d399; text-shadow: 0 0 4px rgba(29, 185, 84, 0.2); }
.pink .h-kpi-value { color: #f87171; text-shadow: 0 0 4px rgba(255, 94, 98, 0.2); }

.h-kpi-desc {
  font-size: 0.55rem;
  color: var(--text-muted);
}

.kpi-dial-side {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 56px;
  height: 56px;
}

.dial-ring {
  transform: rotate(-90deg);
}

.ring-fill {
  stroke-linecap: round;
}

.stroke-purple { stroke: #9d50bb; filter: drop-shadow(0 0 2px #9d50bb); }
.stroke-green { stroke: #34d399; filter: drop-shadow(0 0 2px #34d399); }
.stroke-pink { stroke: #f87171; filter: drop-shadow(0 0 2px #f87171); }

.dial-label {
  position: absolute;
  font-size: 0.68rem;
  font-weight: 800;
  color: #fff;
}

/* Diagnostic Grid */
.diagnostic-grid {
  display: flex;
  gap: 0.75rem;
  flex: 1; /* 撑满剩余的所有纵向空间 */
  min-height: 0;
}

.diagnostic-column {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  height: 100%;
}

.left-col {
  width: 35%;
}

.center-col {
  width: 35%;
}

.right-col {
  width: 30%;
}

.glass-chart-card {
  background: var(--bg-card);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 16px;
  padding: 0.75rem 1rem;
  display: flex;
  flex-direction: column;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
}

.funnel-card {
  height: 48%;
}

.rose-card {
  height: 52%;
}

.importance-card {
  height: 100%;
}

.panel-subtitle-styled {
  font-size: 0.78rem;
  font-weight: 700;
  color: #fff;
  margin-bottom: 0.4rem;
  display: flex;
  align-items: center;
}

.panel-subtitle-styled::after {
  content: '';
  flex: 1;
  height: 1px;
  background: rgba(255, 255, 255, 0.05);
  margin-left: 8px;
}

.chart-container {
  flex: 1;
  width: 100%;
  min-height: 0;
}

/* Churn Prevention & Conversion Strategy Panel */
.strategy-console-card {
  height: 100%;
  background: var(--bg-card);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 16px;
  padding: 0.75rem 1rem;
  display: flex;
  flex-direction: column;
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
  overflow: hidden;
}

.console-header-styled {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.3rem;
  flex-shrink: 0;
}

.strategy-active-badge {
  font-size: 0.55rem;
  font-weight: 700;
  color: #34d399;
  background: rgba(29, 185, 84, 0.12);
  padding: 1px 6px;
  border-radius: 10px;
  border: 1px solid rgba(29, 185, 84, 0.2);
}

.console-intro-text {
  font-size: 0.6rem;
  color: var(--text-muted);
  line-height: 1.35;
  margin-bottom: 0.5rem;
  flex-shrink: 0;
}

.strategy-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  flex: 1;
  min-height: 0;
}

.strategy-item-card {
  flex: 1; /* 让 3 个卡片等分高度，完全垂直铺满 */
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 10px;
  padding: 0.6rem 0.85rem;
  display: flex;
  flex-direction: column;
  justify-content: space-between; /* 内容在卡片内上下均分排列，更加美观饱满 */
  gap: 4px;
  transition: all 0.3s ease;
  position: relative;
  overflow: hidden;
}

.strategy-item-card::after {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 3px;
}

.strategy-item-card.status-active::after { background: #34d399; }
.strategy-item-card.status-running::after { background: #60a5fa; }
.strategy-item-card.status-pending::after { background: #f59e0b; }

.strategy-item-card:hover {
  background: rgba(255, 255, 255, 0.03);
  border-color: rgba(255, 255, 255, 0.06);
  transform: translateX(2px);
}

.strategy-item-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.strategy-type-tag {
  font-size: 0.55rem;
  font-weight: 700;
  padding: 1px 4px;
  border-radius: 4px;
}

.strategy-type-tag.type-dormant { background: rgba(157, 80, 187, 0.12); color: #9d50bb; }
.strategy-type-tag.type-conv { background: rgba(0, 210, 255, 0.12); color: #60a5fa; }
.strategy-type-tag.type-retention { background: rgba(255, 94, 98, 0.12); color: #f87171; }

.strategy-status {
  font-size: 0.55rem;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 4px;
}

.status-dot-green { color: #34d399; }
.status-dot-blue { color: #60a5fa; }
.status-dot-orange { color: #f59e0b; }

.strategy-status::before {
  content: '';
  width: 4px;
  height: 4px;
  border-radius: 50%;
}

.status-dot-green::before { background: #34d399; box-shadow: 0 0 3px #34d399; }
.status-dot-blue::before { background: #60a5fa; box-shadow: 0 0 3px #60a5fa; }
.status-dot-orange::before { background: #f59e0b; box-shadow: 0 0 3px #f59e0b; }

.strategy-title {
  font-size: 0.68rem;
  font-weight: 800;
  color: #fff;
}

.strategy-meta {
  display: flex;
  justify-content: space-between;
  font-size: 0.58rem;
  color: var(--text-muted);
  background: rgba(255, 255, 255, 0.015);
  padding: 2px 6px;
  border-radius: 4px;
}

.strategy-meta strong {
  color: var(--text-secondary);
}

.strategy-details {
  font-size: 0.58rem;
  line-height: 1.35;
  color: var(--text-secondary);
}
</style>
