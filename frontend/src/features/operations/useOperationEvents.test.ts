import { renderHook, waitFor } from "@testing-library/react"
import { beforeEach, describe, expect, it, vi } from "vitest"
import { useOperationEvents } from "./useOperationEvents"

function mockSSEStream(frames: string[]) {
  // Build a ReadableStream that emits the given SSE frames
  const encoder = new TextEncoder()
  const stream = new ReadableStream({
    start(controller) {
      for (const frame of frames) {
        controller.enqueue(encoder.encode(frame))
      }
      controller.close()
    },
  })
  return new Response(stream, {
    status: 200,
    headers: { "Content-Type": "text/event-stream" },
  })
}

describe("useOperationEvents", () => {
  beforeEach(() => {
    localStorage.clear()
    vi.clearAllMocks()
  })

  it("parses SSE data frames into event state", async () => {
    localStorage.setItem("access_token", "test-token")
    const event = {
      operation_id: 1,
      status: "succeeded",
      action: "create",
      vm_ext_id: "ext-1",
      result: { id: 1 },
    }
    globalThis.fetch = vi.fn().mockResolvedValueOnce(
      mockSSEStream([`data: ${JSON.stringify(event)}\n\n`])
    )

    const { result } = renderHook(() => useOperationEvents(1))

    await waitFor(() => expect(result.current.event).not.toBeNull())
    expect(result.current.event?.status).toBe("succeeded")
    expect(result.current.event?.vm_ext_id).toBe("ext-1")
  })

  it("stops on terminal status", async () => {
    const terminal = {
      operation_id: 1,
      status: "failed",
      action: "create",
    }
    globalThis.fetch = vi.fn().mockResolvedValueOnce(
      mockSSEStream([`data: ${JSON.stringify(terminal)}\n\n`])
    )

    const { result } = renderHook(() => useOperationEvents(1))
    await waitFor(() => expect(result.current.event?.status).toBe("failed"))
    // connected flips false after terminal
    await waitFor(() => expect(result.current.connected).toBe(false))
  })
})
