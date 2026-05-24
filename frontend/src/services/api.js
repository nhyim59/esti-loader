import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

api.interceptors.request.use(cfg => {
  const token = localStorage.getItem('token')
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

api.interceptors.response.use(
  res => res,
  err => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

export const authApi = {
  login: (email, password) => api.post('/auth/token', new URLSearchParams({ username: email, password })),
  me: () => api.get('/auth/me'),
}

export const projectApi = {
  list: () => api.get('/projects/'),
  create: (data) => api.post('/projects/', data),
  get: (id) => api.get(`/projects/${id}`),
  getCosts: (id) => api.get(`/projects/${id}/costs`),
  upload: (id, file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post(`/projects/${id}/upload`, form)
  },
  delete: (id) => api.delete(`/projects/${id}`),
}

export const engineApi = {
  run: (id) => api.post(`/engine/run/${id}`),
  anomalies: (id) => api.get(`/engine/anomalies/${id}`),
  simulate: (id, vars) => api.post(`/engine/simulate/${id}`, vars),
  reportUrl: (id) => `/api/engine/report/${id}`,
  trend: (stdCode) => api.get(`/engine/cost-trend/${stdCode}`),
}

export default api
