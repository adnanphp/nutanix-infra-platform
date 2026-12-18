import { test as setup } from "@playwright/test"

const AUTH_FILE = "playwright/.auth/user.json"

setup("authenticate", async ({ page }) => {
  await page.goto("/login")
  await page.getByLabel(/username|email/i).fill(process.env.E2E_USER || "admin")
  await page.getByLabel(/password/i).fill(process.env.E2E_PASSWORD || "admin")
  await page.getByRole("button", { name: /sign in|log in/i }).click()
  await page.waitForURL("/")
  await page.context().storageState({ path: AUTH_FILE })
})
