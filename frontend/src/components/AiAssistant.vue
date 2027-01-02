<template>
  <div v-if="open" class="drawer-root">
    <div class="drawer-backdrop" @click="$emit('close')"></div>
    <aside class="ai-drawer" role="dialog" aria-label="DeepInsight 智能分析助手">
      <div class="ai-panel-header">
        <div class="ai-header-left">
          <div class="ai-avatar" aria-hidden="true">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
          </div>
          <div>
            <div class="ai-name">DeepInsight 智能分析助手</div>
            <div class="ai-status">
              <span class="status-dot" :class="{ thinking: isLoading }"></span>
              {{ isLoading ? '分析实时数据中…' : statusLabel }}
            </div>
          </div>
        </div>
        <div class="ai-header-actions">
          <button class="ai-icon-btn" @click="clearHistory" title="清空对话" aria-label="清空对话">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/></svg>
          </button>
          <button class="ai-icon-btn" @click="$emit('close')" title="收起抽屉" aria-label="收起抽屉">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
          </button>
        </div>
      </div>

      <div class="ai-messages" ref="messagesEl">
        <div v-if="messages.length === 0" class="ai-welcome">
          <p class="welcome-title">DeepInsight · KKBox 实时数据代理</p>
          <p class="welcome-sub">支持按需调用大盘 KPI、单样本流失预测与局部归因、以及模型 OOT 评估报告。</p>
          <div class="quick-prompts">
            <button v-for="q in quickPrompts" :key="q" class="quick-prompt-btn" @click="sendQuick(q)">
              <span>{{ q }}</span>
              <span class="arrow">→</span>
            </button>
          </div>
        </div>

        <div v-for="(msg, i) in messages" :key="i" :class="['ai-msg-block', msg.role]">
          <div v-if="msg.role === 'user'" class="user-prompt">{{ msg.content }}</div>
          <div v-else class="assistant-reply">
            <div v-if="msg.tools && msg.tools.length" class="ai-tool-trace">
              <span v-for="(t, idx) in msg.tools" :key="idx" class="tool-pill">
                <span class="tool-dot"></span>
                {{ formatToolName(t.tool) }}<template v-if="t.duration_ms !== undefined"> · {{ t.duration_ms }}ms</template>
              </span>
            </div>
            <div v-if="msg.streaming && !msg.content" class="typing-line">正在检索实时数据并生成洞察…</div>
            <div v-else class="ai-bubble-text md-body" v-html="renderMarkdown(msg.content)"></div>
            <span v-if="msg.streaming && msg.content" class="stream-cursor" aria-hidden="true">▍</span>
          </div>
        </div>
      </div>

      <div class="ai-input-area">
        <textarea
          v-model="inputText"
          class="ai-input"
          placeholder="向 DeepInsight 提问…"
          rows="1"
          @keydown.enter.exact.prevent="sendMessage"
          @input="autoResize"
          ref="inputEl"
          :disabled="isLoading"
        ></textarea>
        <button class="ai-send-btn" @click="sendMessage" :disabled="isLoading || !inputText.trim()" aria-label="发送">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" width="15" height="15">
            <line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/>
          </svg>
        </button>
      </div>
      <div class="ai-footer-note">Function Calling · SSE Streaming · Enter 发送</div>
    </aside>
  </div>
</template>

<script>
import { ref, watch, nextTick } from 'vue'
import axios from 'axios'
import { renderMarkdown } from '../utils/markdown'

