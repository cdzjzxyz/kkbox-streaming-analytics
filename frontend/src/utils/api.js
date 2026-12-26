import axios from 'axios'

// 全局请求拦截器：自动携带后端签发的 JWT Token
axios.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('authToken')
    if (token) {
      config.headers = config.headers || {}
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// 全局响应拦截器：凭证过期或未登录 (401) 时自动登出
axios.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      const url = error.config?.url || ''
      if (!url.includes('/api/auth/login') && !url.includes('/api/auth/register')) {
        localStorage.removeItem('authToken')
        localStorage.removeItem('isLoggedIn')
        localStorage.removeItem('currentUser')
        localStorage.removeItem('userRole')
        window.dispatchEvent(new CustomEvent('auth-expired'))
      }
    }
    return Promise.reject(error)
  }
)

export default axios
