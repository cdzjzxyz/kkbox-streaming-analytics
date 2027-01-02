<template>
  <div class="search-page-container">
    <div class="vis-card filter-card">
      <div class="filter-header-row">
        <h3 class="card-title">KKBox 真实商业订户画像搜索引擎 (Elasticsearch)</h3>
        <div class="quick-tags">
          <span :class="['quick-tag', { active: registeredVia === 'Channel_7' && !city && !subscriptionType }]" @click="applyQuickTag('', 'Channel_7', '')">高续费渠道 7</span>
          <span :class="['quick-tag', { active: city === 'City_13' && !registeredVia && !subscriptionType }]" @click="applyQuickTag('City_13', '', '')">核心十三区</span>
          <span :class="['quick-tag', { active: subscriptionType === 'Annual VIP' && !city && !registeredVia }]" @click="applyQuickTag('', '', 'Annual VIP')">年卡 VIP 订户</span>
          <span :class="['quick-tag', { active: subscriptionType === 'Free/Trial' && !city && !registeredVia }]" @click="applyQuickTag('', '', 'Free/Trial')">免费/体验卡</span>
        </div>
      </div>
      <div class="search-inputs-row">
        <div class="search-input-wrapper">
          <span class="search-icon-inside"></span>
          <input type="text" v-model="keyword" class="kkbox-search-input" placeholder="搜索订户 ID、KKBox msno 哈希、套餐层级、城市..." @keyup.enter="fetchUsers" />
        </div>
        <div class="dropdown-wrapper">
          <select v-model="city" class="kkbox-select" @change="fetchUsers">
            <option value="">全部城市区</option>
            <option v-for="c in citiesList" :key="c.en" :value="c.en">{{ c.zh }}</option>
          </select>
        </div>
        <div class="dropdown-wrapper">
          <select v-model="registeredVia" class="kkbox-select" @change="fetchUsers">
            <option value="">全部获客渠道</option>
            <option v-for="ch in channelsList" :key="ch.en" :value="ch.en">{{ ch.zh }}</option>
          </select>
        </div>
        <div class="dropdown-wrapper">
          <select v-model="subscriptionType" class="kkbox-select" @change="fetchUsers">
            <option value="">全部套餐层级</option>
            <option v-for="s in subscriptionTypesList" :key="s.en" :value="s.en">{{ s.zh }}</option>
          </select>
        </div>
        <button class="kkbox-btn-search" @click="fetchUsers">搜 索</button>
        <button class="kkbox-btn-reset" @click="resetFilters" title="清空全部筛选条件">重 置</button>
      </div>
    </div>

    <div class="search-main-grid">
      <div class="vis-card search-list-card">
        <h3 class="card-title">匹配真实订户 (共 {{ totalElements.toLocaleString() }} 名)</h3>
        <div v-if="loading" class="list-state-msg"><div class="spinner-mini"></div><span>正在连接 ES 毫秒检索...</span></div>
        <div v-else-if="users.length === 0" class="list-state-msg empty">未找到匹配的 KKBox 真实订户</div>
        <div v-else class="kkbox-users-list">
          <div v-for="user in users" :key="user.user_id" :class="['kkbox-user-item', { active: selectedUser && selectedUser.user_id === user.user_id }]" @click="selectUser(user)">
            <div class="user-avatar-circle" :style="{ background: getSubColor(user.subscription_type) }">
              <span class="avatar-text">{{ user.user_id }}</span>
            </div>
            <div class="user-item-info">
              <div class="user-item-title">订户 #{{ user.user_id }} ({{ user.is_auto_renew === 1 ? '自动续费' : '手动' }})</div>
              <div class="user-item-sub">{{ translateCity(user.city) }} · {{ user.age }}岁 · 实付 {{ user.actual_amount_paid }} NTD</div>
            </div>
            <span class="user-item-genre-badge" :style="{ color: selectedUser && selectedUser.user_id === user.user_id ? '#000' : getSubColor(user.subscription_type) }">
              {{ translateSub(user.subscription_type) }}
            </span>
          </div>
        </div>

        <div v-if="totalPages > 1" class="pagination-footer">
          <button class="pag-btn" :disabled="page === 0" @click="changePage(page - 1)">◀ 上一页</button>
          <span class="pag-indicator">第 <strong>{{ page + 1 }}</strong> / {{ totalPages }} 页</span>
          <button class="pag-btn" :disabled="page >= totalPages - 1" @click="changePage(page + 1)">下一页 ▶</button>
        </div>
      </div>

      <div class="vis-card search-detail-card">
        <div v-if="!selectedUser" class="detail-empty-state">
          <span class="empty-icon"></span>
          <p>请在左侧列表选择一名真实 KKBox 订户查看 360° 商业画像</p>
        </div>

        <div v-else class="kkbox-profile-panel">
          <div class="profile-hero-banner" :style="{ background: `linear-gradient(180deg, ${getSubColor(selectedUser.subscription_type)}55 0%, #111114 100%)` }">
            <div class="hero-left">
              <div class="hero-avatar" :style="{ background: getSubColor(selectedUser.subscription_type) }">
                <span class="hero-avatar-id">#{{ selectedUser.user_id }}</span>
              </div>
              <div class="hero-info">
                <span class="hero-sub-title">WSDM KKBox 真实商业订户 · msno: {{ (selectedUser.msno || '').slice(0, 14) }}...</span>
                <h1 class="hero-main-title">订户 #{{ selectedUser.user_id }}</h1>
                <p class="hero-stats">入网日期 <strong>{{ selectedUser.signup_date }}</strong> · 获客渠道 <strong>{{ translateChannel(selectedUser.registered_via) }}</strong></p>
              </div>
            </div>
            <div class="hero-right">
              <span class="status-badge" :class="selectedUser.is_churn === 0 ? 'active' : 'inactive'">
                {{ translateStatus(selectedUser.subscription_status) }}
              </span>
              <span class="tier-badge">{{ translateSub(selectedUser.subscription_type) }}</span>
            </div>
          </div>

          <div class="profile-content-split">
            <div class="profile-info-specs">
              <h4 class="section-small-title">360° 真实商业订阅特征</h4>
              <div class="specs-grid">
                <div class="spec-cell"><span class="spec-label">所在城市区</span><span class="spec-val">{{ translateCity(selectedUser.city) }}</span></div>
                <div class="spec-cell"><span class="spec-label">年龄 / 性别</span><span class="spec-val">{{ selectedUser.age }}岁 · {{ translateGender(selectedUser.gender) }}</span></div>
                <div class="spec-cell"><span class="spec-label">账号在网时长</span><span class="spec-val val-green">{{ (selectedUser.tenure_days / 30.4375).toFixed(1) }} 月 ({{ selectedUser.tenure_days }}天)</span></div>
                <div class="spec-cell"><span class="spec-label">实际支付 / 标价</span><span class="spec-val val-green">{{ selectedUser.actual_amount_paid }} / {{ selectedUser.plan_list_price }} NTD</span></div>
                <div class="spec-cell"><span class="spec-label">订阅套餐周期</span><span class="spec-val">{{ selectedUser.payment_plan_days }} 天</span></div>
                <div class="spec-cell"><span class="spec-label">自动续费开关</span><span class="spec-val" :class="selectedUser.is_auto_renew === 1 ? 'val-green' : 'val-pink'">{{ selectedUser.is_auto_renew === 1 ? '✓ 已开启' : '✗ 手动续费' }}</span></div>
                <div class="spec-cell"><span class="spec-label">优惠折扣金额</span><span class="spec-val val-orange">{{ selectedUser.discount_amount }} NTD</span></div>
                <div class="spec-cell"><span class="spec-label">订阅存续时长</span><span class="spec-val">{{ selectedUser.survival_days }} 天</span></div>
              </div>
            </div>

            <div class="profile-predictions-card">
              <div class="predictions-header-row">
                <h4 class="section-small-title" style="margin: 0; border: none; padding: 0;">零泄露实时算法诊断</h4>
                <div style="display: flex; gap: 6px;">
                  <button class="btn-open-profile" @click="openInPersonalProfile">360° 个人大屏</button>
                  <button class="btn-import-sandbox" @click="importToSandbox">导入沙盘推演</button>
                </div>
              </div>
              <div v-if="predicting" class="predicting-loader-inside"><div class="spinner-mini"></div><span>正在调用 FastAPI 实时评分...</span></div>
              <div v-else class="prediction-deck">
                <div class="behavior-index-section">
                  <span class="sub-section-title">订户商业价值子维度</span>
                  <div class="mini-score-grid">
                    <div class="mini-score-box"><span class="m-score-val">{{ loyaltyScore }}/100</span><span class="m-score-label">在网资历分</span></div>
                    <div class="mini-score-box"><span class="m-score-val">{{ arpuScore }}/100</span><span class="m-score-label">客单付费分</span></div>
                    <div class="mini-score-box"><span class="m-score-val">{{ selectedUser.is_auto_renew === 1 ? '100' : '25' }}/100</span><span class="m-score-label">续费稳健分</span></div>
                  </div>
                </div>

                <div class="predict-model-card">
                  <div class="predict-item-bar-box">
                    <div class="p-item-header">
                      <span>零泄露流失风险 ({{ prediction.churn_model_name || 'Random Forest' }})</span>
                      <span class="risk-badge-text" :style="{ color: prediction.risk_level === 'High' ? '#f87171' : '#34d399' }">
                        {{ (prediction.churn_risk_probability * 100).toFixed(1) }}% ({{ translateRisk(prediction.risk_level) }})
                      </span>
                    </div>
                    <div class="predict-progress-track">
                      <div class="predict-progress-fill" :style="{ width: (prediction.churn_risk_probability * 100) + '%', background: prediction.risk_level === 'High' ? '#f87171' : '#34d399' }"></div>
                    </div>
                  </div>

                  <div class="predict-item-bar-box">
                    <div class="p-item-header">
                      <span>预测自动续费签约意愿</span>
                      <span class="prob-badge-text" style="color: #60a5fa;">{{ (prediction.conversion_probability * 100).toFixed(1) }}%</span>
                    </div>
                    <div class="predict-progress-track">
                      <div class="predict-progress-fill" :style="{ width: (prediction.conversion_probability * 100) + '%', background: '#60a5fa' }"></div>
                    </div>
                  </div>
                </div>

                <div class="advice-section-container">
                  <div class="predict-cluster-card-let">
                    <span class="c-card-title">K-Means 商业价值分群</span>
                    <div class="c-card-val-box">
                      <span class="c-card-emoji"></span>
                      <span class="c-card-val">{{ prediction.cluster_name || '诊断中' }}</span>
                    </div>
                  </div>
                  <div class="advice-box">
                    <div class="advice-header-main">定向运营挽留建议</div>
                    <div class="advice-items-list">
                      <div v-for="(item, idx) in retentionAdviceList" :key="idx" class="advice-sub-item" :class="item.type">
                        <span class="sub-item-badge">{{ item.title }}</span>
                        <p class="sub-item-text">{{ item.content }}</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted, computed } from 'vue'
