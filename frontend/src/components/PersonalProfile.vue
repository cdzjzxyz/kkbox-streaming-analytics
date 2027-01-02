<template>
  <div class="pp-fullpage">
    <!-- 管理员快捷切换订户预览条 -->
    <div v-if="isAdminAccount" class="admin-preview-bar">
      <div class="apb-left">
        <span class="apb-badge">管理员订户视角预览</span>
        <span class="apb-hint">支持任意切换 50,000 名真实 KKBox 订户的 360° 画像，无需退出重登</span>
      </div>
      <div class="apb-controls">
        <span class="apb-label">订户 ID:</span>
        <input
          v-model="previewInputId"
          type="number"
          min="1"
          max="50000"
          class="apb-input"
          placeholder="1 ~ 50000"
          @keyup.enter="applyPreviewUser"
        />
        <button class="apb-btn apb-btn-primary" @click="applyPreviewUser">查看画像</button>
        <button class="apb-btn" @click="randomPreviewUser">随机抽样</button>
      </div>
    </div>

    <div class="pp-grid">
      <div v-if="loading" class="vis-card" style="grid-column: span 12; grid-row: span 3; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 3rem;">
        <div class="loader"></div>
        <p style="color: #b3b3b3; margin-top: 1rem;">正在加载真实 KKBox 订户 #{{ activeTargetUserId }} 画像...</p>
      </div>

      <template v-else-if="userData">
          <div class="vis-card profile-hero pp-card-flex" style="grid-column: 1 / 4; grid-row: 1 / 4;">
            <div class="hero-top">
              <div class="avatar-glow"><div class="avatar-circle">{{ userInitial }}</div></div>
              <div class="hero-info">
                <div class="hero-id">订户 #{{ userData.user_id }}</div>
                <div class="hero-sub">
                  <span class="tag-country">{{ translateCity(userData.city) }}</span>
                  <span class="tag-age">{{ userData.age }}岁 · {{ translateGender(userData.gender) }}</span>
                </div>
                <div class="hero-status">
                  <span class="status-badge" :class="userData.is_churn === 0 ? 'status-active' : 'status-inactive'">
                    {{ userData.is_churn === 0 ? '● 留存活跃' : '○ 已流失' }}
                  </span>
                  <span class="sub-type">{{ translateSub(userData.subscription_type) }}</span>
                </div>
              </div>
            </div>

            <div class="kpi-grid-2x2">
              <div class="kpi-box"><div class="kpi-icon"></div><div class="kpi-val-lg green">{{ (userData.tenure_days / 30.4375).toFixed(1) }}<small>月</small></div><div class="kpi-lbl">在网时长</div></div>
              <div class="kpi-box"><div class="kpi-icon"></div><div class="kpi-val-lg purple">{{ userData.actual_amount_paid }}<small>NTD</small></div><div class="kpi-lbl">实付金额</div></div>
              <div class="kpi-box"><div class="kpi-icon"></div><div class="kpi-val-lg blue">{{ userData.payment_plan_days }}<small>天</small></div><div class="kpi-lbl">套餐周期</div></div>
              <div class="kpi-box"><div class="kpi-icon"></div><div class="kpi-val-lg orange">{{ userData.survival_days }}<small>天</small></div><div class="kpi-lbl">存续时长</div></div>
            </div>

            <div class="detail-chips">
              <div class="chip"><span class="chip-k">原始哈希 msno</span><span class="chip-v">{{ (userData.msno || '').slice(0, 12) }}...</span></div>
              <div class="chip"><span class="chip-k">获客渠道</span><span class="chip-v accent-green">{{ translateChannel(userData.registered_via) }}</span></div>
              <div class="chip"><span class="chip-k">自动续费</span><span class="chip-v" :class="userData.is_auto_renew === 1 ? 'accent-green' : 'accent-red'">{{ userData.is_auto_renew === 1 ? '✓ 已开启' : '✗ 手动续费' }}</span></div>
              <div class="chip"><span class="chip-k">套餐标价 / 优惠</span><span class="chip-v">{{ userData.plan_list_price }} / -{{ userData.discount_amount }} NTD</span></div>
              <div class="chip" v-if="mlDiag">
                <span class="chip-k">Random Forest 流失风险</span>
                <span class="chip-v" :class="mlDiag.riskLevel === 'High' ? 'accent-red' : 'accent-green'">
                  {{ (mlDiag.churnProb * 100).toFixed(1) }}% ({{ translateRisk(mlDiag.riskLevel) }})
                </span>
              </div>
              <div class="chip" v-if="mlDiag && mlDiag.clusterName">
                <span class="chip-k">K-Means 分群</span>
                <span class="chip-v" style="color: #60a5fa;">{{ mlDiag.clusterName }}</span>
              </div>
              <div class="chip"><span class="chip-k">主动退订 / 历史回流</span><span class="chip-v">{{ userData.is_cancel === 1 ? '已退订' : '未退订' }} · {{ userData.n_prev_churns }} 次</span></div>
              <div class="chip"><span class="chip-k">入网注册日期</span><span class="chip-v">{{ userData.signup_date }}</span></div>
            </div>

            <div class="hero-actions-row">
              <button class="btn-edit-profile" @click="openEditModal">编辑资料</button>
              <button class="btn-sandbox-profile" @click="sendToSandbox">沙盘推演</button>
            </div>
          </div>

          <div class="vis-card pp-card-flex" style="grid-column: 4 / 9; grid-row: 1;">
            <h3 class="card-title">我的商业价值画像 vs KKBox 大盘均值</h3>
            <p class="card-subtitle">基于真实 ES 数值统计归一化对比</p>
            <div ref="radarChartRef" class="pp-chart-fill"></div>
          </div>

          <div class="vis-card pp-card-flex" style="grid-column: 9 / 13; grid-row: 1;">
            <h3 class="card-title">我的指标全平台真实分位排名</h3>
            <p class="card-subtitle">基于 ES Percentiles 聚合计算（共 {{ (globalStats?.totalUsers || 0).toLocaleString() }} 名订户）</p>
            <div class="percentile-list">
              <div class="percentile-row" v-for="item in percentileItems" :key="item.label">
                <div class="pct-label-wrap">
                  <span class="pct-icon">{{ item.icon }}</span>
                  <span class="pct-label">{{ item.label }}</span>
                  <span class="pct-val-raw">{{ item.rawVal }}</span>
                  <span class="pct-badge" :style="{ background: item.color + '22', color: item.color, borderColor: item.color + '44' }">超过{{ item.beatPct }}%</span>
                </div>
                <div class="pct-bar-bg"><div class="pct-bar-fill" :style="{ width: item.beatPct + '%', background: item.color }"></div></div>
              </div>
            </div>
          </div>

          <div class="vis-card pp-card-flex" style="grid-column: 4 / 9; grid-row: 2;">
            <h3 class="card-title">我的核心指标 vs 全平台均值</h3>
            <p class="card-subtitle">绿色=我的数值，紫色=全平台平均</p>
            <div ref="barChartRef" class="pp-chart-fill"></div>
          </div>

          <div class="vis-card pp-card-flex" style="grid-column: 9 / 13; grid-row: 2;">
            <h3 class="card-title">我的年龄在 KKBox 真实分布中的位置</h3>
            <p class="card-subtitle">ES 真实年龄直方图曲线，标注我的位置</p>
            <div ref="ageDistRef" class="pp-chart-fill"></div>
          </div>

          <div class="vis-card profile-tags-card pp-card-flex" style="grid-column: 4 / 7; grid-row: 3;">
            <h3 class="card-title">我的真实商业标签</h3>
            <div class="tag-cloud">
              <span class="tag-item tag-primary">{{ translateSub(userData.subscription_type) }}</span>
              <span class="tag-item">{{ translateChannel(userData.registered_via) }}</span>
              <span class="tag-item" :class="userData.is_churn === 0 ? 'tag-green' : 'tag-red'">{{ userData.is_churn === 0 ? '留存活跃' : '历史流失' }}</span>
              <span class="tag-item" :class="userData.is_auto_renew === 1 ? 'tag-green' : 'tag-red'">{{ userData.is_auto_renew === 1 ? '自动续费' : '手动续费' }}</span>
              <span class="tag-item">{{ translateCity(userData.city) }}</span>
              <span class="tag-item">入网 {{ userData.signup_date }}</span>
            </div>
          </div>

          <div class="vis-card pp-card-flex" style="grid-column: 7 / 10; grid-row: 3;">
            <h3 class="card-title">商业忠诚度综合仪表盘</h3>
            <p class="card-subtitle">综合在网时长、付费与自动续费</p>
            <div ref="gaugeChartRef" class="pp-chart-fill"></div>
          </div>

          <div class="vis-card pp-card-flex" style="grid-column: 10 / 13; grid-row: 3;">
            <h3 class="card-title">订户生命周期速览</h3>
            <p class="card-subtitle">基于真实商业交易记录</p>
            <div class="behavior-table">
              <div class="bt-row" v-for="row in behaviorRows" :key="row.label">
                <span class="bt-label">{{ row.label }}</span>
                <div class="bt-bar-wrap"><div class="bt-bar" :style="{ width: row.pct + '%', background: row.color }"></div></div>
                <span class="bt-value" :style="{ color: row.color }">{{ row.display }}</span>
              </div>
            </div>
          </div>
        </template>

        <div v-else class="vis-card" style="grid-column: span 12; grid-row: span 3; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 3rem;">
          <div style="font-size: 3rem; margin-bottom: 1rem;"></div>
          <p v-if="isAdminAccount" style="color: #f59e0b; font-size: 1.1rem; font-weight: 700;">未找到订户 #{{ activeTargetUserId }}</p>
          <p v-else style="color: #34d399; font-size: 1.1rem; font-weight: 700;">欢迎您，{{ currentUser }}！</p>
          <p v-if="isAdminAccount" style="color: #b3b3b3; margin-top: 0.6rem;">请在上方输入 1 ~ 50000 范围内的真实 KKBox 订户 ID，或点击「随机抽样」。</p>
          <template v-else>
            <p style="color: #b3b3b3; margin-top: 0.6rem;">当前账号为新注册账号，尚未绑定 50,000 真实 KKBox 订户档案。</p>
            <p style="color: #6a6a6a; margin-top: 0.4rem;">可使用数字 ID（1 ~ 50000，演示密码 123456）登录体验真实个人画像，或前往「全平台数据大盘」。</p>
          </template>
        </div>
    </div>

    <Teleport to="body">
      <Transition name="modal-fade">
        <div v-if="showEditModal" class="pp-modal-overlay" @click.self="closeEditModal">
          <div class="pp-modal-card">
            <div class="pp-modal-header">
              <h3>编辑真实订户资料</h3>
              <button class="pp-btn-close" @click="closeEditModal">✕</button>
            </div>
            <div class="pp-modal-body">
              <form @submit.prevent="saveProfile">
                <div class="pp-form-grid">
                  <div class="pp-form-group"><label class="pp-form-label">城市区</label><select v-model="editForm.city" class="pp-form-control"><option v-for="c in cityOptions" :key="c.en" :value="c.en">{{ c.zh }}</option></select></div>
                  <div class="pp-form-group"><label class="pp-form-label">年龄</label><input type="number" v-model.number="editForm.age" class="pp-form-control" min="16" max="65" /></div>
                  <div class="pp-form-group"><label class="pp-form-label">套餐层级</label><select v-model="editForm.subscription_type" class="pp-form-control"><option v-for="s in subOptions" :key="s.en" :value="s.en">{{ s.zh }}</option></select></div>
                  <div class="pp-form-group"><label class="pp-form-label">获客渠道</label><select v-model="editForm.registered_via" class="pp-form-control"><option v-for="ch in channelOptions" :key="ch.en" :value="ch.en">{{ ch.zh }}</option></select></div>
                  <div class="pp-form-group"><label class="pp-form-label">实付金额 (NTD)</label><input type="number" v-model.number="editForm.actual_amount_paid" class="pp-form-control" min="0" /></div>
                  <div class="pp-form-group"><label class="pp-form-label">套餐周期 (天)</label><input type="number" v-model.number="editForm.payment_plan_days" class="pp-form-control" min="0" /></div>
                  <div class="pp-form-group"><label class="pp-form-label">自动续费</label><select v-model.number="editForm.is_auto_renew" class="pp-form-control"><option :value="1">已开启 (1)</option><option :value="0">未开启 (0)</option></select></div>
                  <div class="pp-form-group"><label class="pp-form-label">留存状态</label><select v-model.number="editForm.is_churn" class="pp-form-control"><option :value="0">留存活跃 (0)</option><option :value="1">已流失 (1)</option></select></div>
                </div>
                <button type="submit" class="btn-primary pp-submit-btn" :disabled="saving">{{ saving ? '⏳ 保存中...' : '✓ 保存修改' }}</button>
              </form>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount, onActivated, nextTick } from 'vue'
