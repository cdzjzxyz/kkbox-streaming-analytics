<template>
  <div class="scrollable-page">
    <div class="dashboard-grid">
      <div class="vis-card status-group-card" style="grid-column: span 12; padding: 0.8rem 1.2rem; margin-bottom: 0.2rem;">
        <div class="es-status-grid">
          <div class="es-status-item">
            <span class="es-status-emoji"></span>
            <div class="es-status-info">
              <span class="es-status-label">Elasticsearch 真实商业底座</span>
              <span class="es-status-value">spotify_users (WSDM KKBox)</span>
              <span class="es-status-sub-desc">当前检索匹配 {{ totalElements.toLocaleString() }} 名真实订户</span>
            </div>
          </div>
          <div class="es-status-item">
            <span class="es-status-emoji"></span>
            <div class="es-status-info">
              <span class="es-status-label">索引同步状态</span>
              <span class="es-status-value">{{ lastSyncStatus }}</span>
              <span class="es-status-sub-desc">{{ lastSyncDetail }}</span>
            </div>
          </div>
          <div class="es-status-item" style="grid-column: span 2; display: flex; justify-content: space-between; align-items: center;">
            <div style="display: flex; align-items: center; gap: 12px;">
              <span class="es-status-emoji"></span>
              <div class="es-status-info">
                <span class="es-status-label">实时索引运维工具箱</span>
                <span class="es-status-value" style="font-size: 0.65rem; color: var(--text-muted);">调用真实 ES Refresh API 刷新分片缓存与 KKBox CSV 快照导出</span>
              </div>
            </div>
            <div class="toolbox-btn-row" v-if="isAdmin">
              <button class="btn-toolbox" :disabled="maintLoading" @click="runMaintenance('reindex')">刷新索引与缓存</button>
              <button class="btn-toolbox" :disabled="maintLoading" @click="runMaintenance('backup')">导出 CSV 快照</button>
            </div>
            <div v-else style="font-size: 0.65rem; color: var(--text-muted);">仅管理员可执行运维操作</div>
          </div>
        </div>
      </div>

      <div class="vis-card" style="grid-column: span 12;">
        <h3 class="card-title">Elasticsearch 真实 KKBox 全量订户数据管理</h3>
        <div class="filter-bar">
          <div class="form-group search-input-group">
            <label class="form-label">全文检索</label>
            <input type="text" v-model="keyword" class="form-control" placeholder="搜索 ID、msno、城市、渠道或套餐..." @keyup.enter="search" />
          </div>
          <div class="form-group filter-select">
            <label class="form-label">城市区</label>
            <select v-model="city" class="form-control" @change="search">
              <option value="">全部城市区</option>
              <option v-for="c in citiesList" :key="c.en" :value="c.en">{{ c.zh }}</option>
            </select>
          </div>
          <div class="form-group filter-select">
            <label class="form-label">获客渠道</label>
            <select v-model="registeredVia" class="form-control" @change="search">
              <option value="">全部渠道</option>
              <option v-for="ch in channelsList" :key="ch.en" :value="ch.en">{{ ch.zh }}</option>
            </select>
          </div>
          <div class="btn-group">
            <button class="btn-primary" @click="search" style="flex: 1;">搜 索</button>
            <button v-if="isAdmin" class="btn-secondary" @click="openCreateModal" style="flex: 1;">新建订户</button>
            <button v-if="isAdmin" class="btn-secondary glow" @click="triggerImport" style="flex: 1;">{{ importing ? '导入中...' : '导入 CSV' }}</button>
            <input v-if="isAdmin" type="file" ref="fileInput" style="display: none;" accept=".csv" @change="handleImportFile" />
          </div>
        </div>
      </div>

      <div class="vis-card" style="grid-column: span 12;">
        <h3 class="card-title">KKBox 真实商业订户数据明细 (支持列排序与 RBAC 增删改)</h3>
        <div v-if="loading" class="state-message"><div class="loader"></div><span>正在检索 Elasticsearch...</span></div>
        <div v-else-if="users.length === 0" class="state-message no-data"><span>未找到匹配的真实订户记录</span></div>
        <div v-else class="table-wrapper">
          <table class="data-table">
            <thead>
              <tr>
                <th @click="toggleSort('user_id')" class="sortable">订户 ID <span class="sort-arrow">{{ getSortArrow('user_id') }}</span></th>
                <th @click="toggleSort('city')" class="sortable">城市区 <span class="sort-arrow">{{ getSortArrow('city') }}</span></th>
                <th @click="toggleSort('age')" class="sortable">年龄/性别 <span class="sort-arrow">{{ getSortArrow('age') }}</span></th>
                <th @click="toggleSort('registered_via')" class="sortable">获客渠道 <span class="sort-arrow">{{ getSortArrow('registered_via') }}</span></th>
                <th @click="toggleSort('subscription_type')" class="sortable">套餐层级 <span class="sort-arrow">{{ getSortArrow('subscription_type') }}</span></th>
                <th @click="toggleSort('actual_amount_paid')" class="sortable">实付金额 <span class="sort-arrow">{{ getSortArrow('actual_amount_paid') }}</span></th>
                <th @click="toggleSort('payment_plan_days')" class="sortable">套餐周期 <span class="sort-arrow">{{ getSortArrow('payment_plan_days') }}</span></th>
                <th @click="toggleSort('tenure_days')" class="sortable">在网天数 <span class="sort-arrow">{{ getSortArrow('tenure_days') }}</span></th>
                <th @click="toggleSort('is_auto_renew')" class="sortable">自动续费 <span class="sort-arrow">{{ getSortArrow('is_auto_renew') }}</span></th>
                <th @click="toggleSort('subscription_status')" class="sortable">状态 <span class="sort-arrow">{{ getSortArrow('subscription_status') }}</span></th>
                <th v-if="isAdmin">操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="user in users" :key="user.user_id" class="table-row">
                <td class="bold">#{{ user.user_id }}</td>
                <td>{{ translateCity(user.city) }}</td>
                <td>{{ user.age }}岁 / {{ translateGender(user.gender) }}</td>
                <td>{{ translateChannel(user.registered_via) }}</td>
                <td><span class="badge-sub-pill" :class="getSubClass(user.subscription_type)">{{ translateSub(user.subscription_type) }}</span></td>
                <td class="green">{{ user.actual_amount_paid }} NTD</td>
                <td>{{ user.payment_plan_days }} 天</td>
                <td>{{ user.tenure_days }} 天</td>
                <td :class="user.is_auto_renew === 1 ? 'green' : ''">{{ user.is_auto_renew === 1 ? '✓ 是' : '✗ 否' }}</td>
                <td :class="user.is_churn === 1 ? 'red' : 'green'">{{ translateStatus(user.subscription_status) }}</td>
                <td v-if="isAdmin">
                  <div class="action-buttons">
                    <button class="btn-action edit" @click="openEditModal(user)">编辑</button>
                    <button class="btn-action delete" @click="confirmDelete(user)">删除</button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="pagination-container" v-if="users.length > 0">
          <div class="pagination-info">显示第 {{ page * size + 1 }} 到 {{ Math.min((page + 1) * size, totalElements) }} 条，共 {{ totalElements.toLocaleString() }} 条</div>
          <div class="pagination-controls">
            <button class="btn-page" :disabled="page === 0" @click="gotoPage(page - 1)">上一页</button>
            <span class="page-num">第 {{ page + 1 }} 页 / 共 {{ totalPages }} 页</span>
            <button class="btn-page" :disabled="page >= totalPages - 1" @click="gotoPage(page + 1)">下一页</button>
          </div>
        </div>
      </div>
    </div>

    <div class="modal-overlay" v-if="showModal" @click.self="closeModal">
      <div class="modal-card">
        <div class="modal-header">
          <h3>{{ isEditMode ? '编辑 KKBox 订户资料' : '新建订户档案' }}</h3>
          <button class="btn-close" @click="closeModal">&times;</button>
        </div>
        <div class="modal-body">
          <form @submit.prevent="saveUser">
            <div class="form-row">
              <div class="form-group"><label class="form-label">订户 ID</label><input type="text" v-model="form.user_id" class="form-control" :disabled="isEditMode" required /></div>
              <div class="form-group"><label class="form-label">年龄 (16-65)</label><input type="number" v-model.number="form.age" class="form-control" min="16" max="65" required /></div>
            </div>
            <div class="form-row">
              <div class="form-group"><label class="form-label">城市区</label><select v-model="form.city" class="form-control"><option v-for="c in citiesList" :key="c.en" :value="c.en">{{ c.zh }}</option></select></div>
              <div class="form-group"><label class="form-label">性别</label><select v-model="form.gender" class="form-control"><option value="male">男</option><option value="female">女</option></select></div>
            </div>
            <div class="form-row">
              <div class="form-group"><label class="form-label">获客渠道</label><select v-model="form.registered_via" class="form-control"><option v-for="ch in channelsList" :key="ch.en" :value="ch.en">{{ ch.zh }}</option></select></div>
              <div class="form-group"><label class="form-label">套餐层级</label><select v-model="form.subscription_type" class="form-control"><option v-for="s in subList" :key="s.en" :value="s.en">{{ s.zh }}</option></select></div>
            </div>
            <div class="form-row">
              <div class="form-group"><label class="form-label">标价金额 (NTD)</label><input type="number" v-model.number="form.plan_list_price" class="form-control" min="0" required /></div>
              <div class="form-group"><label class="form-label">实付金额 (NTD)</label><input type="number" v-model.number="form.actual_amount_paid" class="form-control" min="0" required /></div>
            </div>
            <div class="form-row">
              <div class="form-group"><label class="form-label">套餐周期 (天)</label><input type="number" v-model.number="form.payment_plan_days" class="form-control" min="0" required /></div>
              <div class="form-group"><label class="form-label">在网天数</label><input type="number" v-model.number="form.tenure_days" class="form-control" min="1" required /></div>
            </div>
            <div class="form-row">
              <div class="form-group"><label class="form-label">自动续费</label><select v-model.number="form.is_auto_renew" class="form-control"><option :value="1">已开启 (1)</option><option :value="0">未开启 (0)</option></select></div>
              <div class="form-group"><label class="form-label">是否流失</label><select v-model.number="form.is_churn" class="form-control"><option :value="0">留存活跃 (0)</option><option :value="1">已流失 (1)</option></select></div>
            </div>
            <button type="submit" class="btn-primary" style="margin-top: 1rem;">提交保存</button>
          </form>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import axios from 'axios'