import axios from 'axios'
import {
  translateCity, translateChannel, translateSub, translateGender, translateStatus, translateRisk,
  topCities, allChannels, allSubTypes, cityMapZh, channelMapZh, subMapZh
} from '../utils/mapping'

export default {
  name: 'UserSearch',
  setup() {
    const keyword = ref('')
    const city = ref('')
    const registeredVia = ref('')
    const subscriptionType = ref('')
    const loading = ref(false)
    const users = ref([])
    const selectedUser = ref(null)
    const predicting = ref(false)
    const prediction = ref({ cluster_name: '', churn_risk_probability: 0, risk_level: '', conversion_probability: 0, churn_model_name: '' })
    const page = ref(0)
    const totalPages = ref(0)
    const totalElements = ref(0)

    const citiesList = topCities.map(c => ({ en: c, zh: cityMapZh[c] || c }))
    const channelsList = allChannels.map(ch => ({ en: ch, zh: channelMapZh[ch] || ch }))
    const subscriptionTypesList = allSubTypes.map(s => ({ en: s, zh: subMapZh[s] || s }))

    const fetchUsers = async (resetPage = true) => {
      if (resetPage) page.value = 0
      loading.value = true
      try {
        const res = await axios.get('/api/users/search', {
          params: { keyword: keyword.value, city: city.value, registeredVia: registeredVia.value, subscriptionType: subscriptionType.value, page: page.value, size: 15 }
        })
        users.value = res.data.content || []
        totalPages.value = res.data.totalPages || 0
        totalElements.value = res.data.totalElements || 0
        if (users.value.length > 0) selectUser(users.value[0])
        else selectedUser.value = null
      } catch (err) { console.error(err) }
      finally { loading.value = false }
    }

    const changePage = (p) => { if (p >= 0 && p < totalPages.value) { page.value = p; fetchUsers(false) } }

    const selectUser = async (user) => {
      selectedUser.value = user
      predicting.value = true
      try {
        const [segRes, churnRes, convRes] = await Promise.all([
          axios.post('/api/predict/segment', { tenure_days: user.tenure_days, actual_amount_paid: user.actual_amount_paid, payment_plan_days: user.payment_plan_days, is_auto_renew: user.is_auto_renew }),
          axios.post('/api/predict/churn', { age: user.age, city: user.city, gender: user.gender, registered_via: user.registered_via, payment_plan_days: user.payment_plan_days, plan_list_price: user.plan_list_price, actual_amount_paid: user.actual_amount_paid, is_auto_renew: user.is_auto_renew, subscription_type: user.subscription_type, tenure_days: user.tenure_days }),
          axios.post('/api/predict/conversion', { age: user.age, city: user.city, gender: user.gender, registered_via: user.registered_via, tenure_days: user.tenure_days })
        ])
        prediction.value = {
          cluster_name: segRes.data.cluster_name,
          churn_risk_probability: churnRes.data.churn_risk_probability,
          risk_level: churnRes.data.risk_level,
          churn_model_name: churnRes.data.model_name,
          conversion_probability: convRes.data.conversion_probability
        }
      } catch (e) { console.error(e) }
      finally { predicting.value = false }
    }

    const applyQuickTag = (cTag, chTag, subTag) => {
      city.value = cTag; registeredVia.value = chTag; subscriptionType.value = subTag; keyword.value = ''
      fetchUsers()
    }

    const resetFilters = () => {
      keyword.value = ''
      city.value = ''
      registeredVia.value = ''
      subscriptionType.value = ''
      fetchUsers()
    }

    const getSubColor = (sub) => ({ 'Annual VIP': '#f59e0b', 'Semi-Annual': '#9d50bb', 'Quarterly/Mid-Term': '#60a5fa', 'Monthly Standard': '#34d399', 'Free/Trial': '#f87171' }[sub] || '#34d399')

    const loyaltyScore = computed(() => selectedUser.value ? Math.min(100, Math.max(8, Math.round((selectedUser.value.tenure_days / 2500) * 100))) : 0)
    const arpuScore = computed(() => selectedUser.value ? Math.min(100, Math.max(5, Math.round((selectedUser.value.actual_amount_paid / 1500) * 100))) : 0)

    const retentionAdviceList = computed(() => {
      if (!selectedUser.value) return []
      const u = selectedUser.value
      const list = []
      if (prediction.value.churn_risk_probability >= 0.7) {
        list.push({ type: 'danger', title: '高流失预警干预', content: `预测流失概率 ${(prediction.value.churn_risk_probability * 100).toFixed(1)}%，建议优先触发到期续费补贴。` })
      }
      if (u.is_auto_renew === 0) {
        list.push({ type: 'success', title: '自动续费转化机会', content: `当前未开启自动扣款，建议派发“签约自动续费首月立减 30 NTD”礼遇。` })
      } else {
        list.push({ type: 'info', title: '自动续费稳健基本盘', content: `订户已开启自动扣款，维持正常权益推送与账单提醒即可。` })
      }
      return list
    })

    const importToSandbox = () => {
      if (!selectedUser.value) return
      localStorage.setItem('sandbox_import_data', JSON.stringify(selectedUser.value))
      window.dispatchEvent(new CustomEvent('switch-tab', { detail: { tab: 'predict' } }))
    }

    const openInPersonalProfile = () => {
      if (!selectedUser.value) return
      window.dispatchEvent(new CustomEvent('open-profile-user', { detail: { userId: selectedUser.value.user_id } }))
    }

    onMounted(() => fetchUsers())
    return {
      keyword, city, registeredVia, subscriptionType, loading, users, selectedUser, predicting, prediction,
      citiesList, channelsList, subscriptionTypesList, page, totalPages, totalElements, changePage, loyaltyScore, arpuScore,
      retentionAdviceList, fetchUsers, resetFilters, selectUser, applyQuickTag, getSubColor,
      translateCity, translateChannel, translateSub, translateGender, translateStatus, translateRisk,
      importToSandbox, openInPersonalProfile
    }
  }
}
</script>

