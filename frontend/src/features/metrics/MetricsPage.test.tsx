import { render, screen } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { MemoryRouter } from "react-router"
import { MetricsPage } from "./MetricsPage"
import i18n from "@/i18n"

vi.mock("@/features/metrics/api", () => ({
  useMetrics: () => ({
    data: {
      vm_by_state: [{ power_state: "ON", count: 3 }],
      events_over_time: [{ date: "2026-01-01", count: 5 }],
      operations_over_time: [{ date: "2026-01-01", succeeded: 2, failed: 1 }],
      total_vms: 3,
      total_events: 5,
      total_operations: 3,
    },
    isLoading: false,
    error: null,
    refetch: vi.fn(),
  }),
}))

describe("MetricsPage", () => {
  it("renders chart sections", async () => {
    await i18n.changeLanguage("en")
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <MetricsPage />
        </MemoryRouter>
      </QueryClientProvider>
    )
    expect(screen.getByText("Metrics")).toBeInTheDocument()
    expect(screen.getByText("VMs by power state")).toBeInTheDocument()
  })
})
