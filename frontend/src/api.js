export const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '')
const TOKEN_KEY = 'short_studio_token'

export function getAuthToken() {
  try {
    return localStorage.getItem(TOKEN_KEY) || ''
  } catch {
    return ''
  }
}

export function setAuthToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    // ignore storage errors
  }
}

export function apiUrl(path) {
  return `${API_BASE}${path}`
}

export function mediaUrl(path) {
  if (!path || path.startsWith('http://') || path.startsWith('https://')) return path
  const url = `${API_BASE}${path}`
  const token = getAuthToken()
  if (token && path.startsWith('/media/')) {
    const sep = url.includes('?') ? '&' : '?'
    return `${url}${sep}token=${encodeURIComponent(token)}`
  }
  return url
}

export function apiFetch(path, options = {}) {
  const token = getAuthToken()
  const headers = { ...(options.headers || {}) }
  if (token && !headers.Authorization) {
    headers.Authorization = `Bearer ${token}`
  }
  return fetch(apiUrl(path), { credentials: 'include', ...options, headers })
}