<style scoped>
.search-page-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  gap: 0.75rem;
  overflow: hidden;
}

.filter-card {
  padding: 0.8rem 1.2rem !important;
  flex-shrink: 0;
}

.filter-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
}

.quick-tags {
  display: flex;
  gap: 6px;
}

.quick-tag {
  font-size: 0.6rem;
  font-weight: 700;
  padding: 3px 10px;
  border-radius: 12px;
  background: #2a2a2a;
  color: var(--text-secondary);
  cursor: pointer;
  transition: all 0.2s ease;
}

.quick-tag:hover {
  background: #3e3e3e;
  color: #fff;
}

.quick-tag.active {
  background: #34d399;
  color: #000;
}

.kkbox-btn-reset {
  padding: 8px 14px;
  border-radius: 30px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: #18181b;
  color: #c8c8c8;
  font-size: 0.78rem;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.2s;
}

.kkbox-btn-reset:hover {
  background: #333;
  color: #fff;
}

.btn-open-profile {
  background: rgba(0, 210, 255, 0.12);
  color: #60a5fa;
  border: 1px solid rgba(0, 210, 255, 0.35);
  border-radius: 20px;
  padding: 4px 10px;
  font-size: 0.65rem;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.2s;
}

.btn-open-profile:hover {
  background: #60a5fa;
  color: #000;
}

