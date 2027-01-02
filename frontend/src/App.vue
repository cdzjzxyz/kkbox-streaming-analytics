<template>
  <div class="app-container">
    <!-- Authenticated Obsidian Workbench -->
    <div v-if="isLoggedIn" class="obsidian-shell" :class="{ 'sidebar-collapsed': sidebarCollapsed }">
      <!-- Quiet Left Navigation Rail -->
      <aside class="obsidian-sidebar">
        <div class="brand-row">
          <div class="brand-mark">
            <span class="brand-icon" aria-hidden="true">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                <path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>
              </svg>
            </span>
            <span>KKBox Pulse</span>
          </div>
          <span class="brand-ver">v2.0</span>
        </div>

        <div class="nav-group">
          <div class="nav-section">分析工作区</div>
          <button
            v-for="tab in visibleTabs"
            :key="tab.id"
            :class="['rail-btn', { active: currentTab === tab.id }]"
            @click="switchTab(tab.id)"
          >
            <svg v-if="tab.id === 'analytics'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>
            <svg v-else-if="tab.id === 'search'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
            <svg v-else-if="tab.id === 'predict'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>
            <svg v-else-if="tab.id === 'profile'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
            <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M21 12c0 1.66-4 3-9 3s-9-1.34-9-3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/></svg>
            <span>{{ tab.shortName }}</span>
          </button>
        </div>

        <div class="sidebar-spacer"></div>

        <div class="sidebar-footer">
          <button class="rail-action" :class="{ active: aiOpen }" @click="aiOpen = !aiOpen">
            <span class="rail-action-left">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
              DeepInsight AI
            </span>
            <span class="rail-tag">SSE</span>
          </button>

          <div class="account-row">
            <div class="account-meta">
              <span class="pulse-dot"></span>
              <span class="account-name">{{ currentUser }}</span>
              <span v-if="isAdmin" class="role-tag">Admin</span>
            </div>
            <button class="logout-icon-btn" @click="handleLogout" title="退出登录" aria-label="退出登录">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>
            </button>
          </div>
        </div>
      </aside>

      <!-- Main Workspace -->
      <div class="obsidian-main">
        <header class="obsidian-topbar">
          <div class="topbar-left">
            <button class="top-ghost-btn desktop-only" @click="toggleSidebar" title="折叠 / 展开左侧导航">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="9" y1="3" x2="9" y2="21"/></svg>
            </button>
            <span class="crumb-root">KKBox Analytics</span>
            <span class="crumb-sep">/</span>
            <strong class="crumb-current">{{ currentTabName }}</strong>
          </div>

          <div class="topbar-right">
            <button :class="['top-ghost-btn', { active: aiOpen }]" @click="aiOpen = !aiOpen" title="打开或收起 AI 洞察抽屉">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
              <span>AI 洞察</span>
            </button>
            <button class="top-ghost-btn mobile-only" @click="handleLogout" title="退出登录">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>
            </button>
          </div>
        </header>

        <main class="main-content">
          <keep-alive>
            <component :is="activeComponent" v-bind="componentProps" :key="currentTab" />
          </keep-alive>
        </main>
      </div>

      <!-- On-Demand Slide-Over AI Assistant Drawer -->
      <AiAssistant :currentTab="currentTab" :open="aiOpen" @close="aiOpen = false" />
    </div>

    <!-- Login & Register View -->
    <LoginRegister v-else @login-success="onLoginSuccess" />
  </div>
</template>

<script>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import PlatformAnalytics from './components/PlatformAnalytics.vue'
import UserSearch from './components/UserSearch.vue'
import SmartPrediction from './components/SmartPrediction.vue'
import DataManagement from './components/DataManagement.vue'
import LoginRegister from './components/LoginRegister.vue'
import PersonalProfile from './components/PersonalProfile.vue'
import AiAssistant from './components/AiAssistant.vue'
import DwGovernance from './components/DwGovernance.vue'