import {
  translateCity, translateChannel, translateSub, translateGender, translateStatus,
  topCities, allChannels, allSubTypes, cityMapZh, channelMapZh, subMapZh
} from '../utils/mapping'

export default {
  name: 'DataManagement',
  props: { isAdmin: { type: Boolean, default: false } },
  setup() {
    const keyword = ref('')
    const city = ref('')
    const registeredVia = ref('')
    const page = ref(0)
    const size = ref(15)
    const totalElements = ref(0)
    const totalPages = ref(0)
    const users = ref([])
    const loading = ref(false)
    const importing = ref(false)
    const maintLoading = ref(false)
    const lastSyncStatus = ref('实时在线')
    const lastSyncDetail = ref('已连接 Elasticsearch KKBox 索引')
    const sortBy = ref('')
    const sortOrder = ref('asc')
    const showModal = ref(false)
    const isEditMode = ref(false)
    const fileInput = ref(null)

    const defaultForm = () => ({
      user_id: '', msno: 'CUSTOM_RECORD', city: 'City_13', age: 28, gender: 'male',
      registered_via: 'Channel_9', signup_date: '2015-03-31', tenure_days: 730,
      payment_plan_days: 30, subscription_type: 'Monthly Standard',
      plan_list_price: 149, actual_amount_paid: 149, discount_amount: 0,
      is_auto_renew: 1, is_cancel: 0, n_prev_churns: 0, days_between_subs: 0,
      survival_days: 365, is_churn: 0, subscription_status: 'Active'
    })
    const form = ref(defaultForm())

    const citiesList = topCities.map(c => ({ en: c, zh: cityMapZh[c] || c }))
    const channelsList = allChannels.map(ch => ({ en: ch, zh: channelMapZh[ch] || ch }))
    const subList = allSubTypes.map(s => ({ en: s, zh: subMapZh[s] || s }))

    const fetchAllData = async () => {
      loading.value = true
      try {
        const res = await axios.get('/api/users/search', {
          params: { keyword: keyword.value, city: city.value, registeredVia: registeredVia.value, sortBy: sortBy.value || undefined, sortOrder: sortBy.value ? sortOrder.value : undefined, page: page.value, size: size.value }
        })
        users.value = res.data.content || []
        totalElements.value = res.data.totalElements || 0
        totalPages.value = res.data.totalPages || 0
      } catch (e) { console.error(e) }
      finally { loading.value = false }
    }

    const search = () => { page.value = 0; fetchAllData() }
    const gotoPage = (p) => { page.value = p; fetchAllData() }
    const toggleSort = (f) => { sortBy.value === f ? (sortOrder.value = sortOrder.value === 'asc' ? 'desc' : 'asc') : (sortBy.value = f, sortOrder.value = 'asc'); fetchAllData() }
    const getSortArrow = (f) => sortBy.value !== f ? '↕' : (sortOrder.value === 'asc' ? '↑' : '↓')

    const openCreateModal = () => { isEditMode.value = false; form.value = defaultForm(); showModal.value = true }
    const openEditModal = (u) => { isEditMode.value = true; form.value = { ...u }; showModal.value = true }
    const closeModal = () => { showModal.value = false }

    const saveUser = async () => {
      try {
        form.value.discount_amount = Math.max(0, (form.value.plan_list_price || 0) - (form.value.actual_amount_paid || 0))
        form.value.subscription_status = form.value.is_churn === 0 ? 'Active' : 'Churned'
        if (isEditMode.value) await axios.put(`/api/users/${form.value.user_id}`, form.value)
        else await axios.post('/api/users', form.value)
        showModal.value = false
        fetchAllData()
      } catch (err) { alert("操作失败：" + (err.response?.data?.message || err.message)) }
    }

    const confirmDelete = async (u) => {
      if (confirm(`确认删除订户 #${u.user_id} 吗？`)) {
        try { await axios.delete(`/api/users/${u.user_id}`); fetchAllData() }
        catch (e) { alert("删除失败") }
      }
    }

    const triggerImport = () => fileInput.value.click()
    const handleImportFile = async (ev) => {
      const file = ev.target.files[0]; if (!file) return
      const fd = new FormData(); fd.append('file', file)
      importing.value = true
      try { const res = await axios.post('/api/users/import', fd, { headers: { 'Content-Type': 'multipart/form-data' } }); alert(res.data); fetchAllData() }
      catch (err) { alert("导入失败: " + (err.response?.data || err.message)) }
      finally { importing.value = false; ev.target.value = '' }
    }

    const getSubClass = (type) => {
      if (!type) return ''
      if (type.includes('Annual') || type.includes('Semi-Annual')) return 'premium'
      if (type.includes('Free')) return 'free'
      return 'student'
    }

    const runMaintenance = async (action) => {
      maintLoading.value = true
      try {
        if (action === 'reindex') {
          const res = await axios.post('/api/users/maintenance/refresh')
          const data = res.data || {}
          lastSyncStatus.value = `已刷新 (${Number(data.totalDocs || 0).toLocaleString()} 条)`
          lastSyncDetail.value = `${new Date().toLocaleTimeString()} 索引与大盘缓存已同步`
          alert(data.message || '刷新成功！')
          fetchAllData()
        } else if (action === 'backup') {
          const res = await axios.get('/api/users/maintenance/export', { params: { limit: 2000 }, responseType: 'blob' })
          const blob = new Blob([res.data], { type: 'text/csv;charset=utf-8;' })
          const url = window.URL.createObjectURL(blob)
          const link = document.createElement('a')
          link.href = url; link.setAttribute('download', `kkbox_real_users_snapshot_${new Date().toISOString().slice(0, 10)}.csv`)
          document.body.appendChild(link); link.click(); document.body.removeChild(link); window.URL.revokeObjectURL(url)
          lastSyncStatus.value = '快照已导出'
          lastSyncDetail.value = `${new Date().toLocaleTimeString()} 已下载 KKBox CSV 快照`
        }
      } catch (err) { alert('维护失败：' + (err.response?.data?.message || err.message)) }
      finally { maintLoading.value = false }
    }

    onMounted(() => fetchAllData())
    return {
      keyword, city, registeredVia, page, size, totalElements, totalPages, users, loading, importing,
      maintLoading, lastSyncStatus, lastSyncDetail, sortBy, sortOrder, showModal, isEditMode, form,
      citiesList, channelsList, subList, fileInput, search, gotoPage, toggleSort, getSortArrow,
      runMaintenance, openCreateModal, openEditModal, closeModal, saveUser, confirmDelete,
      triggerImport, handleImportFile, translateCity, translateChannel, translateSub, translateGender,
      translateStatus, getSubClass
    }
  }
}
</script>