.search-inputs-row {
  display: flex;
  gap: 0.75rem;
  align-items: center;
}

.search-input-wrapper {
  flex: 2;
  position: relative;
  display: flex;
  align-items: center;
}

.search-icon-inside {
  position: absolute;
  left: 12px;
  font-size: 0.75rem;
  color: var(--text-muted);
}

.kkbox-search-input {
  width: 100%;
  padding: 8px 12px 8px 32px;
  background: #18181b;
  border: 1px solid transparent;
  border-radius: 30px;
  color: #fff;
  font-size: 0.82rem;
  outline: none;
  transition: background-color 0.2s, border-color 0.2s;
}

.kkbox-search-input:focus {
  background: #2a2a2a;
  border-color: rgba(255,255,255,0.2);
}

.dropdown-wrapper {
  flex: 1;
}

.kkbox-select {
  width: 100%;
  padding: 8px 12px;
  background: #18181b;
  border: 1px solid transparent;
  border-radius: 30px;
  color: #fff;
  font-size: 0.82rem;
  outline: none;
  cursor: pointer;
  transition: background-color 0.2s;
}

.kkbox-select:focus {
  background: #2a2a2a;
}

.kkbox-btn-search {
  padding: 8px 24px;
  background: var(--kkbox-green);
  color: #000;
  font-weight: 700;
  font-size: 0.82rem;
  border-radius: 30px;
  border: none;
  cursor: pointer;
  transition: background-color 0.2s, transform 0.1s;
}

