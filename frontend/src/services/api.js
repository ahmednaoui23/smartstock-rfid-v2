import axios from 'axios'

const api = axios.create({ baseURL: '/api', timeout: 10000 })

export const TOKEN_KEY = 'access_token'
export const AUTH_LOGOUT_EVENT = 'auth:logout'
export const API_ERROR_EVENT = 'api:error'

/** Message lisible pour une erreur axios (détail renvoyé par l'API si disponible). */
export function getErrorMessage(err, fallback = 'Une erreur est survenue') {
  const detail = err?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg      // erreur de validation FastAPI
  if (err?.code === 'ECONNABORTED') return "Le serveur met trop de temps à répondre"
  if (!err?.response) return 'Serveur injoignable'
  return err?.message || fallback
}

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Les pages Assistant et Simulation affichent déjà leurs propres erreurs.
const SILENT_PREFIXES = ['/auth/login', '/llm', '/test']

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const url = error.config?.url || ''
    const status = error.response?.status
    if (status === 401 && !url.startsWith('/auth/login')) {
      // Session expirée, compte désactivé ou token invalide : retour à l'écran de connexion
      window.dispatchEvent(new Event(AUTH_LOGOUT_EVENT))
    } else if (!SILENT_PREFIXES.some((p) => url.startsWith(p))) {
      window.dispatchEvent(new CustomEvent(API_ERROR_EVENT, { detail: getErrorMessage(error) }))
    }
    return Promise.reject(error)
  }
)
export const authAPI = {
  login: (username, password) => api.post('/auth/login', { username, password }),
  me: () => api.get('/auth/me'),
}

export const dashboardAPI = { getKPIs: () => api.get('/dashboard/') }

export const articlesAPI = {
  getAll: () => api.get('/articles/'),
  getById: (uid) => api.get(`/articles/${uid}`),
  update: (uid, data) => api.put(`/articles/${uid}`, data),
  getStockBas: () => api.get('/articles/stock-bas'),
  getHorsStock: () => api.get('/articles/hors-stock'),
}

export const mouvementsAPI = {
  getAll: (uid_tag, limit) => api.get('/mouvements/', { params: { uid_tag, limit } }),
  getRecent: (limit = 10) => api.get('/mouvements/recent', { params: { limit } }),
  getStatsJour: (nb_jours = 7) => api.get('/mouvements/stats/jour', { params: { nb_jours } }),
  getStatsSemaine: () => api.get('/mouvements/stats/semaine'),
}

export const alertesAPI = {
  getAll: (resolue) => api.get('/alertes/', { params: resolue !== undefined ? { resolue } : {} }),
  getActives: () => api.get('/alertes/actives'),
  resoudre: (id) => api.put(`/alertes/${id}/resoudre`),
  delete: (id) => api.delete(`/alertes/${id}`),
  getEnrichies: () => api.get('/alertes/enrichies'),
}

export const emplacementsAPI = {
  getZones: () => api.get('/emplacements/'),
  getArticlesZone: (zone) => api.get(`/emplacements/${encodeURIComponent(zone)}`),
}

export const llmAPI = {
  poserQuestion: (question) => api.post('/llm/question', { question }),
  getSuggestions: () => api.get('/llm/suggestions'),
}

export const testAPI = {
  genererStock: () => api.post('/test/generer-stock'),
  genererScan: (uid_tag) => api.post('/test/generer-scan', null, { params: uid_tag ? { uid_tag } : {} }),
  reset: () => api.delete('/test/reset'),
}

export default api