<style scoped>
/* Elasticsearch Cluster Status Cards */
.es-status-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 0.8rem;
  width: 100%;
}

.es-status-item {
  display: flex;
  align-items: center;
  gap: 12px;
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.03);
  padding: 8px 14px;
  border-radius: 12px;
}

.es-status-emoji {
  font-size: 1.25rem;
  flex-shrink: 0;
}

.es-status-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.es-status-label {
  font-size: 0.58rem;
  color: var(--text-muted);
  font-weight: 700;
  text-transform: uppercase;
}

.es-status-value {
  font-size: 0.72rem;
  font-weight: 800;
  color: #fff;
}

.es-status-sub-desc {
  font-size: 0.52rem;
  color: var(--text-muted);
}

.toolbox-btn-row {
  display: flex;
  gap: 6px;
}

.btn-toolbox {
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: #fff;
  font-size: 0.65rem;
  font-weight: 700;
  padding: 4px 10px;
  border-radius: 20px;
  cursor: pointer;
  transition: all 0.2s ease;
  white-space: nowrap;
}

.btn-toolbox:hover {
  background: var(--spotify-green);
  color: #09090b;
  border-color: var(--spotify-green);
}

.btn-toolbox:active {
  transform: scale(0.95);
}

.status-green {
  color: var(--spotify-green) !important;
}

