import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 35000,
})

export async function analyzePlant(plantData) {
  const response = await api.post('/api/analyze', plantData)
  return response.data
}

export function getApiError(error) {
  if (error.code === 'ECONNABORTED') return 'The request timed out. Please try again.'
  if (!error.response) return 'Could not connect to the analysis service. Check your connection and try again.'
  if (error.response.status === 422) return 'Please check the plant details and try again.'
  if (error.response.status === 503) return 'Plant analysis is temporarily unavailable. Please try again later.'
  return 'Something went wrong. Please try again.'
}
