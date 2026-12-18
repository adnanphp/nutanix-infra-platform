import { test, expect } from "@playwright/test"

test.describe("VM Management", () => {
  test("create VM → operation tracking", async ({ page }) => {
    await page.goto("/vms")

    await page.getByRole("button", { name: /create/i }).click()
    await page.getByLabel(/name/i).fill("e2e-test-vm")
    await page.getByLabel(/memory/i).fill("1024")
    await page.getByRole("button", { name: /create/i }).click()

    await expect(page.getByText(/Operation #\d+/)).toBeVisible()

    const toastText = await page.getByText(/Operation #\d+/).textContent()
    const opId = toastText?.match(/#(\d+)/)?.[1]
    expect(opId).toBeTruthy()

    await page.goto("/operations")
    await page.getByPlaceholder(/operation id/i).fill(opId!)
    await page.getByRole("button", { name: /track/i }).click()

    await expect(page.getByText(/succeeded|failed/)).toBeVisible({ timeout: 15000 })
  })

  test("filter VMs by name and power state", async ({ page }) => {
    await page.goto("/vms")
    await page.getByPlaceholder(/filter by name/i).fill("e2e")
    await expect(page.locator("table tbody tr")).toHaveCount(1)

    await page.getByRole("combobox").selectOption("ON")
  })

  test("VM detail page", async ({ page }) => {
    await page.goto("/vms")
    await page.locator("table tbody tr a").first().click()

    await expect(page).toHaveURL(/\/vms\/\d+/)
    await expect(page.getByText(/External ID/i)).toBeVisible()
    await expect(page.getByText(/Memory/i)).toBeVisible()
  })
})
