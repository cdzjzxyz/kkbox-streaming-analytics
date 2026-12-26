<template>
  <div class="sandbox-wrapper-page">
    <div class="sandbox-container">
      <!-- Column 1: Real KKBox Feature Sandbox Controls -->
      <div class="sandbox-column left-col">
        <div class="vis-card form-card-full">
          <h3 class="card-title">KKBox 真实商业特征参数推演沙盘</h3>
          <div class="preset-bar">
            <span class="preset-label">快速场景：</span>
            <button type="button" class="preset-pill green" @click="applyPreset('loyal')">渠道7续费老客</button>
            <button type="button" class="preset-pill orange" @click="applyPreset('manual')">手动月付高危</button>
            <button type="button" class="preset-pill red" @click="applyPreset('trial')">0元体验新客</button>
          </div>

          <div class="form-scroll-area">
            <div class="form-section-box">
              <span class="form-section-title">1. 订户基本人口与获客渠道属性</span>

              <div class="form-row-custom">
                <div class="form-group-custom">
                  <label class="form-label-custom">用户年龄 (16 - 65 岁)</label>
                  <input type="number" v-model.number="form.age" class="spotify-input" min="16" max="65" />
                </div>
                <div class="form-group-custom">
                  <label class="form-label-custom">用户性别</label>
                  <select v-model="form.gender" class="spotify-select-input">
                    <option value="male">男 (male)</option>
                    <option value="female">女 (female)</option>
                  </select>
                </div>
              </div>

              <div class="form-row-custom">
                <div class="form-group-custom">
                  <label class="form-label-custom">所在城市区域</label>
                  <select v-model="form.city" class="spotify-select-input">
                    <option v-for="c in citiesList" :key="c.en" :value="c.en">{{ c.zh }}</option>
                  </select>
                </div>
                <div class="form-group-custom">
                  <label class="form-label-custom">注册获客渠道</label>
                  <select v-model="form.registered_via" class="spotify-select-input">
                    <option v-for="ch in channelsList" :key="ch.en" :value="ch.en">{{ ch.zh }}</option>
                  </select>
                </div>
              </div>

              <div class="form-row-custom">
                <div class="form-group-custom">
                  <label class="form-label-custom">自动续费开关 (第一大防流失因子)</label>
                  <select v-model.number="form.is_auto_renew" class="spotify-select-input">
                    <option :value="1">已开启自动续费 (1)</option>
                    <option :value="0">未开启/手动续费 (0)</option>
                  </select>
                </div>
                <div class="form-group-custom">
                  <label class="form-label-custom">订阅套餐层级</label>
                  <select v-model="form.subscription_type" class="spotify-select-input" @change="onPlanTierChange">
                    <option v-for="s in subscriptionTypesList" :key="s.en" :value="s.en">{{ s.zh }}</option>
                  </select>
                </div>
              </div>
            </div>

            <div class="form-section-box">
              <span class="form-section-title">2. 订户账单周期与生命周期特征 (零泄露)</span>

              <div class="form-group-custom">
                <label class="form-label-custom">账号在网时长 (1 - 150 个月)</label>
                <div class="slider-wrapper">
                  <input type="range" v-model.number="form.tenure_months" min="1" max="150" step="1" class="spotify-slider" />
                  <span class="slider-value-text">{{ form.tenure_months }} 个月</span>
                </div>
              </div>

              <div class="form-group-custom">
                <label class="form-label-custom">订阅套餐周期 (0 - 410 天)</label>
                <div class="slider-wrapper">
                  <input type="range" v-model.number="form.payment_plan_days" min="0" max="410" step="1" class="spotify-slider" />
                  <span class="slider-value-text">{{ form.payment_plan_days }} 天</span>
                </div>
              </div>

              <div class="form-group-custom">
                <label class="form-label-custom">套餐标价金额 (0 - 2000 NTD)</label>
                <div class="slider-wrapper">
                  <input type="range" v-model.number="form.plan_list_price" min="0" max="2000" step="10" class="spotify-slider" />
                  <span class="slider-value-text">{{ form.plan_list_price }} NTD</span>
                </div>
              </div>

              <div class="form-group-custom">
                <label class="form-label-custom">实际支付金额 (0 - 2000 NTD)</label>
                <div class="slider-wrapper">
                  <input type="range" v-model.number="form.actual_amount_paid" min="0" max="2000" step="10" class="spotify-slider" />
                  <span class="slider-value-text">{{ form.actual_amount_paid }} NTD</span>
                </div>
              </div>

              <div class="form-row-custom" style="margin-top: 2px;">
                <div class="form-group-custom">
                  <label class="form-label-custom" title="零泄露隔离：不输入ML分类器，仅用于人工运营告警提示">主动退订标记 (仅规则告警·防泄露)</label>
                  <select v-model.number="form.is_cancel" class="spotify-select-input">
                    <option :value="0">未主动退订 (0)</option>
                    <option :value="1">已发起退订 (1)</option>
                  </select>
                </div>
                <div class="form-group-custom">
                  <label class="form-label-custom">实时计算折扣额</label>
                  <input type="text" :value="Math.max(0, form.plan_list_price - form.actual_amount_paid) + ' NTD'" class="spotify-input" disabled />
                </div>
              </div>
            </div>
          </div>

          <button class="btn-primary btn-submit-sandbox" @click="submitPrediction" :disabled="loading">
            <span v-if="loading" class="spinner-tiny" style="margin-right: 6px; display: inline-block;"></span>
            {{ loading ? '零泄露模型运算中...' : '提交真实模型实时预测' }}
          </button>
        </div>
      </div>

      <!-- Column 2: ML Model Assessment Scores -->
      <div class="sandbox-column mid-col">
        <div class="vis-card predictions-scores-card">
          <h3 class="card-title">真实商业模型实时预测打分</h3>

          <div v-if="!result" class="results-empty-state">
            <span class="empty-music-icon"></span>
            <p>准备就绪，请在左侧微调 KKBox 订户参数并提交预测</p>
          </div>

          <div v-else class="results-active-panel">
            <div class="prediction-result-box danger-bar">
              <div class="result-header-row">
                <span class="result-box-title">商业订阅流失风险 ({{ result.churn.model_name }})</span>
                <div style="display: flex; align-items: center; gap: 6px;">
                  <span v-if="churnDelta !== null && Math.abs(churnDelta) >= 0.05" :class="['delta-badge', churnDelta > 0 ? 'delta-up' : 'delta-down']">
                    {{ churnDelta > 0 ? '↑ +' : '↓ ' }}{{ churnDelta.toFixed(1) }}%
                  </span>
                  <span class="result-box-badge badge-red" :style="{ color: result.churn.risk_level === 'High' ? '#f87171' : result.churn.risk_level === 'Medium' ? '#f59e0b' : '#34d399' }">
                    {{ (result.churn.churn_risk_probability * 100).toFixed(1) }}% ({{ translateRisk(result.churn.risk_level) }})
                  </span>
                </div>
              </div>
              <div class="result-progress-track">
                <div class="result-progress-fill" :style="{ width: (result.churn.churn_risk_probability * 100) + '%', background: result.churn.risk_level === 'High' ? '#f87171' : result.churn.risk_level === 'Medium' ? '#f59e0b' : '#34d399' }"></div>
              </div>
              <p class="result-explain-text">
                {{ result.churn.risk_level === 'High' ? '该订户流失风险偏高，建议立即推进自动续费签约或到期礼遇挽留。' : '该订户商业留存粘性较稳健，可维持常规会员运营。' }}
              </p>
              <div v-if="result.churn.local_attribution && result.churn.local_attribution.length" style="margin-top: 8px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.08);">
                <div style="font-size: 0.7rem; color: #9ca3af; margin-bottom: 5px;">单样本局部归因 Top 因子（相对全盘基线 {{ ((result.churn.baseline_probability || 0.755) * 100).toFixed(1) }}%）：</div>
                <div style="display: flex; flex-wrap: wrap; gap: 5px;">
                  <span
                    v-for="item in result.churn.local_attribution.slice(0, 4)"
                    :key="item.feature"
                    :style="{
                      fontSize: '0.68rem',
                      padding: '2px 7px',
                      borderRadius: '8px',
                      background: item.impact > 0 ? 'rgba(255,94,98,0.14)' : 'rgba(29,185,84,0.14)',
                      border: item.impact > 0 ? '1px solid rgba(255,94,98,0.35)' : '1px solid rgba(29,185,84,0.35)',
                      color: item.impact > 0 ? '#ff8588' : '#4ade80'
                    }"
                  >
                    {{ item.name }}={{ item.value }} ({{ item.impact_pct > 0 ? '+' : '' }}{{ item.impact_pct }}%)
                  </span>
                </div>
              </div>
            </div>

            <div class="prediction-result-box success-bar">
              <div class="result-header-row">
                <span class="result-box-title">结账前自动续费签约意愿 ({{ result.conversion.model_name }})</span>
                <span class="result-box-badge badge-blue" style="color: #60a5fa;">
                  {{ (result.conversion.conversion_probability * 100).toFixed(1) }}% ({{ translateLikelihood(result.conversion.likelihood) }})
                </span>
              </div>
              <div class="result-progress-track">
                <div class="result-progress-fill" :style="{ width: (result.conversion.conversion_probability * 100) + '%', background: '#60a5fa' }"></div>
              </div>
              <p class="result-explain-text">
                仅基于年龄、在网时长、城市、性别与获客渠道预测签约自动续费的真实概率（零账单 SKU 泄露）。
              </p>
            </div>

            <div class="cluster-album-wrapper">
              <div class="cluster-cover">
                <div class="vinyl-disc"></div>
                <span class="cluster-emoji"></span>
              </div>
              <div class="cluster-details">
                <span class="cluster-card-title">K-Means 商业价值分群 (Silhouette=0.5563)</span>
                <h4 class="cluster-name-text">{{ result.segment.cluster_name }}</h4>
                <p class="cluster-desc-text">{{ result.segment.cluster_description || '基于在网时长、实付金额、套餐周期与自动续费四维质心自动划分。' }}</p>
              </div>
            </div>

            <div class="persona-details-row">
              <div class="p-avatar-circle" style="background: #34d399;">
                <span class="p-avatar-symbol"></span>
              </div>
              <div class="p-persona-details">
                <div class="p-persona-title">{{ translateCity(form.city) }} · {{ translateGender(form.gender) }} · {{ form.age }}岁</div>
                <div class="p-persona-sub">{{ translateChannel(form.registered_via) }} · {{ translateSub(form.subscription_type) }}</div>
                <div class="p-persona-tags-row">
                  <span v-for="tag in personaTags" :key="tag" class="p-tag-badge">{{ tag }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="vis-card radar-chart-card">
          <span class="c-card-title" style="margin-bottom: 4px; display: block;">商业特征偏差大盘雷达对比</span>
          <div ref="radarChartRef" class="radar-chart-box"></div>
        </div>
      </div>

      <!-- Column 3: Benchmarks, Advice & Retention Offers -->
      <div class="sandbox-column right-col">
        <div class="vis-card benchmark-card">
          <h3 class="card-title">模拟订户 vs KKBox 大盘均值</h3>
          <div class="benchmark-list">
            <div class="benchmark-item">
              <span class="b-label">账号在网时长</span>
              <div class="b-comparison">
                <span class="b-val-input">{{ form.tenure_months }}月</span>
                <span class="b-divider">vs</span>
                <span class="b-val-avg">{{ platformBench.tenureMonths.toFixed(1) }}月</span>
                <span class="b-status-badge" :class="form.tenure_months >= platformBench.tenureMonths ? 'good' : 'bad'">
                  {{ form.tenure_months >= platformBench.tenureMonths ? '资深老客' : '新客培育' }}
                </span>
              </div>
            </div>
            <div class="benchmark-item">
              <span class="b-label">实付订阅金额</span>
              <div class="b-comparison">
                <span class="b-val-input">{{ form.actual_amount_paid }} NTD</span>
                <span class="b-divider">vs</span>
                <span class="b-val-avg">{{ platformBench.actualPaid.toFixed(0) }} NTD</span>
                <span class="b-status-badge" :class="form.actual_amount_paid >= platformBench.actualPaid ? 'good' : 'bad'">
                  {{ form.actual_amount_paid >= platformBench.actualPaid ? '高客单值' : '中低客单' }}
                </span>
              </div>
            </div>
            <div class="benchmark-item">
              <span class="b-label">订阅套餐周期</span>
              <div class="b-comparison">
                <span class="b-val-input">{{ form.payment_plan_days }}天</span>
                <span class="b-divider">vs</span>
                <span class="b-val-avg">{{ platformBench.planDays.toFixed(0) }}天</span>
                <span class="b-status-badge" :class="form.payment_plan_days >= platformBench.planDays ? 'good' : 'bad'">
                  {{ form.payment_plan_days >= platformBench.planDays ? '长周期锁定' : '短周期灵活' }}
                </span>
              </div>
            </div>
          </div>
        </div>

        <div class="vis-card advice-card-right">
          <div class="advice-box-full">
            <div class="advice-header-main">商业诊断与留存干预建议清单</div>
            <div v-if="!result" class="advice-empty-state">请在左侧配置特征并提交预测</div>
            <div v-else class="advice-items-list">
              <div v-for="(item, idx) in adviceList" :key="idx" class="advice-sub-item" :class="item.type">
                <span class="sub-item-badge">{{ item.title }}</span>
                <p class="sub-item-text">{{ item.content }}</p>
              </div>
            </div>
          </div>
        </div>

        <div class="vis-card playlist-card-right">
          <span class="c-card-title" style="margin-bottom: 6px; display: block;">推荐商业留存权益包</span>
          <div v-if="!result" class="results-empty-state" style="padding: 1.5rem 0.5rem;">请提交预测以匹配定向留存权益</div>
          <div v-else class="playlist-items-list">
            <div v-for="(offer, idx) in recommendedOffers" :key="idx" class="playlist-item">
              <div class="playlist-img-box" :style="{ background: 'linear-gradient(135deg, ' + offer.color + ' 0%, #09090b 100%)' }">
                <span class="pl-tag">{{ offer.icon }}</span>
              </div>
              <div class="playlist-info">
                <div class="pl-name-row">
                  <span class="pl-name">{{ offer.name }}</span>
                  <span class="pl-badge-tag" :style="{ color: offer.color, border: '1px solid ' + offer.color }">{{ offer.tag }}</span>
                </div>
                <p class="pl-desc">{{ offer.desc }}</p>
                <span class="pl-match">匹配度: {{ offer.match }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onActivated, onMounted, onBeforeUnmount, nextTick } from 'vue'
import axios from 'axios'
import * as echarts from 'echarts'
import {
  translateRisk, translateLikelihood, translateCity, translateChannel, translateSub, translateGender,
  topCities, allChannels, allSubTypes, cityMapZh, channelMapZh, subMapZh
} from '../utils/mapping'

export default {
  name: 'SmartPrediction',
  setup() {
    const loading = ref(false)
    const result = ref(null)
    const prevChurnProb = ref(null)
    const churnDelta = ref(null)
    const radarChartRef = ref(null)
    let radarChartInstance = null

    const platformBench = ref({
      tenureMonths: 38.9,
      actualPaid: 263.4,
      planDays: 57.2,
      autoRenewRate: 0.44,
      age: 28.2
    })

    const loadPlatformBenchmarks = async () => {
      try {
        const res = await axios.get('/api/users/stats')
        const ns = res.data?.numericStats || {}
        platformBench.value = {
          tenureMonths: Number((ns.tenure_days?.avg || 1183) / 30.4375),
          actualPaid: Number(ns.actual_amount_paid?.avg || 263.4),
          planDays: Number(ns.payment_plan_days?.avg || 57.2),
          autoRenewRate: Number(ns.is_auto_renew?.avg || 0.44),
          age: Number(ns.age?.avg || 28.2)
        }
      } catch (e) { console.warn(e) }
    }

    const form = ref({
      age: 27,
      gender: 'male',
      city: 'City_13',
      registered_via: 'Channel_9',
      subscription_type: 'Monthly Standard',
      tenure_months: 24,
      payment_plan_days: 30,
      plan_list_price: 149,
      actual_amount_paid: 149,
      is_auto_renew: 1,
      is_cancel: 0
    })

    const citiesList = topCities.map(c => ({ en: c, zh: cityMapZh[c] || c }))
    const channelsList = allChannels.map(ch => ({ en: ch, zh: channelMapZh[ch] || ch }))
    const subscriptionTypesList = allSubTypes.map(s => ({ en: s, zh: subMapZh[s] || s }))

    const renderRadarChart = () => {
      if (!radarChartRef.value) return
      if (radarChartInstance) { radarChartInstance.dispose(); radarChartInstance = null }
      const chart = echarts.init(radarChartRef.value, 'dark')
      const norm = (v, max, min = 0) => Math.min(100, Math.max(0, Math.round(((v - min) / (max - min)) * 100)))

      const myValues = [
        norm(form.value.tenure_months, 120),
        norm(form.value.actual_amount_paid, 1800),
        norm(form.value.payment_plan_days, 410),
        form.value.is_auto_renew ? 100 : 15,
        norm(form.value.age, 65, 16)
      ]
      const avgValues = [
        norm(platformBench.value.tenureMonths, 120),
        norm(platformBench.value.actualPaid, 1800),
        norm(platformBench.value.planDays, 410),
        Math.round(platformBench.value.autoRenewRate * 100),
        norm(platformBench.value.age, 65, 16)
      ]

      chart.setOption({
        backgroundColor: 'transparent',
        tooltip: { trigger: 'item', backgroundColor: 'rgba(10,12,18,0.9)', textStyle: { color: '#fff', fontSize: 10 } },
        radar: {
          indicator: [
            { name: '在网时长', max: 100 }, { name: '实付客单', max: 100 },
            { name: '套餐周期', max: 100 }, { name: '自动续费', max: 100 }, { name: '用户年龄', max: 100 }
          ],
          center: ['50%', '50%'], radius: '62%',
          axisName: { color: '#a7a7a7', fontSize: 9 },
          splitArea: { areaStyle: { color: ['rgba(255,255,255,0.01)', 'rgba(255,255,255,0.02)'] } },
          splitLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } },
          axisLine: { lineStyle: { color: 'rgba(255,255,255,0.07)' } }
        },
        series: [{
          type: 'radar',
          data: [
            { value: myValues, name: '模拟订户', areaStyle: { color: 'rgba(29,185,84,0.2)' }, lineStyle: { color: '#34d399', width: 2 }, itemStyle: { color: '#34d399' } },
            { value: avgValues, name: 'KKBox 均值', areaStyle: { color: 'rgba(255,255,255,0.01)' }, lineStyle: { color: 'rgba(255,255,255,0.3)', width: 1, type: 'dashed' }, itemStyle: { color: 'rgba(255,255,255,0.3)' }, symbol: 'none' }
          ]
        }]
      })
      radarChartInstance = chart
    }

    const submitPrediction = async () => {
      loading.value = true
      try {
        const [churnRes, convRes, segRes] = await Promise.all([
          axios.post('/api/predict/churn', {
            age: form.value.age,
            city: form.value.city,
            gender: form.value.gender,
            registered_via: form.value.registered_via,
            payment_plan_days: form.value.payment_plan_days,
            plan_list_price: form.value.plan_list_price,
            actual_amount_paid: form.value.actual_amount_paid,
            is_auto_renew: form.value.is_auto_renew,
            subscription_type: form.value.subscription_type,
            tenure_months: form.value.tenure_months
          }),
          axios.post('/api/predict/conversion', {
            age: form.value.age,
            city: form.value.city,
            gender: form.value.gender,
            registered_via: form.value.registered_via,
            tenure_months: form.value.tenure_months
          }),
          axios.post('/api/predict/segment', {
            tenure_months: form.value.tenure_months,
            actual_amount_paid: form.value.actual_amount_paid,
            payment_plan_days: form.value.payment_plan_days,
            is_auto_renew: form.value.is_auto_renew
          })
        ])
        const newProb = Number(churnRes.data?.churn_risk_probability || 0)
        if (prevChurnProb.value !== null) {
          churnDelta.value = Number(((newProb - prevChurnProb.value) * 100).toFixed(1))
        }
        prevChurnProb.value = newProb
        result.value = { churn: churnRes.data, conversion: convRes.data, segment: segRes.data }
        nextTick(() => setTimeout(() => renderRadarChart(), 50))
      } catch (err) {
        console.error(err)
        alert("预测失败，请确认 FastAPI ML 微服务 (5000端口) 已启动。")
      } finally {
        loading.value = false
      }
    }

    const onPlanTierChange = () => {
      const defaults = {
        'Free/Trial': { days: 7, list: 0, paid: 0 },
        'Monthly Standard': { days: 30, list: 149, paid: 149 },
        'Quarterly/Mid-Term': { days: 90, list: 447, paid: 399 },
        'Semi-Annual': { days: 180, list: 894, paid: 799 },
        'Annual VIP': { days: 365, list: 1788, paid: 1680 }
      }
      const cfg = defaults[form.value.subscription_type]
      if (cfg) {
        form.value.payment_plan_days = cfg.days
        form.value.plan_list_price = cfg.list
        form.value.actual_amount_paid = cfg.paid
      }
    }

    const applyPreset = (key) => {
      if (key === 'loyal') {
        form.value = {
          age: 34, gender: 'female', city: 'City_13', registered_via: 'Channel_7',
          subscription_type: 'Monthly Standard', tenure_months: 72,
          payment_plan_days: 30, plan_list_price: 149, actual_amount_paid: 149,
          is_auto_renew: 1, is_cancel: 0
        }
      } else if (key === 'manual') {
        form.value = {
          age: 24, gender: 'male', city: 'City_5', registered_via: 'Channel_3',
          subscription_type: 'Monthly Standard', tenure_months: 6,
          payment_plan_days: 30, plan_list_price: 149, actual_amount_paid: 149,
          is_auto_renew: 0, is_cancel: 0
        }
      } else if (key === 'trial') {
        form.value = {
          age: 20, gender: 'male', city: 'City_4', registered_via: 'Channel_4',
          subscription_type: 'Free/Trial', tenure_months: 2,
          payment_plan_days: 7, plan_list_price: 0, actual_amount_paid: 0,
          is_auto_renew: 0, is_cancel: 0
        }
      }
      submitPrediction()
    }

    const checkImportedData = () => {
      const stored = localStorage.getItem('sandbox_import_data')
      if (stored) {
        try {
          const d = JSON.parse(stored)
          form.value = {
            age: d.age || 28,
            gender: d.gender || 'male',
            city: d.city || 'City_13',
            registered_via: d.registered_via || 'Channel_9',
            subscription_type: d.subscription_type || 'Monthly Standard',
            tenure_months: d.tenure_days ? Math.max(1, Math.round(d.tenure_days / 30.4375)) : 24,
            payment_plan_days: d.payment_plan_days ?? 30,
            plan_list_price: d.plan_list_price ?? 149,
            actual_amount_paid: d.actual_amount_paid ?? 149,
            is_auto_renew: d.is_auto_renew ?? 0,
            is_cancel: d.is_cancel ?? 0
          }
          localStorage.removeItem('sandbox_import_data')
          prevChurnProb.value = null
          churnDelta.value = null
          submitPrediction()
          return true
        } catch (e) { console.error(e) }
      }
      return false
    }

    const personaTags = computed(() => {
      const tags = []
      if (form.value.is_auto_renew === 1) tags.push('自动续费签约')
      else tags.push('手动单期付费')
      if (form.value.actual_amount_paid >= 500) tags.push('高客单预付VIP')
      else if (form.value.actual_amount_paid === 0) tags.push('0元体验用户')
      if (form.value.tenure_months >= 48) tags.push('4年+资深老客')
      if (form.value.registered_via === 'Channel_7') tags.push('⭐ 高留存渠道7')
      return tags
    })

    const adviceList = computed(() => {
      if (!result.value) return []
      const list = []
      const cp = result.value.churn.churn_risk_probability
      const ap = result.value.conversion.conversion_probability
      if (cp >= 0.7) {
        list.push({ type: 'danger', title: '高危商业流失警报', content: `零泄露 GBDT 预测流失风险达 ${(cp * 100).toFixed(1)}%。建议在账期结束前 7 天推送续费立减券。` })
      }
      if (form.value.is_auto_renew === 0) {
        list.push({ type: 'success', title: '自动续费签约引导', content: `该订户当前为手动续费，结账前签约意愿评估 ${(ap * 100).toFixed(1)}%。开启自动续费可使同类客群流失率从 86.6% 降至 56.0%。` })
      }
      if (form.value.actual_amount_paid >= 500 && form.value.is_auto_renew === 0) {
        list.push({ type: 'info', title: '大额长周期 VIP 到期关怀', content: `单次实付 ${form.value.actual_amount_paid} NTD，属于高客单预付用户，建议提前 30 天派发年卡早鸟续约礼遇。` })
      }
      if (form.value.is_cancel === 1) {
        list.push({ type: 'danger', title: '规则预警：检测到主动退订信号', content: `该特征未输入 ML 分类器（防泄露隔离），但触发业务人工挽留工单，建议 24 小时内回访。` })
      }
      if (list.length === 0) {
        list.push({ type: 'info', title: '商业留存健康·托管运行', content: `订户已开通自动续费且风险可控，维持标准会员权益推送即可。` })
      }
      return list
    })

    const recommendedOffers = computed(() => {
      if (!result.value) return []
      const offers = []
      if (form.value.is_auto_renew === 0) {
        offers.push({ icon: '', name: '绑卡签约自动续费首月立减 30 NTD', tag: '核心转化', desc: '消除手动续费断档摩擦，转化成为月付自动续费中坚群。', match: '98%', color: '#34d399' })
      }
      if (form.value.payment_plan_days >= 180) {
        offers.push({ icon: '', name: '年卡 VIP 续约加赠 30 天无损音质', tag: 'VIP 挽留', desc: '锁定高客单预付用户的次年 LTV，防止大额一次性流失。', match: '95%', color: '#9d50bb' })
      } else {
        offers.push({ icon: '', name: '升级季卡/半年卡 85 折优惠包', tag: '升单增收', desc: '延长订阅周期天数，提升单客客单价与留存存续天数。', match: '91%', color: '#60a5fa' })
      }
      offers.push({ icon: '', name: `定向权益 · ${result.value.segment.cluster_name.split(' ')[0]}`, tag: '分群定制', desc: '基于 K-Means 商业价值质心匹配的差异化运营触达方案。', match: '92%', color: '#f59e0b' })
      return offers
    })

    const handleResize = () => { if (radarChartInstance) radarChartInstance.resize() }
    onMounted(() => {
      loadPlatformBenchmarks()
      const hadImport = checkImportedData()
      if (!hadImport) submitPrediction()
      window.addEventListener('resize', handleResize)
    })
    onActivated(() => { checkImportedData(); nextTick(() => setTimeout(() => { renderRadarChart(); handleResize() }, 150)) })
    onBeforeUnmount(() => { window.removeEventListener('resize', handleResize); if (radarChartInstance) radarChartInstance.dispose() })

    return {
      form, loading, result, churnDelta, platformBench, citiesList, channelsList, subscriptionTypesList,
      adviceList, personaTags, recommendedOffers, radarChartRef, submitPrediction, onPlanTierChange, applyPreset,
      translateRisk, translateLikelihood, translateCity, translateChannel, translateSub, translateGender
    }
  }
}
</script>