export default {
  name: 'App',
  components: {
    PlatformAnalytics,
    UserSearch,
    SmartPrediction,
    DataManagement,
    LoginRegister,
    PersonalProfile,
    AiAssistant,
    DwGovernance
  },
  setup() {
    const isLoggedIn = ref(localStorage.getItem('isLoggedIn') === 'true' && !!localStorage.getItem('authToken'))
    const currentUser = ref(localStorage.getItem('currentUser') || '')
    const userRole = ref(localStorage.getItem('userRole') || '')
    const currentTab = ref('analytics')
    const aiOpen = ref(false)
    const sidebarCollapsed = ref(false)
    const externalProfileId = ref('')

    const isAdmin = computed(() => userRole.value === 'ADMIN')

    const componentProps = computed(() => {
      const props = {}
      if (currentTab.value === 'data') props.isAdmin = isAdmin.value
      if (currentTab.value === 'profile') {
        props.currentUser = currentUser.value
        props.externalUserId = externalProfileId.value
      }
      return props
    })

    const allTabs = [
      { id: 'analytics', name: '全平台数据大盘', shortName: '数据大盘', adminOnly: false },
      { id: 'search', name: '订户画像检索', shortName: '画像检索', adminOnly: false },
      { id: 'predict', name: '算法实时预测', shortName: '流失预测', adminOnly: false },
      { id: 'governance', name: '离线数仓治理看板', shortName: '数仓治理', adminOnly: false },
      { id: 'profile', name: '订户个人中心', shortName: '个人画像', adminOnly: false },
      { id: 'data', name: 'Elasticsearch 数据管理', shortName: '数据管理', adminOnly: true }
    ]

    const visibleTabs = computed(() => allTabs.filter(t => !t.adminOnly || isAdmin.value))
    const currentTabName = computed(() => allTabs.find(t => t.id === currentTab.value)?.name || '全平台数据大盘')

    const activeComponent = computed(() => {
      switch (currentTab.value) {
        case 'profile': return PersonalProfile
        case 'analytics': return PlatformAnalytics
        case 'search': return UserSearch
        case 'predict': return SmartPrediction
        case 'governance': return DwGovernance
        case 'data': return DataManagement
        default: return PlatformAnalytics
      }
    })

    const switchTab = (tabId) => {
      currentTab.value = tabId
      setTimeout(() => window.dispatchEvent(new Event('resize')), 120)
    }

    const toggleSidebar = () => {
      sidebarCollapsed.value = !sidebarCollapsed.value
      setTimeout(() => window.dispatchEvent(new Event('resize')), 220)
    }

    const handleSwitchTab = (e) => {
      if (e.detail && e.detail.tab) switchTab(e.detail.tab)
    }

    const handleOpenProfileUser = (e) => {
      if (e.detail && e.detail.userId != null) {
        externalProfileId.value = String(e.detail.userId)
        switchTab('profile')
      }
    }

    const handleAuthExpired = () => handleLogout()

    onMounted(() => {
      window.addEventListener('switch-tab', handleSwitchTab)
      window.addEventListener('open-profile-user', handleOpenProfileUser)
      window.addEventListener('auth-expired', handleAuthExpired)
    })

    onUnmounted(() => {
      window.removeEventListener('switch-tab', handleSwitchTab)
      window.removeEventListener('open-profile-user', handleOpenProfileUser)
      window.removeEventListener('auth-expired', handleAuthExpired)
    })

    const onLoginSuccess = (username, role = 'USER', token = '') => {
      isLoggedIn.value = true
      currentUser.value = username
      userRole.value = role
      currentTab.value = role === 'ADMIN' ? 'analytics' : 'profile'
      localStorage.setItem('isLoggedIn', 'true')
      localStorage.setItem('currentUser', username)
      localStorage.setItem('userRole', role)
      if (token) localStorage.setItem('authToken', token)
    }

    const handleLogout = () => {
      isLoggedIn.value = false
      currentUser.value = ''
      userRole.value = ''
      aiOpen.value = false
      localStorage.removeItem('isLoggedIn')
      localStorage.removeItem('currentUser')
      localStorage.removeItem('userRole')
      localStorage.removeItem('authToken')
    }

    return {
      isLoggedIn,
      currentUser,
      userRole,
      currentTab,
      currentTabName,
      aiOpen,
      sidebarCollapsed,
      visibleTabs,
      activeComponent,
      componentProps,
      isAdmin,
      switchTab,
      toggleSidebar,
      onLoginSuccess,
      handleLogout
    }
  }
}
</script>

