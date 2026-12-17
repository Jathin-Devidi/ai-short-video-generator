export const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '')

export function apiUrl(path) {
  return `${API_BASE}${path}`
}

export function mediaUrl(path) {
  if (!path || path.startsWith('http://') || path.startsWith('https://')) return path
  return `${API_BASE}${path}`
}

export function apiFetch(path, options = {}) {
  return fetch(apiUrl(path), { credentials: 'include', ...options })
}
