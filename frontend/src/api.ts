const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '/api'

export class ApiError extends Error {
  constructor(message: string, public status: number, public details?: unknown) {
    super(message)
  }
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const issuerKey = init?.method === 'POST' && (path === '/credentials/' || path.endsWith('/revoke/')) ? sessionStorage.getItem('wisdom-issuer-key') : null
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(issuerKey ? { 'X-Issuer-Key': issuerKey } : {}), ...(init?.headers ?? {}) },
  })
  if (!response.ok) {
    let details: unknown
    try { details = await response.json() } catch { details = null }
    const message = (details && typeof details === 'object' && 'error' in details && details.error && typeof details.error === 'object' && 'message' in details.error && typeof details.error.message === 'string') ? details.error.message : 'The request could not be completed.'
    throw new ApiError(message, response.status, details)
  }
  return response.json() as Promise<T>
}

export const downloadUrl = (path: string) => `${API_BASE}${path}`

