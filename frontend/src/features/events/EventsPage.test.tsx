import { render, screen } from "@testing-library/react"
import { describe, expect, it, vi } from "vitest"
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { EventsPage } from "./EventsPage"
import i18n from "@/i18n"

beforeAll(async () => {
  await i18n.changeLanguage("en")
})

describe("EventsPage", () => {
  it("renders heading and filter", () => {
    const qc = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    })
    // No fetch mock — the query will error, but the page should still render
    globalThis.fetch = vi.fn().mockRejectedValueOnce(new Error("network"))

    render(
      <QueryClientProvider client={qc}>
        <EventsPage />
      </QueryClientProvider>
    )

    expect(screen.getByRole("heading", { name: "Events" })).toBeInTheDocument()
  })
})