/* Subscription Type Badges */
.badge-sub-pill {
  padding: 3px 8px;
  border-radius: 20px;
  font-size: 0.68rem;
  font-weight: 800;
  white-space: nowrap;
}

.badge-sub-pill.premium {
  background: rgba(29, 185, 84, 0.08);
  color: var(--spotify-green);
  border: 1px solid rgba(29, 185, 84, 0.25);
}

.badge-sub-pill.free {
  background: rgba(255, 255, 255, 0.04);
  color: var(--text-secondary);
  border: 1px solid rgba(255, 255, 255, 0.06);
}

.badge-sub-pill.student {
  background: rgba(0, 210, 255, 0.08);
  color: #60a5fa;
  border: 1px solid rgba(0, 210, 255, 0.25);
}

.filter-bar {
  display: flex;
  gap: 0.8rem;
  align-items: flex-end;
  flex-wrap: wrap;
  margin-top: 0.5rem;
}

.search-input-group {
  flex: 2;
  min-width: 200px;
  margin-bottom: 0;
}

.filter-select {
  flex: 1;
  min-width: 120px;
  margin-bottom: 0;
}

.btn-group {
  display: flex;
  gap: 0.5rem;
  flex: 2;
  min-width: 250px;
}

.btn-secondary {
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.1);
  color: #fff;
  font-weight: 700;
  padding: 10px 16px;
  border-radius: 30px;
  cursor: pointer;
  font-size: 0.8rem;
  transition: all 0.2s ease;
}

