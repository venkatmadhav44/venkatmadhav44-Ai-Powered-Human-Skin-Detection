const BACKEND_ORIGIN = 'http://localhost:8000'
const API_BASE_URL = `${BACKEND_ORIGIN}/api/v1`

const TOKEN_STORAGE_KEY = 'dermalens_access_token'
const USER_STORAGE_KEY = 'dermalens_user'

export function getStoredToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY)
}

export function getStoredUser() {
  const raw = localStorage.getItem(USER_STORAGE_KEY)
  if (!raw) return null
  try {
    return JSON.parse(raw)
  } catch {
    return null
  }
}

export function saveAuthSession(token, user) {
  localStorage.setItem(TOKEN_STORAGE_KEY, token)
  localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user))
}

export function clearAuthSession() {
  localStorage.removeItem(TOKEN_STORAGE_KEY)
  localStorage.removeItem(USER_STORAGE_KEY)
}

export function resolveAssetUrl(relativeOrAbsolutePath) {
  if (!relativeOrAbsolutePath) return ''
  if (relativeOrAbsolutePath.startsWith('http://') || relativeOrAbsolutePath.startsWith('https://')) {
    return relativeOrAbsolutePath
  }
  const normalized = relativeOrAbsolutePath.startsWith('/')
    ? relativeOrAbsolutePath
    : `/${relativeOrAbsolutePath}`
  return `${BACKEND_ORIGIN}${normalized}`
}

async function apiRequest(path, options = {}) {
  const token = getStoredToken()
  const headers = new Headers(options.headers || {})

  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  })

  if (response.status === 401) {
    clearAuthSession()
  }

  const contentType = response.headers.get('content-type') || ''
  const data = contentType.includes('application/json')
    ? await response.json()
    : await response.text()

  if (!response.ok) {
    const message =
      (typeof data === 'object' && data !== null && data.detail) ||
      (typeof data === 'string' && data) ||
      `Request failed with status ${response.status}`
    throw new Error(message)
  }

  return data
}

export async function registerUser({ email, full_name, password }) {
  const data = await apiRequest('/auth/register', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, full_name, password }),
  })
  saveAuthSession(data.access_token, data.user)
  return data
}

export async function loginUser({ email, password }) {
  const data = await apiRequest('/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  saveAuthSession(data.access_token, data.user)
  return data
}

export async function analyzeSkinScan(file, symptoms) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('itch_level', symptoms.itch_level || 'mild')
  formData.append('night_itching', String(Boolean(symptoms.night_itching)))
  formData.append('ring_shaped_border', String(Boolean(symptoms.ring_shaped_border)))

  if (symptoms.duration_days !== '' && symptoms.duration_days !== null && symptoms.duration_days !== undefined) {
    formData.append('duration_days', String(symptoms.duration_days))
  }
  if (symptoms.body_location) {
    formData.append('body_location', symptoms.body_location)
  }

  return apiRequest('/scans/analyze', {
    method: 'POST',
    body: formData,
  })
}

export async function fetchScanHistory() {
  return apiRequest('/scans/history', { method: 'GET' })
}

export async function fetchScanDetail(scanId) {
  return apiRequest(`/scans/${scanId}`, { method: 'GET' })
}

export async function deleteScanRecord(scanId) {
  return apiRequest(`/scans/${scanId}`, { method: 'DELETE' })
}
