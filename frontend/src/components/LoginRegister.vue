<template>
  <div class="login-wrapper">
    <div class="login-card">
      <div class="logo-area">
        <div class="brand-badge" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
            <path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>
          </svg>
        </div>
        <h2>KKBox 流媒体行为与流失预测</h2>
        <p class="subtitle">WSDM KKBox 真实订阅数据集 · 零泄露流失预测工作台</p>
      </div>

      <div class="auth-tabs">
        <button :class="['auth-tab-btn', { active: mode === 'login' }]" @click="mode = 'login'">登录</button>
        <button :class="['auth-tab-btn', { active: mode === 'register' }]" @click="mode = 'register'">注册</button>
      </div>

      <div v-if="message" :class="['alert-message', messageType]">
        {{ message }}
      </div>

      <form v-if="mode === 'login'" @submit.prevent="handleLogin" class="auth-form">
        <div class="form-group">
          <label class="form-label">用户账号</label>
          <input type="text" v-model="loginForm.username" class="form-control" placeholder="请输入账号或订户 ID" required />
        </div>
        <div class="form-group">
          <label class="form-label">登录密码</label>
          <input type="password" v-model="loginForm.password" class="form-control" placeholder="请输入密码" required />
        </div>
        <button type="submit" class="btn-primary auth-submit" :disabled="loading">
          {{ loading ? '身份验证中…' : '安全登录' }}
        </button>

        <div class="demo-fill-row">
          <span class="demo-fill-label">快捷演示填充</span>
          <div class="demo-btns">
            <button type="button" class="demo-fill-btn" @click="fillDemo('admin', 'admin123')">管理员 (admin)</button>
            <button type="button" class="demo-fill-btn" @click="fillDemo('1', '123456')">真实订户 (#1)</button>
          </div>
        </div>
      </form>

      <form v-else @submit.prevent="handleRegister" class="auth-form">
        <div class="form-group">
          <label class="form-label">用户名</label>
          <input type="text" v-model="registerForm.username" class="form-control" placeholder="字母/数字组合，不少于 3 位" required />
        </div>
        <div class="form-group">
          <label class="form-label">电子邮箱</label>
          <input type="email" v-model="registerForm.email" class="form-control" placeholder="example@kkbox-analytics.com" required />
        </div>
        <div class="form-group">
          <label class="form-label">密码</label>
          <input type="password" v-model="registerForm.password" class="form-control" placeholder="设置至少 6 位登录密码" required />
        </div>
        <div class="form-group">
          <label class="form-label">确认密码</label>
          <input type="password" v-model="registerForm.confirmPassword" class="form-control" placeholder="请再次输入密码" required />
        </div>
        <button type="submit" class="btn-primary auth-submit" :disabled="loading">
          {{ loading ? '正在注册…' : '创建账号' }}
        </button>
      </form>

      <div class="auth-footer">
        <span>KKBox Streaming Analytics · Spark 3.1 + Elasticsearch + FastAPI</span>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue'
import axios from 'axios'

export default {
  name: 'LoginRegister',
  emits: ['login-success'],
  setup(props, { emit }) {
    const mode = ref('login')
    const loading = ref(false)
    const message = ref('')
    const messageType = ref('')
    const systemStatus = ref(null)

    const loginForm = ref({ username: '', password: '' })
    const registerForm = ref({ username: '', email: '', password: '', confirmPassword: '' })

    const showMessage = (msg, type = 'error') => {
      message.value = msg
      messageType.value = type
      setTimeout(() => { message.value = '' }, 6000)
    }

    const fillDemo = (u, p) => {
      loginForm.value.username = u
      loginForm.value.password = p
    }

    const checkSystemStatus = async () => {
      try {
        const res = await axios.get('/api/auth/status')
        const data = res.data
        systemStatus.value = {
          connected: data.elasticsearch === 'connected',
          userCount: data.spotifyUsersCount || 0,
          samples: (data.sampleUserIds || []).join(', ') || '无',
          canLogin: data.canLogin
        }
      } catch (e) {
        systemStatus.value = { connected: false, userCount: 0, samples: '无', canLogin: false }
      }
    }

    const handleLogin = async () => {
      loading.value = true
      try {
        const res = await axios.post('/api/auth/login', {
          username: loginForm.value.username,
          password: loginForm.value.password
        })
        if (res.data.success) {
          emit('login-success', res.data.username || loginForm.value.username, res.data.role || 'USER', res.data.token || '')
        }
      } catch (err) {
        showMessage(err.response?.data?.message || '用户名或密码错误，或后端服务未启动', 'error')
      } finally {
        loading.value = false
      }
    }

    const handleRegister = async () => {
      if (registerForm.value.username.trim().length < 3) return showMessage('用户名长度不能少于 3 位', 'error')
      if (registerForm.value.password.length < 6) return showMessage('密码长度不能少于 6 位', 'error')
      if (registerForm.value.password !== registerForm.value.confirmPassword) return showMessage('两次输入的密码不一致', 'error')
      loading.value = true
      try {
        const res = await axios.post('/api/auth/register', {
          username: registerForm.value.username,
          password: registerForm.value.password,
          email: registerForm.value.email
        })
        if (res.data.success) {
          showMessage('账户注册成功，已切回登录', 'success')
          mode.value = 'login'
          loginForm.value.username = registerForm.value.username
          loginForm.value.password = ''
          registerForm.value = { username: '', email: '', password: '', confirmPassword: '' }
        }
      } catch (err) {
        showMessage(err.response?.data?.message || '注册失败，用户名可能已存在', 'error')
      } finally {
        loading.value = false
      }
    }

    onMounted(() => checkSystemStatus())

    return { mode, loading, message, messageType, systemStatus, loginForm, registerForm, fillDemo, handleLogin, handleRegister }
  }
}
</script>

<style scoped>
.login-wrapper {
  position: fixed;
  inset: 0;
  width: 100%;
  height: 100dvh;
  background: radial-gradient(640px 260px at 50% 0%, rgba(255, 255, 255, 0.045), transparent 70%), var(--bg-canvas);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 20px;
  z-index: 9999;
}

.login-card {
  width: 100%;
  max-width: 400px;
  background: var(--bg-surface);
  border: 1px solid var(--border-default);
  border-radius: 14px;
  padding: 28px 28px 24px;
  box-shadow: var(--inner-sheen), 0 24px 64px rgba(0, 0, 0, 0.65);
}

.logo-area {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 8px;
  margin-bottom: 22px;
}

.brand-badge {
  width: 36px;
  height: 36px;
  border-radius: 9px;
  background: var(--text-primary);
  color: var(--bg-canvas);
  display: grid;
  place-items: center;
  margin-bottom: 2px;
}

.logo-area h2 {
  font-size: 17px;
  font-weight: 600;
  color: var(--text-primary);
  letter-spacing: -0.02em;
}

.subtitle {
  font-size: 12px;
  color: var(--text-muted);
  line-height: 1.45;
}

.auth-tabs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  background: var(--bg-canvas);
  padding: 3px;
  border-radius: 9px;
  border: 1px solid var(--border-subtle);
  margin-bottom: 18px;
}

