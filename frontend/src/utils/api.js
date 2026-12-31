import axios from 'axios'
import { API_URL } from './config'

const api = axios.create({ baseURL: `${API_URL}/api/v1` })

api.interceptors.request.use((config) => {
  // Without this, the request would go to the site itself
  if (!API_URL) throw new Error('Aucun backend n\'est configuré pour ce site (mode démo)')
  return config
})

api.interceptors.response.use((response) => {
  // The backend answers in JSON. A web page means that VITE_API_URL leads somewhere else,
  // often to the site itself when https:// is missing
  if (typeof response.data !== 'object') throw new Error(`L'adresse du backend semble incorrecte (${API_URL})`)
  return response
})

// Message to show for a failed request
export function errorMessage(error) {
  const detail = error.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (error.response) return `Erreur du serveur (${error.response.status})`
  if (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT') return 'Le backend met trop de temps à répondre'
  if (error.code === 'ERR_NETWORK') return `Le backend ne répond pas (${API_URL})`
  return error.message || 'Erreur inconnue'
}

export default api