export default {
  name: 'AiAssistant',
  props: {
    currentTab: { type: String, default: '' },
    open: { type: Boolean, default: false }
  },
  emits: ['close'],
  setup(props) {
    const isLoading = ref(false)
    const inputText = ref('')
    const messages = ref([])
    const messagesEl = ref(null)
    const inputEl = ref(null)
    const statusLabel = ref('实时数仓已连接')

    watch(() => props.open, (val) => {
      if (val) nextTick(() => inputEl.value?.focus())
    })

    const tabNames = {
      profile: '个人中心',
      analytics: '全平台数据大盘',
      search: '订户画像检索',
      predict: '算法实时预测',
      data: '数据管理'
    }

    const quickPrompts = [
      '分析当前 KKBox 大盘流失与自动续费情况',
      '帮我预测单个高危用户的流失风险与归因',
      '查看流失模型基线对比、OOT 泛化与特征重要性',
      '如何提升手动月付订户的自动续费签约率？'
    ]

    const toolNameMap = {
      get_platform_kpi_summary: '大盘 KPI 查询',
      predict_subscriber_churn: '实时流失预测与归因',
      get_model_evaluation_report: '模型基线与 OOT 报告'
    }

    const formatToolName = (name) => toolNameMap[name] || name
    const clearHistory = () => { messages.value = [] }

    const scrollToBottom = () => {
      nextTick(() => {
        if (messagesEl.value) messagesEl.value.scrollTop = messagesEl.value.scrollHeight
      })
    }

    const autoResize = () => {
      if (inputEl.value) {
        inputEl.value.style.height = 'auto'
        inputEl.value.style.height = Math.min(inputEl.value.scrollHeight, 100) + 'px'
      }
    }

    const sendQuick = (text) => {
      inputText.value = text
      sendMessage()
    }

    const sendMessage = async () => {
      const text = inputText.value.trim()
      if (!text || isLoading.value) return

      const recentHistory = messages.value.slice(-6).map(m => ({ role: m.role, content: m.content }))
      messages.value.push({ role: 'user', content: text })
      inputText.value = ''
      if (inputEl.value) inputEl.value.style.height = 'auto'
      isLoading.value = true
      scrollToBottom()

      const context = tabNames[props.currentTab] || ''
      messages.value.push({ role: 'assistant', content: '', tools: [], streaming: true })
      const msgIdx = messages.value.length - 1

      try {
        const token = localStorage.getItem('authToken')
        const headers = { 'Content-Type': 'application/json', Accept: 'text/event-stream' }
        if (token) headers.Authorization = `Bearer ${token}`

        const resp = await fetch('/api/ai/chat/stream', {
          method: 'POST',
          headers,
          body: JSON.stringify({ message: text, context, history: recentHistory })
        })

        if (!resp.ok || !resp.body) throw new Error(`HTTP ${resp.status}`)

        statusLabel.value = 'Function Calling · 流式响应中'
        const reader = resp.body.getReader()
        const decoder = new TextDecoder('utf-8')
        let buffer = ''
        let currentEvent = 'message'

        while (true) {
          const { value, done } = await reader.read()
          if (done) break
          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split(/\r?\n/)
          buffer = lines.pop() || ''

          for (const rawLine of lines) {
            const line = rawLine.trim()
            if (!line) { currentEvent = 'message'; continue }
            if (line.startsWith('event:')) { currentEvent = line.slice(6).trim(); continue }
            if (!line.startsWith('data:')) continue
            const dataStr = line.slice(5).trim()
            if (!dataStr) continue
            try {
              const payload = JSON.parse(dataStr)
              if (currentEvent === 'tool' && payload.tool) {
                messages.value[msgIdx].tools.push(payload)
              } else if (currentEvent === 'trace' && Array.isArray(payload)) {
                if (messages.value[msgIdx].tools.length === 0) messages.value[msgIdx].tools = payload
              } else if (currentEvent === 'error' && payload.message) {
                messages.value[msgIdx].content = payload.message
              } else if (payload.delta) {
                messages.value[msgIdx].content += payload.delta
              }
              scrollToBottom()
            } catch (_) {}
          }
        }

        if (!messages.value[msgIdx].content) messages.value[msgIdx].content = '抱歉，未能获取回复。'
        statusLabel.value = 'DeepInsight Agent 在线'
      } catch (streamErr) {
        try {
          const res = await axios.post('/api/ai/chat', { message: text, context, history: recentHistory })
          messages.value[msgIdx].content = res.data.reply || res.data.error || '抱歉，未能获取回复。'
          if (Array.isArray(res.data.trace)) messages.value[msgIdx].tools = res.data.trace
          statusLabel.value = res.data.mode === 'local_analytics' ? '本地实数分析引擎' : 'DeepInsight Agent 在线'
        } catch (e) {
          messages.value[msgIdx].content = e.response?.data?.error || '连接 AI 服务失败，请检查后端与 FastAPI 是否正常运行。'
        }
      } finally {
        messages.value[msgIdx].streaming = false
        isLoading.value = false
        scrollToBottom()
      }
    }

    return { isLoading, inputText, messages, messagesEl, inputEl, statusLabel, quickPrompts, formatToolName, clearHistory, sendMessage, sendQuick, autoResize, renderMarkdown }
  }
}
</script>

<style scoped>
.drawer-root {
  position: fixed;
  inset: 0;
  z-index: 9999;
}

.drawer-backdrop {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0.55);
  backdrop-filter: blur(4px);
}

.ai-drawer {
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  width: min(420px, 94vw);
  background: var(--bg-sidebar);
  border-left: 1px solid var(--border-default);
  box-shadow: -16px 0 48px rgba(0, 0, 0, 0.65);
  display: flex;
  flex-direction: column;
}

.ai-panel-header {
  padding: 14px 18px;
  border-bottom: 1px solid var(--border-subtle);
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-shrink: 0;
}

