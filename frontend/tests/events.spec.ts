import { test, expect } from "@playwright/test"

test("events log shows audit trail and filters", async ({ page }) => {
  await page.goto("/events")

  // Virtualized table: wait for any <td> to appear (rows render as divs)
  await expect(page.locator("td").first()).toBeVisible({ timeout: 10000 })

  // Filter by event type — first select on the page
  await page.locator("select").first().selectOption("vm.created")
})