<style scoped>
.sandbox-wrapper-page {
  height: 100%;
  width: 100%;
  background: var(--bg-primary);
  border-radius: 8px;
  padding: 0.65rem;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.sandbox-container {
  display: flex;
  height: 100%;
  gap: 0.65rem;
  overflow: hidden;
  flex: 1;
}

.sandbox-column {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  min-height: 0;
  height: 100%;
}

/* Width allocations */
.left-col {
  width: 32%;
}
.mid-col {
  width: 38%;
}
.right-col {
  width: 30%;
}

/* Card wrappers stretching */
.form-card-full {
  display: flex;
  flex-direction: column;
  height: 100%;
  justify-content: flex-start;
  min-height: 0;
  gap: 0.5rem;
}

.preset-bar {
  display: flex;
  align-items: center;
  gap: 5px;
  flex-wrap: wrap;
  flex-shrink: 0;
}

.preset-label {
  font-size: 0.66rem;
  color: #888;
  font-weight: 600;
}

.preset-pill {
  padding: 3px 8px;
  border-radius: 14px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  background: #18181b;
  color: #d0d0d0;
  font-size: 0.64rem;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.2s;
}
.preset-pill.green:hover { border-color: #34d399; color: #34d399; background: rgba(29, 185, 84, 0.12); }
.preset-pill.orange:hover { border-color: #f59e0b; color: #f59e0b; background: rgba(245, 175, 25, 0.12); }
.preset-pill.red:hover { border-color: #f87171; color: #f87171; background: rgba(255, 94, 98, 0.12); }

.delta-badge {
  font-size: 0.66rem;
  font-weight: 800;
  padding: 1px 7px;
  border-radius: 10px;
}
.delta-up { background: rgba(255, 94, 98, 0.18); color: #f87171; }
.delta-down { background: rgba(29, 185, 84, 0.18); color: #34d399; }

.form-scroll-area {
  flex: 1;
  overflow-y: auto;
  padding-right: 4px;
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

/* Scrollbar formatting */
.form-scroll-area::-webkit-scrollbar {
  width: 4px;
}
.form-scroll-area::-webkit-scrollbar-thumb {
  background: rgba(255,255,255,0.08);
  border-radius: 2px;
}

.form-section-box {
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 8px;
  padding: 0.6rem 0.8rem;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.form-section-title {
  font-size: 0.62rem;
  font-weight: 800;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.04);
  padding-bottom: 3px;
  flex-shrink: 0;
}

.form-row-custom {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.6rem;
}

.form-group-custom {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.form-label-custom {
  font-size: 0.58rem;
  font-weight: 600;
  color: var(--text-muted);
}

.spotify-input {
  width: 100%;
  padding: 6px 12px;
  background: #18181b;
  border: 1px solid transparent;
  border-radius: 30px;
  color: #fff;
  font-size: 0.72rem;
  outline: none;
}

.spotify-input.date-input {
  cursor: pointer;
}

.spotify-select-input {
  width: 100%;
  padding: 6px 12px;
  background: #18181b;
  border: 1px solid transparent;
  border-radius: 30px;
  color: #fff;
  font-size: 0.72rem;
  outline: none;
  cursor: pointer;
}

/* Sliders */
.slider-wrapper {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 2px;
}

.spotify-slider {
  flex: 1;
  -webkit-appearance: none;
  height: 3px;
  border-radius: 2px;
  background: #3e3e3e;
  outline: none;
  cursor: pointer;
}

.spotify-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--spotify-green);
  transition: transform 0.1s;
}

.spotify-slider::-webkit-slider-thumb:hover {
  transform: scale(1.2);
}

.slider-value-text {
  font-size: 0.65rem;
  font-weight: 700;
  color: #fff;
  min-width: 55px;
  text-align: right;
}

/* Rating Stars */
.rating-stars-row {
  display: flex;
  align-items: center;
  margin-top: 2px;
}

.star-icon {
  font-size: 1rem;
  color: #3e3e3e;
  cursor: pointer;
  transition: color 0.2s, transform 0.1s;
  margin-right: 3px;
}

.star-icon.active {
  color: var(--spotify-green);
}

.star-icon:hover {
  transform: scale(1.15);
}

.rating-value-text {
  font-size: 0.65rem;
  color: var(--text-secondary);
  margin-left: 6px;
  font-weight: 700;
}

.btn-submit-sandbox {
  flex-shrink: 0;
}

/* Column 2 results */
.predictions-scores-card {
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  gap: 0.4rem;
}

.results-empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 3rem 1rem;
  color: var(--text-muted);
  font-size: 0.72rem;
  text-align: center;
}

.empty-music-icon {
  font-size: 2rem;
  opacity: 0.3;
}

.results-active-panel {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

/* Results boxes */
.prediction-result-box {
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 8px;
  padding: 0.5rem 0.65rem;
  display: flex;
  flex-direction: column;
  gap: 3px;
  flex-shrink: 0;
}

.result-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.result-box-title {
  font-size: 0.6rem;
  color: var(--text-secondary);
  font-weight: 600;
}

.result-box-badge {
  font-size: 0.68rem;
  font-weight: 800;
}

.result-progress-track {
  height: 5px;
  background: rgba(255, 255, 255, 0.04);
  border-radius: 3px;
  overflow: hidden;
}

.result-progress-fill {
  height: 100%;
  border-radius: 3px;
  transition: width 0.6s cubic-bezier(0.1, 0.8, 0.2, 1);
}

.result-explain-text {
  font-size: 0.52rem;
  line-height: 1.3;
  color: var(--text-muted);
}

/* Vinyl Album Card */
.cluster-album-wrapper {
  background: rgba(255, 255, 255, 0.015) !important;
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 8px;
  padding: 0.45rem 0.65rem;
  display: flex;
  gap: 10px;
  align-items: center;
  flex-shrink: 0;
}

.cluster-cover {
  width: 38px;
  height: 38px;
  background: #2a2a2a;
  border-radius: 4px;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 8px rgba(0,0,0,0.4);
  overflow: hidden;
  flex-shrink: 0;
}

.vinyl-disc {
  position: absolute;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 3px solid #111;
  background: repeating-radial-gradient(circle, #222, #111 2px, #333 4px);
  opacity: 0.15;
}

.cluster-emoji {
  font-size: 1.1rem;
  z-index: 2;
}

.cluster-details {
  display: flex;
  flex-direction: column;
  gap: 1px;
  flex: 1;
}

.cluster-card-title {
  font-size: 0.52rem;
  color: var(--text-muted);
  text-transform: uppercase;
  font-weight: 700;
}

.cluster-name-text {
  font-size: 0.78rem;
  font-weight: 800;
  color: var(--spotify-green);
}

.cluster-desc-text {
  font-size: 0.52rem;
  color: var(--text-secondary);
}

/* Persona Row */
.persona-details-row {
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 8px;
  padding: 0.5rem 0.65rem;
  display: flex;
  gap: 10px;
  align-items: center;
  flex-shrink: 0;
}

.p-avatar-circle {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 4px 8px rgba(0,0,0,0.3);
}

.p-avatar-symbol {
  font-size: 1rem;
  color: #fff;
}

.p-persona-details {
  display: flex;
  flex-direction: column;
  gap: 1px;
  flex: 1;
}

.p-persona-title {
  font-size: 0.7rem;
  font-weight: 800;
  color: #fff;
}

.p-persona-sub {
  font-size: 0.52rem;
  color: var(--text-secondary);
}

.p-persona-tags-row {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
  margin-top: 2px;
}

.p-tag-badge {
  font-size: 0.5rem;
  font-weight: 700;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 10px;
  padding: 1px 6px;
  color: #fff;
}

/* Radar Chart Card (fills bottom of mid-col) */
.radar-chart-card {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding: 0.65rem 0.8rem;
}

.radar-chart-box {
  flex: 1;
  min-height: 0;
  width: 100%;
}

/* Column 3 Benchmarks & Advices */
.benchmark-card {
  flex-shrink: 0;
}

.benchmark-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 4px;
}

.benchmark-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.b-label {
  font-size: 0.58rem;
  color: var(--text-muted);
  font-weight: 700;
}

.b-comparison {
  display: flex;
  align-items: center;
  gap: 6px;
  background: rgba(0, 0, 0, 0.15);
  padding: 4px 8px;
  border-radius: 6px;
  border: 1px solid rgba(255, 255, 255, 0.02);
}

.b-val-input {
  font-size: 0.72rem;
  font-weight: 800;
  color: #fff;
}

.b-divider {
  font-size: 0.52rem;
  color: #555;
  font-weight: 700;
}

.b-val-avg {
  font-size: 0.65rem;
  color: var(--text-secondary);
}

.b-status-badge {
  font-size: 0.52rem;
  font-weight: 800;
  padding: 1px 6px;
  border-radius: 10px;
  margin-left: auto;
}

.b-status-badge.good {
  background: rgba(29, 185, 84, 0.1);
  color: var(--spotify-green);
}

.b-status-badge.bad {
  background: rgba(255, 94, 98, 0.1);
  color: #f87171;
}

/* Right Advice card */
.advice-card-right {
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  max-height: 180px; /* 控制建议卡片最大高度，留出空间给歌单推荐 */
  min-height: 100px;
}

.advice-box-full {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  gap: 4px;
}

.advice-items-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex: 1;
  overflow-y: auto;
  padding-right: 2px;
}

.advice-items-list::-webkit-scrollbar {
  width: 4px;
}
.advice-items-list::-webkit-scrollbar-thumb {
  background: rgba(255,255,255,0.08);
  border-radius: 2px;
}

.advice-empty-state {
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 1;
  font-size: 0.65rem;
  color: var(--text-muted);
  text-align: center;
}

.advice-sub-item {
  border-left: 3px solid transparent;
  padding: 4px 8px;
  border-radius: 4px;
  background: rgba(255, 255, 255, 0.01);
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.advice-sub-item.danger {
  border-left-color: #f87171;
  background: rgba(255, 94, 98, 0.03);
}

.advice-sub-item.success {
  border-left-color: #34d399;
  background: rgba(29, 185, 84, 0.03);
}

.advice-sub-item.info {
  border-left-color: #60a5fa;
  background: rgba(0, 210, 255, 0.03);
}

.sub-item-badge {
  font-size: 0.55rem;
  font-weight: 800;
}

.danger .sub-item-badge { color: #f87171; }
.success .sub-item-badge { color: #34d399; }
.info .sub-item-badge { color: #60a5fa; }

.sub-item-text {
  font-size: 0.52rem;
  line-height: 1.35;
  color: var(--text-secondary);
  text-align: justify;
}

/* Spotify Targeted Playlist card (Fills bottom of right column) */
.playlist-card-right {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding: 0.6rem 0.8rem;
}

.playlist-items-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: 1;
  overflow-y: auto;
  padding-right: 2px;
}

.playlist-items-list::-webkit-scrollbar {
  width: 4px;
}
.playlist-items-list::-webkit-scrollbar-thumb {
  background: rgba(255,255,255,0.08);
  border-radius: 2px;
}

.playlist-item {
  display: flex;
  gap: 10px;
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 8px;
  padding: 6px 8px;
  align-items: center;
  transition: background 0.2s, transform 0.1s;
}

.playlist-item:hover {
  background: rgba(255, 255, 255, 0.035);
  transform: scale(1.01);
}

.playlist-img-box {
  width: 40px;
  height: 40px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 8px rgba(0,0,0,0.3);
  flex-shrink: 0;
}

.pl-tag {
  font-size: 1.1rem;
}

.playlist-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex: 1;
  min-width: 0;
}

.pl-name-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 4px;
}

.pl-name {
  font-size: 0.7rem;
  font-weight: 800;
  color: #fff;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.pl-badge-tag {
  font-size: 0.48rem;
  font-weight: 800;
  padding: 1px 4px;
  border-radius: 3px;
  white-space: nowrap;
  flex-shrink: 0;
}

.pl-desc {
  font-size: 0.52rem;
  color: var(--text-secondary);
  line-height: 1.35;
  text-align: left;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.pl-match {
  font-size: 0.5rem;
  color: var(--spotify-green);
  font-weight: 700;
  text-align: left;
}

.spinner-tiny {
  width: 10px;
  height: 10px;
  border: 2px solid rgba(0, 0, 0, 0.2);
  border-top-color: #000;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
</style>
