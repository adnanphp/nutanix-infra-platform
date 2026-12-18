import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import { createMemoryRouter, RouterProvider } from "react-router"
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { MainLayout } from "@/components/layout/MainLayout"
import { DashboardPage } from "@/features/dashboard/DashboardPage"
import { VMsPage } from "@/features/vms/VMsPage"
import i18n from "@/i18n"

function makeTestRouter(initialPath = "/") {
  return createMemoryRouter(
    [
      {
        element: <MainLayout />,
        children: [
          { index: true, element: <DashboardPage /> },
          { path: "vms", element: <VMsPage /> },
        ],
      },
    ],
    { initialEntries: [initialPath] }
  )
}

function renderWithProviders(router: ReturnType<typeof makeTestRouter>) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={qc}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  )
}

beforeAll(async () => {
  await i18n.changeLanguage("en")
})

describe("MainLayout", () => {
  it("renders the platform heading and navigation", () => {
    renderWithProviders(makeTestRouter("/"))
    expect(screen.getByText("Nutanix Infrastructure Platform")).toBeInTheDocument()
    expect(screen.getByRole("link", { name: "Virtual Machines" })).toBeInTheDocument()
    expect(screen.getByRole("link", { name: "Overview" })).toBeInTheDocument()
    expect(screen.getByRole("heading", { name: "Overview" })).toBeInTheDocument()
  })

  it("renders the VMs page with Create button", () => {
    renderWithProviders(makeTestRouter("/vms"))
    expect(screen.getByRole("heading", { name: "Virtual Machines" })).toBeInTheDocument()
    expect(screen.getByRole("button", { name: "Create VM" })).toBeInTheDocument()
  })
})
