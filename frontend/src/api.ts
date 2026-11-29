const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '/api'

export class ApiError extends Error {
  constructor(message: string, public status: number, public details?: unknown) {
    super(message)
  }
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
  })
  if (!response.ok) {
    let details: unknown
    try { details = await response.json() } catch { details = null }
    throw new ApiError('The request could not be completed.', response.status, details)
  }
  return response.json() as Promise<T>
}

export const downloadUrl = (path: string) => `${API_BASE}${path}`

