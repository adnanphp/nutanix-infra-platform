import { test as setup, expect } from "@playwright/test"

const AUTH_FILE = "playwright/.auth/user.json"

setup("authenticate", async ({ page }) => {
  page.on("response", (res) => {
    if (res.url().includes("/auth/")) {
      console.log("auth response:", res.status(), res.url())
    }
  })

  await page.goto("/login")
  await page.waitForSelector('input[type="password"]', { timeout: 10000 })

  await page.locator(
    'input[type="email"], input[name="email"], input[type="text"]'
  ).first().fill(process.env.E2E_USER || "admin@nutanix.com")
  await page.locator('input[type="password"]').first().fill(
    process.env.E2E_PASSWORD || "NutanixDev2026!"
  )

  await page.locator(
    'button[type="submit"], button:has-text("Sign in"), button:has-text("Log in"), button:has-text("Login")'
  ).first().click()

  // Poll for the token to land in localStorage (more reliable than waitForURL)
  await expect.poll(
    () => page.evaluate(() => localStorage.getItem("access_token")),
    { timeout: 15000, message: "access_token should appear in localStorage after login" }
  ).not.toBeNull()

  // Then wait for the SPA to route away from /login
  await expect.poll(
    () => new URL(page.url()).pathname,
    { timeout: 10000 }
  ).not.toBe("/login")

  // Force English so toasts and placeholders are predictable in tests
  await page.evaluate(() => localStorage.setItem("app-lang", "en"))

  await page.context().storageState({ path: AUTH_FILE })
})
