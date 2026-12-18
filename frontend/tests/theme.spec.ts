import { test, expect } from "@playwright/test"

test("dark mode toggle persists across reload", async ({ page }) => {
  await page.goto("/vms")

  await page.getByRole("button", { name: /toggle theme/i }).click()
  await page.getByRole("menuitem", { name: /dark/i }).click()

  await expect(page.locator("html")).toHaveClass(/dark/)

  await page.reload()
  await expect(page.locator("html")).toHaveClass(/dark/)
})