import axios from 'axios'
import * as echarts from 'echarts'
import {
  translateCity, translateChannel, translateSub, translateGender, translateRisk,
  topCities, allChannels, allSubTypes, cityMapZh, channelMapZh, subMapZh
} from '../utils/mapping'

export default {
  name: 'PersonalProfile',
  props: {
    currentUser: { type: String, default: '' },
    externalUserId: { type: String, default: '' }
  },
  setup(props) {
    const userData = ref(null)
    const globalStats = ref(null)
    const mlDiag = ref(null)
    const loading = ref(true)
    const saving = ref(false)
    const showEditModal = ref(false)
    const editForm = ref({})

    const radarChartRef = ref(null)
    const barChartRef = ref(null)
    const ageDistRef = ref(null)
    const gaugeChartRef = ref(null)
    const charts = []

    const isAdminAccount = computed(() => props.currentUser === 'admin')
    const previewUserId = ref(props.externalUserId || '1')
    const previewInputId = ref(props.externalUserId || '1')
    const activeTargetUserId = computed(() => {
      if (isAdminAccount.value) return String(previewUserId.value || '1')
      if (props.externalUserId) return String(props.externalUserId)
      return props.currentUser
    })
    const userInitial = computed(() => userData.value ? String(userData.value.user_id || '?').slice(-2) : '?')

    const cityOptions = topCities.map(c => ({ en: c, zh: cityMapZh[c] || c }))
    const channelOptions = allChannels.map(ch => ({ en: ch, zh: channelMapZh[ch] || ch }))
    const subOptions = allSubTypes.map(s => ({ en: s, zh: subMapZh[s] || s }))

    const estimatePercentile = (field, val) => {
      const pctMap = globalStats.value?.percentiles?.[field]
      if (pctMap && Object.keys(pctMap).length > 0) {
        const entries = Object.entries(pctMap).map(([k, v]) => [Number(k), Number(v)]).sort((a, b) => a[0] - b[0])
        if (val <= entries[0][1]) return Math.max(1, Math.round(entries[0][0]))
        for (let i = 1; i < entries.length; i++) {
          const [pPrev, vPrev] = entries[i - 1], [pCur, vCur] = entries[i]
          if (val <= vCur) return vCur === vPrev ? Math.round(pCur) : Math.max(1, Math.min(99, Math.round(pPrev + ((val - vPrev) / (vCur - vPrev)) * (pCur - pPrev))))
        }
        return 99
      }
      return 50
    }

    const percentileItems = computed(() => {
      if (!userData.value || !globalStats.value) return []
      const u = userData.value
      return [
        { label: '在网天数', icon: '', field: 'tenure_days', rawVal: u.tenure_days + '天', color: '#34d399' },
        { label: '实付金额', icon: '', field: 'actual_amount_paid', rawVal: u.actual_amount_paid + ' NTD', color: '#60a5fa' },
        { label: '套餐周期', icon: '', field: 'payment_plan_days', rawVal: u.payment_plan_days + '天', color: '#9d50bb' },
        { label: '存续时长', icon: '', field: 'survival_days', rawVal: u.survival_days + '天', color: '#f59e0b' },
        { label: '年龄', icon: '', field: 'age', rawVal: u.age + '岁', color: '#f87171' }
      ].map(item => ({ ...item, beatPct: estimatePercentile(item.field, Number(u[item.field] ?? 0)) }))
    })

    const behaviorRows = computed(() => {
      if (!userData.value) return []
      const u = userData.value
      return [
        { label: '在网月数', display: (u.tenure_days / 30.4375).toFixed(1) + '月', pct: Math.min(100, (u.tenure_days / 3650) * 100), color: '#34d399' },
        { label: '实付金额', display: u.actual_amount_paid + ' NTD', pct: Math.min(100, (u.actual_amount_paid / 1800) * 100), color: '#60a5fa' },
        { label: '套餐周期', display: u.payment_plan_days + '天', pct: Math.min(100, (u.payment_plan_days / 410) * 100), color: '#9d50bb' },
        { label: '存续时长', display: u.survival_days + '天', pct: Math.min(100, (u.survival_days / 820) * 100), color: '#f59e0b' },
        { label: '自动续费', display: u.is_auto_renew === 1 ? '已开启' : '未开启', pct: u.is_auto_renew === 1 ? 100 : 15, color: u.is_auto_renew === 1 ? '#34d399' : '#f87171' }
      ]
    })

    const fetchData = async () => {
      loading.value = true
      mlDiag.value = null
      try {
        const targetId = activeTargetUserId.value
        const [uRes, sRes] = await Promise.all([axios.get(`/api/users/${targetId}`), axios.get('/api/users/stats')])
        userData.value = uRes.data
        globalStats.value = sRes.data
        if (uRes.data) {
          const u = uRes.data
          Promise.all([
            axios.post('/api/predict/churn', {
              age: u.age, city: u.city, gender: u.gender, registered_via: u.registered_via,
              payment_plan_days: u.payment_plan_days, plan_list_price: u.plan_list_price,
              actual_amount_paid: u.actual_amount_paid, is_auto_renew: u.is_auto_renew,
              subscription_type: u.subscription_type, tenure_days: u.tenure_days
            }).catch(() => null),
            axios.post('/api/predict/segment', {
              tenure_days: u.tenure_days, actual_amount_paid: u.actual_amount_paid,
              payment_plan_days: u.payment_plan_days, is_auto_renew: u.is_auto_renew
            }).catch(() => null)
          ]).then(([cRes, segRes]) => {
            if (cRes?.data) {
              mlDiag.value = {
                churnProb: Number(cRes.data.churn_risk_probability || 0),
                riskLevel: cRes.data.risk_level || 'Medium',
                clusterName: segRes?.data?.cluster_name || ''
              }
            }
          })
        }
        await nextTick()
        setTimeout(() => { renderAllCharts(); window.dispatchEvent(new Event('resize')) }, 150)
      } catch (e) { userData.value = null }
      finally { loading.value = false }
    }

    const sendToSandbox = () => {
      if (!userData.value) return
      localStorage.setItem('sandbox_import_data', JSON.stringify(userData.value))
      window.dispatchEvent(new CustomEvent('switch-tab', { detail: { tab: 'predict' } }))
    }

    watch(() => props.externalUserId, (newId) => {
      if (newId) {
        previewInputId.value = String(newId)
        previewUserId.value = String(newId)
        fetchData()
      }
    })

    const applyPreviewUser = () => {
      const cleaned = String(previewInputId.value || '').trim()
      if (!cleaned) return
      previewUserId.value = cleaned
      fetchData()
    }

    const randomPreviewUser = () => {
      const randId = String(Math.floor(Math.random() * 50000) + 1)
      previewInputId.value = randId
      previewUserId.value = randId
      fetchData()
    }

    const renderAllCharts = () => {
      if (!userData.value || !globalStats.value) return
      charts.forEach(c => { try { c.dispose() } catch(e) {} })
      charts.length = 0
      const u = userData.value, ns = globalStats.value.numericStats || {}
      const norm = (f, v) => { const s = ns[f]; return (!s || s.max === s.min) ? 50 : Math.min(100, Math.max(0, Math.round(((v - s.min) / (s.max - s.min)) * 100))) }

      if (radarChartRef.value) {
        const c = echarts.init(radarChartRef.value, 'dark')
        const dims = [
          { name: '在网资历', field: 'tenure_days' }, { name: '实付客单', field: 'actual_amount_paid' },
          { name: '套餐周期', field: 'payment_plan_days' }, { name: '存续时长', field: 'survival_days' },
          { name: '自动续费', field: 'is_auto_renew' }, { name: '年龄', field: 'age' }
        ]
        c.setOption({
          backgroundColor: 'transparent', tooltip: { trigger: 'item' },
          legend: { orient: 'vertical', right: 6, top: 'middle', itemWidth: 10, itemHeight: 8, textStyle: { color: '#b3b3b3', fontSize: 10 }, data: ['我的画像', 'KKBox 均值'] },
          radar: { center: ['40%', '52%'], radius: '58%', axisNameGap: 6, axisName: { color: '#c8c8c8', fontSize: 10 }, indicator: dims.map(d => ({ name: d.name, max: 100 })) },
          series: [{
            type: 'radar',
            data: [
              { value: dims.map(d => norm(d.field, Number(u[d.field] || 0))), name: '我的画像', areaStyle: { color: 'rgba(29,185,84,0.25)' }, lineStyle: { color: '#34d399', width: 2 } },
              { value: dims.map(d => norm(d.field, Number(ns[d.field]?.avg || 0))), name: 'KKBox 均值', areaStyle: { color: 'rgba(157,80,187,0.12)' }, lineStyle: { color: '#9d50bb', width: 1.5, type: 'dashed' } }
            ]
          }]
        })
        charts.push(c)
      }

      if (barChartRef.value) {
        const c = echarts.init(barChartRef.value, 'dark')
        const metrics = [
          { label: '在网(月)', my: Number((u.tenure_days / 30.4375).toFixed(1)), avg: Number(((ns.tenure_days?.avg || 1183) / 30.4375).toFixed(1)) },
          { label: '实付(NTD)', my: u.actual_amount_paid || 0, avg: Number((ns.actual_amount_paid?.avg || 263).toFixed(1)) },
          { label: '周期(天)', my: u.payment_plan_days || 0, avg: Number((ns.payment_plan_days?.avg || 57).toFixed(1)) },
          { label: '存续(天)', my: u.survival_days || 0, avg: Number((ns.survival_days?.avg || 272).toFixed(1)) }
        ]
        c.setOption({
          backgroundColor: 'transparent', tooltip: { trigger: 'axis' },
          legend: { data: ['我的数据', '平台均值'], bottom: 0, textStyle: { color: '#b3b3b3', fontSize: 10 } },
          grid: { top: '8%', bottom: '18%', left: '6%', right: '4%', containLabel: true },
          xAxis: { type: 'category', data: metrics.map(m => m.label), axisLabel: { color: '#b3b3b3', fontSize: 10 } },
          yAxis: { type: 'value', splitLine: { lineStyle: { color: 'rgba(255,255,255,0.05)' } }, axisLabel: { color: '#b3b3b3', fontSize: 9 } },
          series: [
            { name: '我的数据', type: 'bar', data: metrics.map(m => m.my), itemStyle: { color: '#34d399', borderRadius: [5, 5, 0, 0] }, barWidth: '32%' },
            { name: '平台均值', type: 'bar', data: metrics.map(m => m.avg), itemStyle: { color: 'rgba(157,80,187,0.55)', borderRadius: [5, 5, 0, 0] }, barWidth: '32%' }
          ]
        })
        charts.push(c)
      }

      if (gaugeChartRef.value) {
        const c = echarts.init(gaugeChartRef.value, 'dark')
        const score = Math.min(99, Math.max(10, Math.round(norm('tenure_days', u.tenure_days) * 0.4 + (u.is_auto_renew ? 35 : 0) + (u.actual_amount_paid > 0 ? 25 : 0))))
        const color = score >= 70 ? '#34d399' : score >= 45 ? '#f59e0b' : '#f87171'
        const lbl = score >= 70 ? '高价值忠实' : score >= 45 ? '稳健成长' : '流失预警'
        c.setOption({
          backgroundColor: 'transparent',
          series: [{
            type: 'gauge', startAngle: 210, endAngle: -30, min: 0, max: 100, center: ['50%', '58%'], radius: '86%',
            pointer: { show: false },
            progress: { show: true, width: 11, roundCap: true, itemStyle: { color } },
            axisLine: { roundCap: true, lineStyle: { width: 11, color: [[1, 'rgba(255,255,255,0.07)']] } },
            axisTick: { show: false }, splitLine: { show: false }, axisLabel: { show: false }, anchor: { show: false }, title: { show: false },
            detail: { offsetCenter: [0, '0%'], formatter: `{score|${score}}\n{text|${lbl}}`, rich: { score: { fontSize: 24, fontWeight: 'bold', color, lineHeight: 28 }, text: { fontSize: 11, color: '#b3b3b3' } } },
            data: [{ value: score }]
          }]
        })
        charts.push(c)
      }

      if (ageDistRef.value) {
        const c = echarts.init(ageDistRef.value, 'dark')
        const ageHist = globalStats.value.ageHistogram || []
        const points = ageHist.length > 0 ? ageHist.map(b => [Number(b.age), Number(b.count)]) : [[16, 0], [65, 0]]
        const maxCount = points.reduce((m, p) => Math.max(m, p[1]), 100)
        c.setOption({
          backgroundColor: 'transparent', tooltip: { trigger: 'axis' },
          grid: { top: '12%', bottom: '12%', left: '6%', right: '4%', containLabel: true },
          xAxis: { type: 'value', name: '年龄', min: 16, max: 65, axisLabel: { color: '#b3b3b3', fontSize: 9 }, splitLine: { show: false } },
          yAxis: { show: false, max: Math.ceil(maxCount * 1.15) },
          series: [
            { type: 'line', data: points, smooth: 0.35, symbol: 'circle', symbolSize: 4, areaStyle: { color: 'rgba(0,210,255,0.22)' }, lineStyle: { color: '#60a5fa', width: 2 } },
            { type: 'scatter', data: [[u.age, Math.round(maxCount * 0.22)]], symbol: 'circle', symbolSize: 10, itemStyle: { color: '#34d399', borderColor: '#09090b', borderWidth: 2 }, label: { show: true, position: 'top', distance: 8, formatter: `我 · ${u.age}岁`, color: '#34d399', fontSize: 10, fontWeight: 'bold' }, markLine: { silent: true, data: [{ xAxis: u.age }], lineStyle: { color: '#34d399', type: 'dashed' }, label: { show: false } } }
          ]
        })
        charts.push(c)
      }
    }

    const openEditModal = () => { editForm.value = { ...userData.value }; showEditModal.value = true }
    const closeEditModal = () => { showEditModal.value = false }
    const saveProfile = async () => {
      saving.value = true
      try {
        const res = await axios.put(`/api/users/${activeTargetUserId.value}`, editForm.value)
        userData.value = res.data
        showEditModal.value = false
        await nextTick()
        setTimeout(() => renderAllCharts(), 100)
      } catch (err) { alert('保存失败: ' + (err.response?.data?.message || err.message)) }
      finally { saving.value = false }
    }

    const handleResize = () => charts.forEach(c => { try { c.resize() } catch(e) {} })
    onMounted(() => { window.addEventListener('resize', handleResize); fetchData() })
    onActivated(() => { if (userData.value && globalStats.value) nextTick(() => setTimeout(() => { renderAllCharts(); handleResize() }, 120)) })
    onBeforeUnmount(() => { window.removeEventListener('resize', handleResize); charts.forEach(c => { try { c.dispose() } catch(e) {} }) })

    return {
      userData, globalStats, mlDiag, loading, saving, showEditModal, editForm, isAdminAccount,
      previewInputId, activeTargetUserId, applyPreviewUser, randomPreviewUser, sendToSandbox, userInitial,
      percentileItems, behaviorRows, radarChartRef, barChartRef, ageDistRef, gaugeChartRef,
      cityOptions, channelOptions, subOptions, openEditModal, closeEditModal, saveProfile,
      translateCity, translateChannel, translateSub, translateGender, translateRisk
    }
  }
}
</script>

