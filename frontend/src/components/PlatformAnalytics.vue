<template>
  <div class="analytics-wrapper">
    <div class="sub-tab-bar" role="tablist">
      <button
        v-for="sub in subTabs"
        :key="sub.id"
        :class="['sub-tab-item', { active: currentSubTab === sub.id }]"
        @click="switchSubTab(sub.id)"
      >
        {{ sub.name }}
      </button>
    </div>

    <div class="analytics-sub-content">
      <keep-alive>
        <component :is="activeSubComponent" />
      </keep-alive>
    </div>
  </div>
</template>

<script>
import { ref, computed, nextTick, onActivated } from 'vue'
import DashboardHome from './DashboardHome.vue'
import PreferenceAnalysis from './PreferenceAnalysis.vue'
import ChurnWarning from './ChurnWarning.vue'
import SurvivalWinbackAnalysis from './SurvivalWinbackAnalysis.vue'

export default {
  name: 'PlatformAnalytics',
  components: { DashboardHome, PreferenceAnalysis, ChurnWarning, SurvivalWinbackAnalysis },
  setup() {
    const currentSubTab = ref('demographics')
    const subTabs = [
      { id: 'demographics', name: '订户画像与渠道' },
      { id: 'preferences', name: '付费定价与存续' },
      { id: 'churn', name: '流失预警与自动续费' },
      { id: 'survival', name: '生存曲线与回流归因' }
    ]

    const activeSubComponent = computed(() => {
      switch (currentSubTab.value) {
        case 'demographics': return DashboardHome
        case 'preferences': return PreferenceAnalysis
        case 'churn': return ChurnWarning
        case 'survival': return SurvivalWinbackAnalysis
        default: return DashboardHome
      }
    })

    const switchSubTab = (tabId) => {
      currentSubTab.value = tabId
      nextTick(() => setTimeout(() => window.dispatchEvent(new Event('resize')), 100))
    }

    onActivated(() => {
      nextTick(() => setTimeout(() => window.dispatchEvent(new Event('resize')), 80))
    })

    return { currentSubTab, subTabs, activeSubComponent, switchSubTab }
  }
}
</script>

<style scoped>
.analytics-wrapper {
  display: flex;
  flex-direction: column;
  height: 100%;
  gap: 12px;
  overflow: hidden;
  min-width: 0;
}

.sub-tab-bar {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 3px;
  border-radius: 9px;
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  align-self: flex-start;
  flex-shrink: 0;
  max-width: 100%;
  overflow-x: auto;
}

.sub-tab-item {
  padding: 5px 12px;
  border-radius: 7px;
  font-size: 12.5px;
  font-weight: 500;
  color: var(--text-muted);
  cursor: pointer;
  transition: all 0.15s;
  border: none;
  background: transparent;
  white-space: nowrap;
}

.sub-tab-item:hover { color: var(--text-secondary); }

.sub-tab-item.active {
  color: var(--text-primary);
  background: var(--bg-elevated);
  box-shadow: var(--inner-sheen);
}

.analytics-sub-content {
  flex: 1;
  min-height: 0;
  min-width: 0;
  overflow: hidden;
}

@media (max-width: 1024px) {
  .analytics-sub-content {
    overflow-y: auto;
    overflow-x: hidden;
    padding-right: 2px;
  }
}
</style>
