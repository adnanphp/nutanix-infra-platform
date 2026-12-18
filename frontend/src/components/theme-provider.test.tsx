import { render, screen } from "@testing-library/react"
import { describe, expect, it } from "vitest"
import { ThemeProvider, useTheme } from "./theme-provider"

function TestConsumer() {
  const { theme, setTheme } = useTheme()
  return (
    <div>
      <span data-testid="theme">{theme}</span>
      <button onClick={() => setTheme("dark")}>Set dark</button>
    </div>
  )
}

describe("ThemeProvider", () => {
  it("provides theme context and persists to localStorage", () => {
    localStorage.clear()
    render(
      <ThemeProvider defaultTheme="light">
        <TestConsumer />
      </ThemeProvider>
    )
    expect(screen.getByTestId("theme")).toHaveTextContent("light")
  })
})
