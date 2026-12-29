import axios from 'axios'

const portalApi = axios.create({
  baseURL:
    import.meta.env.VITE_API_BASE_URL ||
    (import.meta.env.PROD ? '/api' : 'http://localhost:8000/api'),
})

portalApi.interceptors.request.use((config) => {
  const token = localStorage.getItem('client_access')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

portalApi.interceptors.response.use(
  (r) => r,
  (err) => {
    if (err.response && err.response.status === 401) {
      localStorage.removeItem('client_access')
      localStorage.removeItem('client_refresh')
      if (window.location.pathname !== '/portal/login') {
        window.location.href = '/portal/login'
      }
    }
    return Promise.reject(err)
  }
)

export default portalApi