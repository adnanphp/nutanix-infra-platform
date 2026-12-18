import { test, expect } from "@playwright/test"

test("events log shows audit trail and filters", async ({ page }) => {
  await page.goto("/events")
  await expect(page.locator("table")).toBeVisible()

  await page.getByRole("combobox").selectOption("vm.created")
})
