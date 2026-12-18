import { useEffect, useRef, useState } from "react"
import { getToken } from "@/lib/auth"

const API_BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8001"

export interface OperationEvent {
  operation_id: number
  action?: string
  status: string
  vm_ext_id?: string
  message?: string
  result?: Record<string, unknown> | null
  started_at?: string
  finished_at?: string | null
}

interface UseOperationEventsResult {
  event: OperationEvent | null
  connected: boolean
  error: string | null
}

/**
 * Subscribe to /api/v1/operations/{id}/events via fetch streaming.
 * EventSource can't send Authorization headers, so we parse the
 * SSE stream manually from fetch's ReadableStream.
 */
export function useOperationEvents(operationId: number | null): UseOperationEventsResult {
  const [event, setEvent] = useState<OperationEvent | null>(null)
  const [connected, setConnected] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const abortRef = useRef<AbortController | null>(null)

  useEffect(() => {
    if (!operationId) return

    const controller = new AbortController()
    abortRef.current = controller

    async function connect() {
      const token = getToken()
      try {
        const res = await fetch(
          `${API_BASE}/api/v1/operations/${operationId}/events`,
          {
            headers: token ? { Authorization: `Bearer ${token}` } : {},
            signal: controller.signal,
          }
        )

        if (!res.ok || !res.body) {
          setError(`SSE failed: ${res.status}`)
          return
        }

        setConnected(true)
        const reader = res.body.getReader()
        const decoder = new TextDecoder()
        let buffer = ""

        while (true) {
          const { value, done } = await reader.read()
          if (done) break

          buffer += decoder.decode(value, { stream: true })

          // SSE frames are separated by double newlines
          const frames = buffer.split("\n\n")
          buffer = frames.pop() ?? ""

          for (const frame of frames) {
            const line = frame
              .split("\n")
              .find((l) => l.startsWith("data: "))
            if (!line) continue

            try {
              const payload = JSON.parse(line.slice(6)) as OperationEvent
              setEvent(payload)

              // Terminal state — stop reading
              if (payload.status === "succeeded" || payload.status === "failed") {
                controller.abort()
                setConnected(false)
                return
              }
            } catch {
              // malformed frame — ignore
            }
          }
        }
      } catch (err) {
        if ((err as Error).name === "AbortError") return
        setError((err as Error).message)
        setConnected(false)
      }
    }

    connect()
    return () => controller.abort()
  }, [operationId])

  return { event, connected, error }
}