.ai-header-left { display: flex; align-items: center; gap: 10px; }
.ai-avatar {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  background: var(--bg-elevated);
  border: 1px solid var(--border-default);
  color: var(--text-primary);
  display: grid;
  place-items: center;
}
.ai-name { font-size: 13.5px; font-weight: 600; color: var(--text-primary); }
.ai-status { font-size: 11.5px; color: var(--text-muted); display: flex; align-items: center; gap: 6px; margin-top: 1px; }
.status-dot { width: 6px; height: 6px; border-radius: 50%; background: var(--semantic-up); }
.status-dot.thinking { background: var(--semantic-warn); }

.ai-header-actions { display: flex; gap: 4px; }
.ai-icon-btn {
  width: 28px;
  height: 28px;
  border-radius: 7px;
  border: 1px solid transparent;
  background: transparent;
  color: var(--text-muted);
  display: grid;
  place-items: center;
  cursor: pointer;
  transition: all 0.15s;
}
.ai-icon-btn:hover { background: var(--bg-elevated); border-color: var(--border-subtle); color: var(--text-primary); }

.ai-messages {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 18px;
  scrollbar-width: thin;
  scrollbar-color: rgba(255, 255, 255, 0.16) transparent;
}
.ai-messages::-webkit-scrollbar { width: 6px; }
.ai-messages::-webkit-scrollbar-thumb { background: rgba(255, 255, 255, 0.16); border-radius: 999px; }
.ai-messages::-webkit-scrollbar-track { background: transparent; }

.ai-msg-block { min-width: 0; }

.ai-welcome { display: flex; flex-direction: column; gap: 10px; padding-top: 8px; }
.welcome-title { font-size: 15px; font-weight: 600; color: var(--text-primary); }
.welcome-sub { font-size: 12.5px; color: var(--text-muted); line-height: 1.6; }

.quick-prompts { display: flex; flex-direction: column; border-top: 1px solid var(--border-subtle); margin-top: 6px; }
.quick-prompt-btn {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 11px 4px;
  border: none;
  border-bottom: 1px solid var(--border-subtle);
  background: transparent;
  color: var(--text-secondary);
  font-size: 12.5px;
  text-align: left;
  cursor: pointer;
  transition: color 0.15s, padding-left 0.15s;
}
.quick-prompt-btn:hover { color: var(--text-primary); padding-left: 6px; }
.quick-prompt-btn .arrow { color: var(--text-muted); flex-shrink: 0; }

.user-prompt {
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  padding: 10px 12px;
  border-radius: 9px;
  background: var(--bg-elevated);
  border: 1px solid var(--border-subtle);
}

.assistant-reply {
  min-width: 0;
  font-size: 13.5px;
  line-height: 1.7;
  color: var(--text-prose);
}

.ai-tool-trace { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }
.tool-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 11.5px;
  font-family: var(--font-mono);
  color: var(--text-secondary);
  background: var(--bg-surface);
  border: 1px solid var(--border-subtle);
  padding: 3px 8px;
  border-radius: 6px;
}
.tool-dot { width: 5px; height: 5px; border-radius: 50%; background: var(--semantic-up); }

.ai-bubble-text {
  min-width: 0;
  word-break: break-word;
}
.ai-bubble-text :deep(.md-h1),
.ai-bubble-text :deep(.md-h2),
.ai-bubble-text :deep(.md-h3),
.ai-bubble-text :deep(.md-h4) {
  color: var(--text-primary);
  font-weight: 600;
  line-height: 1.4;
  margin: 14px 0 6px;
}
.ai-bubble-text :deep(.md-h1) { font-size: 15.5px; }
.ai-bubble-text :deep(.md-h2) { font-size: 14.5px; padding-bottom: 4px; border-bottom: 1px solid var(--border-subtle); }
.ai-bubble-text :deep(.md-h3) { font-size: 13.5px; }
.ai-bubble-text :deep(.md-h4) { font-size: 13px; color: var(--text-secondary); }
.ai-bubble-text :deep(> :first-child) { margin-top: 0; }
.ai-bubble-text :deep(> :last-child) { margin-bottom: 0; }