.kkbox-btn-search:hover {
  background: var(--kkbox-green-hover);
  transform: scale(1.02);
}

.kkbox-btn-search:active {
  transform: scale(0.98);
}

/* Main Grid Layout */
.search-main-grid {
  display: flex;
  gap: 0.75rem;
  flex: 1;
  min-height: 0;
}

.search-list-card {
  width: 38%;
  display: flex;
  flex-direction: column;
}

.search-detail-card {
  width: 62%;
  display: flex;
  flex-direction: column;
}

.list-state-msg {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  flex: 1;
  font-size: 0.75rem;
  color: var(--text-secondary);
}

.list-state-msg.empty {
  color: var(--text-muted);
}

.kkbox-users-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex: 1;
  overflow-y: auto;
  padding-right: 4px;
}

.kkbox-user-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 12px;
  border-radius: 6px;
  cursor: pointer;
  transition: background-color 0.2s;
}

.kkbox-user-item:hover {
  background: rgba(255, 255, 255, 0.05);
}

.kkbox-user-item.active {
  background: rgba(255, 255, 255, 0.12);
}

.user-avatar-circle {
  min-width: 34px;
  width: auto;
  height: 28px;
  padding: 0 7px;
  border-radius: 999px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 8px rgba(0,0,0,0.3);
  flex-shrink: 0;
}
.hero-avatar-id { font-family: 'JetBrains Mono', monospace; font-size: 0.85rem; font-weight: 700; color: #09090b; }

.avatar-text {
  font-size: 0.65rem;
  font-weight: 800;
  color: #000;
}

.user-item-info {
  display: flex;
  flex-direction: column;
  gap: 1px;
  flex: 1;
  min-width: 0;
}

.user-item-title {
  font-size: 0.78rem;
  font-weight: 700;
  color: #fff;
}

.user-item-sub {
  font-size: 0.62rem;
  color: var(--text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.user-item-genre-badge {
  font-size: 0.62rem;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.05);
  flex-shrink: 0;
}

.kkbox-user-item.active .user-item-genre-badge {
  background: var(--kkbox-green);
  color: #000 !important;
}

/* Detail Empty State */
.detail-empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  flex: 1;
  color: var(--text-muted);
  font-size: 0.78rem;
}

.empty-icon {
  font-size: 2rem;
  opacity: 0.5;
}

/* KKBox Profile Panel */
.kkbox-profile-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
}

