import { test, expect } from "@playwright/test"

test("dark mode toggle persists across reload", async ({ page }) => {
  await page.goto("/vms")
  await page.waitForLoadState("networkidle")

  const toggle = page.getByRole("button", { name: /toggle theme/i })
  await expect(toggle).toBeVisible({ timeout: 10000 })

  // Cycling button: click up to 3 times until html has dark class
  for (let i = 0; i < 3; i++) {
    const hasDark = await page.locator("html").evaluate((el) =>
      el.classList.contains("dark")
    )
    if (hasDark) break
    await toggle.click()
    await page.waitForTimeout(200)
  }

  await expect(page.locator("html")).toHaveClass(/dark/)

  await page.reload()
  await page.waitForLoadState("networkidle")
  await expect(page.locator("html")).toHaveClass(/dark/)
})