.ai-bubble-text :deep(.md-p) { margin: 0 0 8px; }
.ai-bubble-text :deep(.md-list) {
  margin: 4px 0 10px;
  padding-left: 18px;
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.ai-bubble-text :deep(.md-list li) { line-height: 1.65; }
.ai-bubble-text :deep(.md-quote) {
  margin: 8px 0;
  padding: 6px 10px;
  border-left: 2px solid var(--border-strong);
  background: var(--bg-surface);
  color: var(--text-secondary);
  border-radius: 0 6px 6px 0;
}
.ai-bubble-text :deep(.md-hr) {
  border: none;
  border-top: 1px solid var(--border-subtle);
  margin: 12px 0;
}
.ai-bubble-text :deep(.md-table-wrap) {
  width: 100%;
  max-width: 100%;
  overflow-x: auto;
  margin: 8px 0 12px;
  border: 1px solid var(--border-subtle);
  border-radius: 8px;
  background: var(--bg-surface);
  scrollbar-width: thin;
  scrollbar-color: rgba(255, 255, 255, 0.16) transparent;
}
.ai-bubble-text :deep(.md-table-wrap::-webkit-scrollbar) { height: 5px; }
.ai-bubble-text :deep(.md-table-wrap::-webkit-scrollbar-thumb) { background: rgba(255, 255, 255, 0.16); border-radius: 999px; }
.ai-bubble-text :deep(.md-table) {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
  line-height: 1.45;
  font-variant-numeric: tabular-nums;
}
.ai-bubble-text :deep(.md-table th) {
  padding: 7px 9px;
  font-weight: 600;
  color: var(--text-primary);
  background: var(--bg-elevated);
  border-bottom: 1px solid var(--border-default);
  white-space: nowrap;
}
.ai-bubble-text :deep(.md-table td) {
  padding: 6px 9px;
  color: var(--text-prose);
  border-bottom: 1px solid var(--border-subtle);
  vertical-align: top;
  white-space: normal;
  word-break: normal;
  overflow-wrap: break-word;
}
.ai-bubble-text :deep(.md-table td:first-child) { white-space: nowrap; }
.ai-bubble-text :deep(.md-table tbody tr:last-child td) { border-bottom: none; }
.ai-bubble-text :deep(.md-table tbody tr:hover td) { background: rgba(255, 255, 255, 0.025); }

.ai-bubble-text :deep(.md-code-block) {
  margin: 8px 0 10px;
  border: 1px solid var(--border-subtle);
  border-radius: 8px;
  background: var(--bg-surface);
  overflow: hidden;
}
.ai-bubble-text :deep(.md-code-lang) {
  padding: 4px 10px;
  font-size: 10.5px;
  font-family: var(--font-mono);
  color: var(--text-muted);
  border-bottom: 1px solid var(--border-subtle);
  background: var(--bg-elevated);
}
.ai-bubble-text :deep(.md-code-block pre) {
  margin: 0;
  padding: 10px 12px;
  overflow-x: auto;
  font-family: var(--font-mono);
  font-size: 12px;
  line-height: 1.55;
  color: var(--text-primary);
}
.ai-bubble-text :deep(.md-code-block pre code) {
  background: transparent;
  border: none;
  padding: 0;
  font-size: inherit;
}

.ai-bubble-text :deep(strong) { color: var(--text-primary); font-weight: 600; }
.ai-bubble-text :deep(em) { color: var(--text-secondary); }
.ai-bubble-text :deep(a) { color: var(--text-primary); text-decoration: underline; text-underline-offset: 2px; }
.ai-bubble-text :deep(code) {
  background: var(--bg-elevated);
  border: 1px solid var(--border-subtle);
  padding: 1px 5px;
  border-radius: 4px;
  font-family: var(--font-mono);
  font-size: 12px;
}

.typing-line { font-size: 12.5px; color: var(--text-muted); }
.stream-cursor {
  display: inline-block;
  color: var(--text-primary);
  margin-left: 2px;
  animation: cursor-blink 1s steps(2, start) infinite;
}
@keyframes cursor-blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.15; }
}

.ai-input-area {
  display: flex;
  align-items: flex-end;
  gap: 8px;
  padding: 12px 16px 8px;
  border-top: 1px solid var(--border-subtle);
  flex-shrink: 0;
}

.ai-input {
  flex: 1;
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  border-radius: 10px;
  color: var(--text-primary);
  font-size: 13px;
  padding: 9px 12px;
  resize: none;
  line-height: 1.5;
  max-height: 100px;
  outline: none;
}
.ai-input:focus { border-color: var(--border-strong); }
.ai-input::placeholder { color: var(--text-muted); }

.ai-send-btn {
  width: 36px;
  height: 36px;
  border-radius: 9px;
  background: var(--accent-solid);
  color: var(--accent-solid-text);
  border: none;
  cursor: pointer;
  display: grid;
  place-items: center;
  flex-shrink: 0;
}
.ai-send-btn:disabled { opacity: 0.3; cursor: not-allowed; }

.ai-footer-note {
  text-align: center;
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: var(--text-muted);
  padding: 2px 0 12px;
  flex-shrink: 0;
}
</style>
