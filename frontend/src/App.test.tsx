import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import { createMemoryRouter, RouterProvider } from "react-router"
import { MainLayout } from "@/components/layout/MainLayout"
import { DashboardPage } from "@/features/dashboard/DashboardPage"

describe("MainLayout", () => {
  it("renders the platform heading and navigation", () => {
    const router = createMemoryRouter(
      [
        {
          element: <MainLayout />,
          children: [{ index: true, element: <DashboardPage /> }],
        },
      ],
      { initialEntries: ["/"] }
    )

    render(<RouterProvider router={router} />)

    expect(screen.getByText("Nutanix Infrastructure Platform")).toBeInTheDocument()
    expect(screen.getByRole("link", { name: "Virtual Machines" })).toBeInTheDocument()
    expect(screen.getByRole("link", { name: "Overview" })).toBeInTheDocument()
    expect(screen.getByRole("heading", { name: "Overview" })).toBeInTheDocument()
  })
})
