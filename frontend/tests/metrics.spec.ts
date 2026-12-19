import { test, expect } from "@playwright/test"

test.describe("Metrics & virtualization", () => {
  test("metrics page renders charts", async ({ page }) => {
    await page.goto("/metrics")
    // Heading is i18n-dependent — use regex case-insensitive on both EN and FR
    await expect(
      page.getByRole("heading", { name: /metrics|métriques/i })
    ).toBeVisible()
    // Recharts renders SVG inside .recharts-wrapper
    await expect(page.locator(".recharts-wrapper").first()).toBeVisible({
      timeout: 10000,
    })
  })

  test("VM table virtualizes large lists", async ({ page }) => {
    await page.goto("/vms")
    // Virtualized table: any <td> visible means rows rendered
    await expect(page.locator("td").first()).toBeVisible({ timeout: 10000 })

    // Scroll the virtual container if it exists
    const scrollContainer = page.locator(".max-h-\\[480px\\]")
    if ((await scrollContainer.count()) > 0) {
      await scrollContainer.first().evaluate((el) => {
        el.scrollTop = el.scrollHeight
      })
      await expect(page.locator("td").first()).toBeVisible()
    }
  })
})