.profile-hero-banner {
  padding: 1rem 1.25rem;
  border-radius: 12px;
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin-bottom: 0.75rem;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4);
  flex-shrink: 0;
}

.hero-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.hero-avatar {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.8rem;
  box-shadow: 0 6px 16px rgba(0,0,0,0.5);
  flex-shrink: 0;
}

.hero-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.hero-sub-title {
  font-size: 0.58rem;
  font-weight: 700;
  text-transform: uppercase;
  color: #60a5fa;
  display: flex;
  align-items: center;
  gap: 4px;
}

.verified-badge {
  flex-shrink: 0;
}

.hero-main-title {
  font-size: 1.4rem;
  font-weight: 800;
  color: #fff;
  line-height: 1.1;
}

.hero-stats {
  font-size: 0.65rem;
  color: var(--text-secondary);
}

.hero-stats strong {
  color: #fff;
}

.hero-right {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 6px;
}

.status-badge {
  font-size: 0.58rem;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.15);
  text-transform: uppercase;
}

.status-badge.active {
  background: rgba(29, 185, 84, 0.1);
  color: var(--kkbox-green);
  border-color: rgba(29, 185, 84, 0.2);
}

.status-badge.inactive {
  background: rgba(255, 94, 98, 0.1);
  color: #f87171;
  border-color: rgba(255, 94, 98, 0.2);
}

.tier-badge {
  font-size: 0.58rem;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 12px;
  background: #2a2a2a;
  color: #fff;
  border: 1px solid rgba(255, 255, 255, 0.05);
}

/* Profile Content Split */
.profile-content-split {
  display: flex;
  gap: 0.75rem;
  flex: 1;
  min-height: 0;
}

.profile-info-specs {
  width: 50%;
  display: flex;
  flex-direction: column;
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 12px;
  padding: 0.8rem;
  min-height: 0;
}

.profile-predictions-card {
  width: 50%;
  display: flex;
  flex-direction: column;
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 12px;
  padding: 0.8rem;
  min-height: 0;
}

.predictions-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 0.5rem;
  border-bottom: 1px solid rgba(255,255,255,0.04);
  padding-bottom: 4px;
  flex-shrink: 0;
}

.btn-import-sandbox {
  background: var(--kkbox-green);
  color: #000;
  font-size: 0.58rem;
  font-weight: 800;
  padding: 3px 8px;
  border-radius: 20px;
  border: none;
  cursor: pointer;
  transition: all 0.2s ease;
}

.btn-import-sandbox:hover {
  background: var(--kkbox-green-hover);
  transform: scale(1.05);
}

.btn-import-sandbox:active {
  transform: scale(0.95);
}

.section-small-title {
  font-size: 0.72rem;
  font-weight: 800;
  color: #fff;
  margin-bottom: 0.5rem;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  border-bottom: 1px solid rgba(255,255,255,0.04);
  padding-bottom: 4px;
  flex-shrink: 0;
}

.specs-grid {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  flex: 1;
  min-height: 0;
  gap: 2px;
}

.spec-cell {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 3px 0;
  border-bottom: 1px solid rgba(255, 255, 255, 0.02);
}

.spec-cell:last-child {
  border-bottom: none;
}

.spec-label {
  font-size: 0.62rem;
  color: var(--text-muted);
}

