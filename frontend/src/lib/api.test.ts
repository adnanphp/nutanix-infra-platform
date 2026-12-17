import { beforeEach, describe, expect, it, vi } from "vitest"
import { apiFetch } from "./api"
import { mockFetchOnce } from "@/test/msw"

describe("apiFetch", () => {
  beforeEach(() => {
    localStorage.clear()
    vi.clearAllMocks()
  })

  it("sends GET with auth header when token exists", async () => {
    localStorage.setItem("access_token", "test-token")
    mockFetchOnce(200, { data: [], total: 0 })

    await apiFetch("/api/v1/vms")

    expect(globalThis.fetch).toHaveBeenCalledOnce()
    const [url, init] = vi.mocked(globalThis.fetch).mock.calls[0]
    expect(url).toContain("/api/v1/vms")
    expect((init?.headers as Record<string, string>)["Authorization"]).toBe(
      "Bearer test-token"
    )
  })

  it("parses error envelope into ApiError", async () => {
    mockFetchOnce(404, {
      error: { code: "not_found", message: "VM 1 not found" },
    })

    await expect(apiFetch("/api/v1/vms/1")).rejects.toMatchObject({
      name: "ApiError",
      code: "not_found",
      status: 404,
      message: "VM 1 not found",
    })
  })

  it("clears token on 401", async () => {
    localStorage.setItem("access_token", "expired-token")
    mockFetchOnce(401, {
      error: { code: "http_error", message: "invalid token" },
    })

    await expect(apiFetch("/api/v1/vms")).rejects.toThrow()
    expect(localStorage.getItem("access_token")).toBeNull()
  })

  it("handles 204 No Content with null body", async () => {
    mockFetchOnce(204, null)

    const result = await apiFetch<void>("/api/v1/vms/1")
    expect(result).toBeNull()
  })
})
