import { clearToken, getToken } from "@/lib/auth"

const API_BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8001"

export class ApiError extends Error {
  status: number
  code: string
  details?: unknown

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message)
    this.name = "ApiError"
    this.status = status
    this.code = code
    this.details = details
  }
}

interface RequestOptions {
  method?: string
  body?: unknown
  params?: Record<string, string | number | boolean | undefined>
}

export async function apiFetch<T>(
  path: string,
  options: RequestOptions = {}
): Promise<T> {
  const { method = "GET", body, params } = options

  // Build query string
  let url = `${API_BASE}${path}`
  if (params) {
    const qs = new URLSearchParams()
    for (const [k, v] of Object.entries(params)) {
      if (v !== undefined) qs.set(k, String(v))
    }
    const query = qs.toString()
    if (query) url += `?${query}`
  }

  // Build headers — inject Bearer token if present
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  }
  const token = getToken()
  if (token) {
    headers["Authorization"] = `Bearer ${token}`
  }

  const res = await fetch(url, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })

  // 401 — token expired or invalid — clear it so ProtectedRoute redirects
  if (res.status === 401) {
    clearToken()
  }

  // Parse body — could be JSON or empty (204)
  const text = await res.text()
  const data = text ? JSON.parse(text) : null

  if (!res.ok) {
    // Backend error envelope: {"error": {"code", "message", "details"}}
    const err = data?.error ?? { code: "http_error", message: res.statusText }
    throw new ApiError(res.status, err.code, err.message, err.details)
  }

  return data as T
}
