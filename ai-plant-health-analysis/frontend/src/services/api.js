import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 35000,
})

export async function analyzePlant(plantData) {
  const response = await api.post('/api/analyze', plantData)
  return response.data
}

export async function analyzeSavedPlant(plantId, symptom, image) {
  const body = new FormData()
  body.append('plant_id', String(plantId))
  if (symptom) body.append('symptom', symptom)
  if (image) body.append('image', image)
  const response = await api.post('/api/plant-checks/analyze', body, { timeout: 45000 })
  return response.data
}

export const peopleApi = {
  list: () => api.get('/api/people').then(response => response.data),
  create: data => api.post('/api/people', data).then(response => response.data),
  update: (id, data) => api.put(`/api/people/${id}`, data).then(response => response.data),
  remove: id => api.delete(`/api/people/${id}`),
  plants: id => api.get(`/api/people/${id}/plants`).then(response => response.data),
}

export const plantsApi = {
  list: personId => api.get('/api/plants', { params: personId ? { person_id: personId } : {} }).then(response => response.data),
  create: data => api.post('/api/plants', data).then(response => response.data),
  update: (id, data) => api.put(`/api/plants/${id}`, data).then(response => response.data),
  remove: id => api.delete(`/api/plants/${id}`),
}

export const plantChecksApi = {
  list: plantId => api.get('/api/plant-checks', { params: plantId ? { plant_id: plantId } : {} }).then(response => response.data),
  get: id => api.get(`/api/plant-checks/${id}`).then(response => response.data),
  remove: id => api.delete(`/api/plant-checks/${id}`),
  imageUrl: id => `${api.defaults.baseURL.replace(/\/$/, '')}/api/plant-checks/${id}/image`,
}

export function getApiError(error) {
  if (error.code === 'ECONNABORTED') return 'The request timed out. Please try again.'
  if (!error.response) return 'Could not connect to the analysis service. Check your connection and try again.'
  if (error.response.status === 422) return 'Please check the plant details and try again.'
  if (error.response.status === 409) return 'This record already exists. Please check the details and try again.'
  if (error.response.status === 413) return error.response.data?.detail || 'The image is too large.'
  if (error.response.status === 415) return 'Use a JPEG, PNG, or WebP image.'
  if (error.response.status === 404) return 'This record was not found. Refresh the page and try again.'
  if (error.response.status === 429) return 'Plant analysis is busy. Please try again later.'
  if (error.response.status === 502) return 'The analysis response was incomplete. Please try again.'
  if (error.response.status === 503) return 'Plant analysis is temporarily unavailable. Please try again later.'
  if (error.response.status === 504) return 'Plant analysis timed out. Please try again.'
  return 'Something went wrong. Please try again.'
}