.btn-secondary:hover {
  background: rgba(255, 255, 255, 0.1);
  border-color: rgba(255, 255, 255, 0.2);
}

.btn-secondary.glow:hover {
  box-shadow: 0 0 15px rgba(29, 185, 84, 0.15);
  border-color: var(--spotify-green);
}

/* Data Table Styles */
.table-wrapper {
  width: 100%;
  overflow-x: auto;
  margin-top: 0.5rem;
  border: 1px solid rgba(255, 255, 255, 0.04);
  border-radius: 12px;
  background: rgba(0, 0, 0, 0.2);
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
  font-size: 0.78rem;
}

.data-table th, .data-table td {
  padding: 0.7rem 0.9rem;
  border-bottom: 1px solid rgba(255, 255, 255, 0.04);
  white-space: nowrap;
}

.data-table th {
  background: rgba(255, 255, 255, 0.02);
  color: var(--text-secondary);
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.data-table th.sortable {
  cursor: pointer;
  user-select: none;
}

.data-table th.sortable:hover {
  color: #fff;
  background: rgba(255, 255, 255, 0.04);
}

.sort-arrow {
  display: inline-block;
  margin-left: 4px;
  color: var(--spotify-green);
  font-weight: bold;
}

.table-row {
  transition: all 0.2s ease;
}

.table-row:hover {
  background: rgba(255, 255, 255, 0.035);
}

.bold {
  font-weight: 700;
  color: #fff;
}

.badge {
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 0.7rem;
  font-weight: 700;
}

.sub-badge {
  background: rgba(29, 185, 84, 0.12);
  color: var(--spotify-green);
  border: 1px solid rgba(29, 185, 84, 0.2);
}

.red {
  color: #f87171;
  font-weight: bold;
}

.green {
  color: var(--spotify-green);
}

/* Actions styling */
.action-buttons {
  display: flex;
  gap: 0.35rem;
}

.btn-action {
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 0.68rem;
  font-weight: 700;
  border: none;
  cursor: pointer;
  transition: all 0.2s ease;
}

.btn-action.edit {
  background: rgba(0, 210, 255, 0.08);
  color: #60a5fa;
  border: 1px solid rgba(0, 210, 255, 0.2);
}

.btn-action.edit:hover {
  background: #60a5fa;
  color: #09090b;
}

.btn-action.delete {
  background: rgba(255, 94, 98, 0.08);
  color: #f87171;
  border: 1px solid rgba(255, 94, 98, 0.2);
}

.btn-action.delete:hover {
  background: #f87171;
  color: #09090b;
}

/* Pagination Styles */
.pagination-container {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 1rem;
  padding: 0.5rem 0.2rem;
}

.pagination-info {
  font-size: 0.75rem;
  color: var(--text-secondary);
}

.pagination-controls {
  display: flex;
  align-items: center;
  gap: 0.8rem;
}

.btn-page {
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

.btn-page:hover:not(:disabled) {
  background: #3e3e3e;
  color: #fff;
  border-color: transparent;
}

.btn-page:active:not(:disabled) {
  transform: scale(0.95);
}

.btn-page:disabled {
  background: #111114;
  color: #535353;
  cursor: not-allowed;
}

.page-num {
  font-size: 0.72rem;
  color: var(--text-secondary);
}

/* Loading Loader */
.state-message {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 4rem 2rem;
  color: var(--text-secondary);
  gap: 1rem;
  font-size: 0.85rem;
}

.loader {
  width: 28px;
  height: 28px;
  border: 3px stroke rgba(255, 255, 255, 0.1);
  border-top: 3px solid var(--spotify-green);
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}

/* Modal Styling */
.modal-overlay {
  position: fixed;
  top: 0; left: 0; right: 0; bottom: 0;
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(4px);
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  animation: fadeIn 0.25s ease;
}

.modal-card {
  width: 90%;
  max-width: 650px;
  background: #111114;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 12px;
  box-shadow: 0 24px 60px rgba(0, 0, 0, 0.6);
  animation: zoomIn 0.25s cubic-bezier(0.1, 0.8, 0.2, 1);
  max-height: 90vh;
  display: flex;
  flex-direction: column;
}

.modal-header {
  padding: 16px 24px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #111114;
  border-radius: 12px 12px 0 0;
}

.modal-header h3 {
  font-size: 1rem;
  font-weight: 800;
  color: #fff;
}

.btn-close {
  background: none;
  border: none;
  font-size: 1.5rem;
  color: var(--text-muted);
  cursor: pointer;
  transition: color 0.2s;
}

.btn-close:hover {
  color: #fff;
}

.modal-body {
  padding: 1.5rem;
  overflow-y: auto;
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

@keyframes zoomIn {
  from { transform: scale(0.95); opacity: 0; }
  to { transform: scale(1); opacity: 1; }
}
</style>
