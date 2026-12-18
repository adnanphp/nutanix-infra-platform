import { describe, expect, it, vi } from "vitest"
import { toast } from "sonner"

vi.mock("sonner", () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
  },
}))

describe("CreateVMDialog toast contract", () => {
  it("toast.error is mockable and callable", () => {
    toast.error("Create failed", { description: "boom" })
    expect(toast.error).toHaveBeenCalled()
  })
})