.spec-val {
  font-size: 0.68rem;
  font-weight: 700;
  color: #fff;
}

.spec-val.val-green { color: var(--kkbox-green); }
.spec-val.val-pink { color: #f87171; }
.spec-val.val-orange { color: #f59e0b; }

/* Predictions inside detail card */
.predicting-loader-inside {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  flex: 1;
  font-size: 0.65rem;
  color: var(--text-secondary);
}

.prediction-deck {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  flex: 1;
  justify-content: space-between;
  min-height: 0;
}

.predict-item-bar-box {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.p-item-header {
  display: flex;
  justify-content: space-between;
  font-size: 0.62rem;
  color: var(--text-secondary);
}

.risk-badge-text, .prob-badge-text {
  font-weight: 800;
}

.predict-progress-track {
  height: 6px;
  background: rgba(255, 255, 255, 0.04);
  border-radius: 3px;
  overflow: hidden;
}

.predict-progress-fill {
  height: 100%;
  border-radius: 3px;
  transition: width 0.8s cubic-bezier(0.1, 0.8, 0.2, 1);
}

.predict-cluster-card-let {
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(255, 255, 255, 0.04);
  border-radius: 8px;
  padding: 0.5rem 0.75rem;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.c-card-title {
  font-size: 0.55rem;
  color: var(--text-muted);
  text-transform: uppercase;
}

.c-card-val-box {
  display: flex;
  align-items: center;
  gap: 6px;
}

.c-card-emoji {
  font-size: 1rem;
}

.c-card-val {
  font-size: 0.85rem;
  font-weight: 800;
  color: #fff;
}

/* Spinner */
.spinner-mini {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(255,255,255,0.1);
  border-top-color: var(--kkbox-green);
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Behavior Subscore Index */
.behavior-index-section {
  display: flex;
  flex-direction: column;
  gap: 6px;
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 8px;
  padding: 0.6rem 0.8rem;
  flex-shrink: 0;
}

.sub-section-title {
  font-size: 0.52rem;
  color: var(--text-muted);
  text-transform: uppercase;
}

.mini-score-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.4rem;
}

.mini-score-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 6px;
  padding: 6px 0;
}

.m-score-val {
  font-size: 0.75rem;
  font-weight: 900;
  color: #fff;
}

.m-score-label {
  font-size: 0.52rem;
  color: var(--text-muted);
}

/* Grouped Model Card */
.predict-model-card {
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.03);
  border-radius: 8px;
  padding: 0.75rem 0.85rem;
  flex-shrink: 0;
}

/* Bottom Advice Container stretching */
.advice-section-container {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
  flex: 1; /* 撑满纵向空间 */
  min-height: 0;
}

.advice-box {
  border-radius: 8px;
  padding: 0.6rem 0.8rem;
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.03);
  flex: 1; /* 撑满剩下的空间 */
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.advice-header-main {
  font-size: 0.68rem;
  font-weight: 800;
  color: #fff;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  padding-bottom: 4px;
  flex-shrink: 0;
}

.advice-items-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex: 1;
  overflow-y: auto;
  padding-right: 2px;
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
  font-size: 0.58rem;
  font-weight: 800;
}

.danger .sub-item-badge { color: #f87171; }
.success .sub-item-badge { color: #34d399; }
.info .sub-item-badge { color: #60a5fa; }

.sub-item-text {
  font-size: 0.58rem;
  line-height: 1.4;
  color: var(--text-secondary);
  text-align: justify;
}

/* Pagination Footer Styles */
.pagination-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 0.6rem;
  border-top: 1px solid rgba(255, 255, 255, 0.04);
  margin-top: 0.4rem;
  flex-shrink: 0;
}

.pag-btn {
  background: #2a2a2a;
  color: #fff;
  border: none;
  border-radius: 20px;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 6px 14px;
  cursor: pointer;
  transition: all 0.2s ease;
}

.pag-btn:hover:not(:disabled) {
  background: #3e3e3e;
}

.pag-btn:active:not(:disabled) {
  transform: scale(0.95);
}

.pag-btn:disabled {
  background: #111114;
  color: #535353;
  cursor: not-allowed;
}

.pag-indicator {
  font-size: 0.72rem;
  color: var(--text-secondary);
}

.pag-indicator strong {
  color: #fff;
}
</style>
