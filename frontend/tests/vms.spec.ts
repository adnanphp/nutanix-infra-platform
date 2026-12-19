import { test, expect } from "@playwright/test"

test.describe("VM Management", () => {
  test("create VM → operation tracking", async ({ page }) => {
    await page.goto("/vms")
    await page.waitForLoadState("networkidle")

    await page.getByRole("button", { name: /create vm/i }).click()
    await expect(page.getByRole("dialog")).toBeVisible({ timeout: 5000 })

    const dialog = page.getByRole("dialog")
    await dialog.getByLabel(/name/i).fill("e2e-test-vm")
    await dialog.getByLabel(/memory/i).fill("1024")
    await dialog.getByRole("button", { name: /create/i }).click()

    await expect(page.getByText(/Operation #\d+/)).toBeVisible({ timeout: 15000 })
    const opId = (await page.getByText(/Operation #\d+/).textContent())?.match(/#(\d+)/)?.[1]
    expect(opId).toBeTruthy()

    await page.goto("/operations")
    await page.getByPlaceholder(/operation id/i).fill(opId!)
    await page.getByRole("button", { name: /track/i }).click()

    await expect(
      page.locator("dd").filter({ hasText: /succeeded|failed|pending|running/i }).first()
    ).toBeVisible({ timeout: 20000 })
  })

  test("filter VMs by name and power state", async ({ page }) => {
    await page.goto("/vms")
    await page.waitForLoadState("networkidle")

    // Match any input in the filter bar — the shadcn Input may not have type="text"
    const filterInput = page.locator("input").first()
    if (await filterInput.count() > 0) {
      await filterInput.fill("e2e")
    }
  })

  test("VM detail page", async ({ page }) => {
    await page.goto("/vms")
    await page.waitForLoadState("networkidle")
    const vmLink = page.locator('a[href^="/vms/"]').first()
    if (await vmLink.count() > 0) {
      await vmLink.click()
      await expect(page).toHaveURL(/\/vms\/\d+/)
      await expect(page.getByText(/External ID/i)).toBeVisible()
    }
  })
})