<style scoped>
/* ===== 全屏布局 ===== */
.pp-fullpage {
  height: 100%;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

/* ===== 管理员快捷预览条 ===== */
.admin-preview-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 8px 14px;
  background: linear-gradient(90deg, rgba(29, 185, 84, 0.12), rgba(0, 210, 255, 0.08));
  border: 1px solid rgba(29, 185, 84, 0.25);
  border-radius: 10px;
  flex-shrink: 0;
}
.apb-left { display: flex; align-items: center; gap: 10px; min-width: 0; }
.apb-badge {
  background: rgba(29, 185, 84, 0.2);
  color: #34d399;
  border: 1px solid rgba(29, 185, 84, 0.35);
  padding: 3px 10px;
  border-radius: 20px;
  font-size: 0.74rem;
  font-weight: 700;
  white-space: nowrap;
}
.apb-hint {
  font-size: 0.75rem;
  color: #b3b3b3;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.apb-controls { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
.apb-label { font-size: 0.75rem; color: #c8c8c8; font-weight: 600; white-space: nowrap; }
.apb-input {
  width: 96px;
  padding: 4px 10px;
  background: #111114;
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 16px;
  color: #fff;
  font-size: 0.78rem;
  outline: none;
}
.apb-input:focus { border-color: #34d399; }
.apb-btn {
  padding: 4px 12px;
  border-radius: 16px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: #18181b;
  color: #e0e0e0;
  font-size: 0.74rem;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.2s;
}
.apb-btn:hover { background: #333; color: #fff; }
.apb-btn-primary {
  background: #34d399;
  border-color: #34d399;
  color: #000;
}
.apb-btn-primary:hover { background: #1ed760; color: #000; }

.pp-grid {
  flex: 1;
  display: grid;
  grid-template-columns: repeat(12, 1fr);
  grid-template-rows: 1fr 1fr 1fr;
  gap: 0.65rem;
  min-height: 0;
  height: 100%;
}

/* 卡片内部变 flex 列，让图表填满剩余空间 */
.pp-card-flex {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

/* ECharts 容器自动填满卡片剩余高度 */
.pp-chart-fill {
  flex: 1;
  min-height: 0;
  width: 100%;
}


/* ===== 管理员提示 ===== */
.admin-notice {
  grid-column: span 12;
  text-align: center;
  padding: 4rem 2rem;
  display: flex; flex-direction: column; align-items: center; gap: 1rem;
}
.admin-icon { font-size: 3rem; }
.admin-notice h3 { color: #34d399; font-size: 1.4rem; margin: 0; }
.admin-notice p { color: #b3b3b3; margin: 0; }

/* ===== 用户名片 ===== */
.profile-hero {
  display: flex;
  flex-direction: column;
  gap: 16px;
  overflow-y: auto;      /* 内容过多时内部滚动，不被截断 */
  overflow-x: hidden;
}


.hero-top { display: flex; gap: 16px; align-items: center; }
.avatar-glow {
  width: 68px; height: 68px; flex-shrink: 0;
  border-radius: 50%;
  background: var(--bg-card-hover);
  border: 1.5px solid var(--kkbox-green);
  padding: 3px;
}
.avatar-circle {
  width: 100%; height: 100%; border-radius: 50%;
  background: #111114;
  display: flex; align-items: center; justify-content: center;
  font-size: 1.8rem; font-weight: 900; color: var(--kkbox-green);
}
.hero-id { font-size: 1.3rem; font-weight: 800; color: #fff; }
.hero-sub { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 4px; }
.tag-country, .tag-age {
  font-size: 0.72rem; padding: 2px 8px; border-radius: 20px;
  background: rgba(255,255,255,0.06); color: #c8c8c8;
}
.hero-status { display: flex; align-items: center; gap: 10px; margin-top: 6px; }
.status-badge {
  font-size: 0.72rem; font-weight: 700; padding: 3px 10px;
  border-radius: 20px; white-space: nowrap; flex-shrink: 0;
}
.status-active { background: rgba(29,185,84,0.15); color: #34d399; border: 1px solid rgba(29,185,84,0.3); }
.status-inactive { background: rgba(255,94,98,0.12); color: #f87171; border: 1px solid rgba(255,94,98,0.25); }
.sub-type { font-size: 0.75rem; color: #888; }

/* ===== KPI 2x2 格 ===== */
.kpi-grid-2x2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.kpi-box {
  background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.06);
  border-radius: 12px; padding: 12px; text-align: center;
  transition: transform 0.2s;
}
.kpi-box:hover { transform: translateY(-2px); }
.kpi-icon { font-size: 1.2rem; margin-bottom: 4px; }
.kpi-val-lg { font-size: 1.5rem; font-weight: 800; line-height: 1.1; }
.kpi-val-lg small { font-size: 0.65rem; font-weight: 400; opacity: 0.7; }
.kpi-val-lg.green { color: #34d399; }
.kpi-val-lg.purple { color: #9d50bb; }
.kpi-val-lg.blue { color: #60a5fa; }
.kpi-val-lg.orange { color: #f59e0b; }
.kpi-lbl { font-size: 0.65rem; color: #888; margin-top: 2px; }

/* ===== 详情 Chips ===== */
.detail-chips { display: flex; flex-direction: column; gap: 6px; }
.chip {
  display: flex; justify-content: space-between; align-items: center;
  padding: 6px 10px;
  background: rgba(255,255,255,0.02); border-radius: 8px;
  border: 1px solid rgba(255,255,255,0.04);
  font-size: 0.78rem;
}
.chip-k { color: #666; }
.chip-v { color: #ddd; font-weight: 600; }
.chip-v.accent-green { color: #34d399; }
.chip-v.accent-red { color: #f87171; }

/* ===== 编辑与沙盘按钮 ===== */
.hero-actions-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}
.btn-edit-profile {
  width: 100%; padding: 9px;
  background: linear-gradient(135deg, rgba(29,185,84,0.15), rgba(0,210,255,0.08));
  border: 1px solid rgba(29,185,84,0.3); border-radius: 10px;
  color: #34d399; font-size: 0.8rem; font-weight: 700;
  cursor: pointer; transition: all 0.25s;
}
.btn-sandbox-profile {
  width: 100%; padding: 9px;
  background: rgba(0, 210, 255, 0.12);
  border: 1px solid rgba(0, 210, 255, 0.32); border-radius: 10px;
  color: #60a5fa; font-size: 0.8rem; font-weight: 700;
  cursor: pointer; transition: all 0.25s;
}
.btn-sandbox-profile:hover {
  background: rgba(0, 210, 255, 0.24);
  transform: translateY(-1px);
}
.btn-edit-profile:hover {
  background: linear-gradient(135deg, rgba(29,185,84,0.28), rgba(0,210,255,0.15));
  box-shadow: 0 0 16px rgba(29,185,84,0.3);
  transform: translateY(-1px);
}

/* ===== 百分比排名 ===== */
.percentile-list { display: flex; flex-direction: column; gap: 4px; padding: 2px 0; overflow-y: auto; }
.percentile-list::-webkit-scrollbar { display: none; }
.percentile-list { -ms-overflow-style: none; scrollbar-width: none; }
.percentile-row { display: flex; flex-direction: column; gap: 3px; }
.pct-label-wrap { display: flex; align-items: center; gap: 6px; }
.pct-icon { font-size: 0.88rem; }
.pct-label { font-size: 0.74rem; color: #b3b3b3; flex: 1; }
.pct-val-raw { font-size: 0.7rem; color: #888; }
.pct-bar-bg { width: 100%; height: 5px; background: rgba(255,255,255,0.06); border-radius: 3px; overflow: hidden; }
.pct-bar-fill { height: 100%; border-radius: 3px; transition: width 1.2s cubic-bezier(0.22,1,0.36,1); }
.pct-badge {
  font-size: 0.64rem; font-weight: 700;
  padding: 1px 6px; border-radius: 10px; border: 1px solid;
  white-space: nowrap;
}

/* ===== 行为速览表格 ===== */
.behavior-table { display: flex; flex-direction: column; gap: 9px; padding: 4px 0; }
.bt-row { display: flex; align-items: center; gap: 10px; }
.bt-label { width: 100px; font-size: 0.78rem; color: #b3b3b3; flex-shrink: 0; }
.bt-bar-wrap { flex: 1; height: 8px; background: rgba(255,255,255,0.05); border-radius: 4px; overflow: hidden; }
.bt-bar { height: 100%; border-radius: 4px; transition: width 1s ease; }
.bt-value { width: 55px; text-align: right; font-size: 0.78rem; font-weight: 700; flex-shrink: 0; }

/* ===== 标签云 ===== */
.profile-tags-card { }
.tag-cloud { display: flex; flex-wrap: wrap; gap: 10px; padding: 6px 0; }
.tag-item {
  padding: 6px 14px; border-radius: 20px; font-size: 0.78rem; font-weight: 600;
  background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1);
  color: #c8c8c8; transition: all 0.2s;
}
.tag-item:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,0.3); }
.tag-primary { background: rgba(29,185,84,0.15); border-color: rgba(29,185,84,0.35); color: #34d399; }
.tag-green { background: rgba(29,185,84,0.1); border-color: rgba(29,185,84,0.25); color: #34d399; }
.tag-red { background: rgba(255,94,98,0.1); border-color: rgba(255,94,98,0.25); color: #f87171; }
.tag-accent { background: rgba(245,175,25,0.1); border-color: rgba(245,175,25,0.25); color: #f59e0b; }

/* ===== 卡片小标题 ===== */
.card-subtitle { font-size: 0.72rem; color: #666; margin: -6px 0 6px; }

/* ===== 编辑模态框（teleport 到 body）===== */
.pp-modal-overlay {
  position: fixed; top: 0; left: 0; right: 0; bottom: 0;
  z-index: 9999;
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center;
  padding: 20px;
}
.pp-modal-card {
  background: #111114;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 12px;
  width: 100%; max-width: 700px;
  max-height: 88vh; overflow-y: auto;
  box-shadow: 0 24px 60px rgba(0,0,0,0.6);
  animation: modalSlide 0.25s cubic-bezier(0.1, 0.8, 0.2, 1);
}
@keyframes modalSlide {
  from { opacity: 0; transform: translateY(-20px) scale(0.98); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}
.pp-modal-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 16px 24px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  position: sticky; top: 0;
  background: #111114;
  border-radius: 12px 12px 0 0;
  z-index: 10;
}
.pp-modal-header h3 { margin: 0; font-size: 1rem; color: #fff; font-weight: 700; }
.pp-btn-close {
  width: 28px; height: 28px; border-radius: 50%;
  background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.08);
  color: #888; font-size: 0.9rem; cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: all 0.2s;
}
.pp-btn-close:hover { background: rgba(255,94,98,0.15); color: #f87171; border-color: rgba(255,94,98,0.25); }
.pp-modal-body { padding: 20px 24px 24px; }
.pp-form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 16px; }
.pp-form-group { display: flex; flex-direction: column; gap: 6px; }
.pp-form-label { font-size: 0.75rem; color: #b3b3b3; font-weight: 600; }
.pp-form-control {
  background: #18181b; border: 1px solid transparent;
  border-radius: 20px; color: #fff; padding: 8px 16px; font-size: 0.82rem;
  outline: none; transition: background-color 0.2s;
  -webkit-appearance: none; appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 12 12'%3E%3Cpath fill='%23888' d='M6 8L1 3h10z'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 12px center;
  padding-right: 32px;
}
.pp-form-control:focus { background: #2a2a2a; border-color: transparent; }
.pp-form-control option {
  background: #111114;
  color: #e0e0e0;
  padding: 8px;
}
.pp-form-control option:checked {
  background: var(--kkbox-green);
  color: #000;
}
.pp-submit-btn {
  width: 100%; padding: 10px;
  background: var(--kkbox-green);
  color: #000;
  font-size: 0.88rem; font-weight: 700; border-radius: 30px;
  border: none; cursor: pointer; transition: all 0.2s;
}
.pp-submit-btn:hover {
  background: var(--kkbox-green-hover);
  transform: scale(1.02);
}

/* ===== 模态框 Transition ===== */
.modal-fade-enter-active, .modal-fade-leave-active { transition: opacity 0.25s ease; }
.modal-fade-enter-from, .modal-fade-leave-to { opacity: 0; }
</style>