.auth-tab-btn {
  padding: 7px 0;
  border-radius: 7px;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-muted);
  cursor: pointer;
  border: none;
  background: transparent;
  transition: all 0.15s;
}

.auth-tab-btn.active {
  color: var(--text-primary);
  background: var(--bg-elevated);
  box-shadow: var(--inner-sheen);
}

.auth-form { display: flex; flex-direction: column; }
.auth-submit { margin-top: 4px; min-height: 40px; }

.demo-fill-row {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}
.demo-fill-label { font-size: 11.5px; color: var(--text-muted); }
.demo-btns { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; }

.demo-fill-btn {
  padding: 5px 11px;
  border-radius: 7px;
  border: 1px solid var(--border-subtle);
  background: var(--bg-canvas);
  color: var(--text-secondary);
  font-size: 12px;
  cursor: pointer;
  transition: all 0.15s;
}
.demo-fill-btn:hover {
  border-color: var(--border-strong);
  color: var(--text-primary);
  background: var(--bg-elevated);
}

.alert-message {
  padding: 9px 12px;
  border-radius: 8px;
  font-size: 12.5px;
  margin-bottom: 14px;
  text-align: center;
}
.alert-message.error {
  background: rgba(248, 113, 113, 0.1);
  color: var(--semantic-down);
  border: 1px solid rgba(248, 113, 113, 0.25);
}
.alert-message.success {
  background: rgba(52, 211, 153, 0.1);
  color: var(--semantic-up);
  border: 1px solid rgba(52, 211, 153, 0.25);
}

.auth-footer {
  text-align: center;
  margin-top: 20px;
  font-size: 11px;
  color: var(--text-muted);
  font-family: var(--font-mono);
}
</style>
