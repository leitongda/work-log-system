import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor - add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response interceptor - handle errors
api.interceptors.response.use(
  (response) => response.data,
  async (error) => {
    if (error.response?.status === 401) {
      // Try to refresh token
      const refreshToken = localStorage.getItem('refreshToken')
      if (refreshToken) {
        try {
          const response = await axios.post('/api/v1/auth/refresh', { refresh_token: refreshToken })
          localStorage.setItem('token', response.data.access_token)
          localStorage.setItem('refreshToken', response.data.refresh_token)
          
          // Retry the original request
          error.config.headers.Authorization = `Bearer ${response.data.access_token}`
          return api.request(error.config)
        } catch {
          // Refresh failed, clear auth and redirect to login
          localStorage.removeItem('token')
          localStorage.removeItem('refreshToken')
          localStorage.removeItem('user')
          window.location.href = '/login'
        }
      } else {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

// Auth API
export const authAPI = {
  login: (username: string, password: string) => {
    const formData = new FormData()
    formData.append('username', username)
    formData.append('password', password)
    return api.post('/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
  },
  register: (data: { email: string; username: string; full_name: string; password: string }) =>
    api.post('/auth/register', data),
  getCurrentUser: () => api.get('/users/me'),
  updateCurrentUser: (data: any) => api.put('/users/me', data),
}

// Daily Log API
export const dailyLogAPI = {
  getTodayLogs: () => api.get('/daily-logs/today'),
  getLogs: (params: any) => api.get('/daily-logs', { params }),
  getLog: (id: string) => api.get(`/daily-logs/${id}`),
  createLog: (data: any) => api.post('/daily-logs', data),
  updateLog: (id: string, data: any) => api.put(`/daily-logs/${id}`, data),
  deleteLog: (id: string) => api.delete(`/daily-logs/${id}`),
  getStats: (date: string) => api.get('/daily-logs/stats', { params: { log_date: date } }),
}

// Task API
export const taskAPI = {
  getTasks: (params: any) => api.get('/tasks', { params }),
  getKanban: (params: any) => api.get('/tasks/kanban', { params }),
  getTask: (id: string) => api.get(`/tasks/${id}`),
  createTask: (data: any) => api.post('/tasks', data),
  updateTask: (id: string, data: any) => api.put(`/tasks/${id}`, data),
  deleteTask: (id: string) => api.delete(`/tasks/${id}`),
}

// Project API
export const projectAPI = {
  getProjects: (params: any) => api.get('/projects', { params }),
  getProject: (id: string) => api.get(`/projects/${id}`),
  createProject: (data: any) => api.post('/projects', data),
  updateProject: (id: string, data: any) => api.put(`/projects/${id}`, data),
  deleteProject: (id: string) => api.delete(`/projects/${id}`),
  getProjectSummary: (id: string) => api.get(`/projects/${id}/summary`),
}

// Report API
export const reportAPI = {
  getReports: (params: any) => api.get('/reports', { params }),
  getReport: (id: string) => api.get(`/reports/${id}`),
  generateReport: (data: any) => api.post('/reports/generate', data),
  updateReport: (id: string, data: any) => api.put(`/reports/${id}`, data),
  deleteReport: (id: string) => api.delete(`/reports/${id}`),
  previewWeekly: (weekStart?: string) => 
    api.get('/reports/preview/weekly', { params: { week_start: weekStart } }),
}

// Knowledge API
export const knowledgeAPI = {
  getKnowledgeList: (params: any) => api.get('/knowledge', { params }),
  getKnowledge: (id: string) => api.get(`/knowledge/${id}`),
  createKnowledge: (data: any) => api.post('/knowledge', data),
  updateKnowledge: (id: string, data: any) => api.put(`/knowledge/${id}`, data),
  deleteKnowledge: (id: string) => api.delete(`/knowledge/${id}`),
}

// Statistics API
export const statisticsAPI = {
  getDashboard: () => api.get('/statistics/dashboard'),
  getTimeDistribution: (params: any) => api.get('/statistics/time-distribution', { params }),
  getEfficiency: (params: any) => api.get('/statistics/efficiency', { params }),
  getWeeklyComparison: () => api.get('/statistics/weekly-comparison'),
}

export default api

