import { render, screen } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { MemoryRouter } from "react-router"
import { VMsPage } from "./VMsPage"
import "@/i18n"

// Partial mock: override only useVMs; keep useCreateVM etc. real
vi.mock("@/features/vms/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/features/vms/api")>()
  return {
    ...actual,
    useVMs: () => ({
      data: undefined,
      isLoading: true,
      error: null,
      refetch: vi.fn(),
    }),
  }
})

function renderPage() {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <VMsPage />
      </MemoryRouter>
    </QueryClientProvider>
  )
}

describe("VMsPage", () => {
  it("shows skeleton while loading without data", () => {
    renderPage()
    expect(screen.getByText("Virtual Machines")).toBeInTheDocument()
    expect(
      document.querySelectorAll(".animate-pulse").length
    ).toBeGreaterThan(0)
  })
})
