import { describe, expect, it } from "vitest"
import i18n from "./index"

describe("i18n", () => {
  it("switches between English and French", async () => {
    await i18n.changeLanguage("en")
    expect(i18n.t("vms.title")).toBe("Virtual Machines")
    await i18n.changeLanguage("fr")
    expect(i18n.t("vms.title")).toBe("Machines virtuelles")
  })
})