<style scoped>
.brand-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 2px 8px;
}
.brand-mark {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  font-size: 14px;
  font-weight: 600;
  letter-spacing: -0.02em;
  color: var(--text-primary);
}
.brand-icon {
  width: 22px;
  height: 22px;
  border-radius: 6px;
  background: var(--text-primary);
  color: var(--bg-canvas);
  display: grid;
  place-items: center;
  flex-shrink: 0;
}
.brand-ver {
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: var(--text-muted);
}

.nav-group { display: flex; flex-direction: column; gap: 2px; }
.nav-section {
  font-size: 11px;
  font-weight: 500;
  color: var(--text-muted);
  padding: 0 10px 6px;
}

.rail-btn {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 8px 10px;
  border-radius: 7px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-secondary);
  font-size: 13px;
  font-weight: 450;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
  text-align: left;
}
.rail-btn svg { width: 15px; height: 15px; opacity: 0.65; flex-shrink: 0; }
.rail-btn:hover { background: var(--bg-surface); color: var(--text-primary); }
.rail-btn.active {
  background: var(--bg-elevated);
  border-color: var(--border-subtle);
  color: var(--text-primary);
  font-weight: 500;
}
.rail-btn.active svg { opacity: 1; }

.sidebar-spacer { flex: 1; }

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-top: 12px;
  border-top: 1px solid var(--border-subtle);
}

.rail-action {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 7px 10px;
  border-radius: 7px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-secondary);
  font-size: 12.5px;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
}
.rail-action:hover, .rail-action.active {
  background: var(--bg-elevated);
  border-color: var(--border-subtle);
  color: var(--text-primary);
}
.rail-action-left { display: inline-flex; align-items: center; gap: 8px; }
.rail-action svg { width: 14px; height: 14px; opacity: 0.75; }
.rail-tag { font-family: var(--font-mono); font-size: 10.5px; color: var(--text-muted); }

.account-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 6px 10px 2px;
  gap: 8px;
}
.account-meta { display: inline-flex; align-items: center; gap: 7px; min-width: 0; }
.pulse-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--semantic-up);
  box-shadow: 0 0 8px rgba(52, 211, 153, 0.6);
  flex-shrink: 0;
}
.account-name {
  font-size: 12px;
  color: var(--text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.role-tag {
  font-family: var(--font-mono);
  font-size: 10px;
  padding: 1px 5px;
  border-radius: 4px;
  background: var(--bg-elevated);
  color: var(--text-muted);
}
.logout-icon-btn {
  width: 26px;
  height: 26px;
  border-radius: 6px;
  border: none;
  background: transparent;
  color: var(--text-muted);
  display: grid;
  place-items: center;
  cursor: pointer;
  transition: color 0.15s, background 0.15s;
}
.logout-icon-btn svg { width: 14px; height: 14px; }
.logout-icon-btn:hover { background: var(--bg-surface); color: var(--semantic-down); }

.topbar-left { display: flex; align-items: center; gap: 8px; font-size: 13px; color: var(--text-muted); min-width: 0; }
.crumb-current { color: var(--text-primary); font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.topbar-right { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }

.top-ghost-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 30px;
  padding: 0 10px;
  border-radius: 7px;
  border: 1px solid var(--border-subtle);
  background: transparent;
  color: var(--text-secondary);
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.15s;
  white-space: nowrap;
}
.top-ghost-btn svg { width: 14px; height: 14px; }
.top-ghost-btn:hover, .top-ghost-btn.active {
  background: var(--bg-elevated);
  border-color: var(--border-default);
  color: var(--text-primary);
}

.mobile-only { display: none; }

@media (max-width: 767px) {
  .brand-row, .nav-section, .sidebar-spacer, .sidebar-footer, .desktop-only, .crumb-root, .crumb-sep {
    display: none !important;
  }
  .mobile-only { display: inline-flex; }
  .nav-group { flex-direction: row; width: 100%; justify-content: space-around; gap: 2px; }
  .rail-btn {
    flex: 1;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 2px;
    min-height: 46px;
    padding: 4px 2px;
    font-size: 10.5px;
  }
  .rail-btn svg { width: 16px; height: 16px; }
}
</style>
