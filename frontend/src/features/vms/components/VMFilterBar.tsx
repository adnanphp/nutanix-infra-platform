import { Input } from "@/components/ui/input"
import { Button } from "@/components/ui/button"
import { useTranslation } from "react-i18next"

interface VMFilterBarProps {
  powerState: string | undefined
  name: string | undefined
  onPowerStateChange: (v: string | undefined) => void
  onNameChange: (v: string | undefined) => void
  onClear: () => void
}

export function VMFilterBar({
  powerState,
  name,
  onPowerStateChange,
  onNameChange,
  onClear,
}: VMFilterBarProps) {
  const { t } = useTranslation()
  const hasFilter = Boolean(powerState || name)

  const powerOptions = [
    { value: "", label: t("vms.filter.allStates") },
    { value: "ON", label: "ON" },
    { value: "OFF", label: "OFF" },
    { value: "PAUSED", label: "PAUSED" },
  ]

  return (
    <div className="mb-4 flex flex-wrap items-center gap-2">
      <Input
        placeholder={t("vms.filter.namePlaceholder")}
        value={name ?? ""}
        onChange={(e) => onNameChange(e.target.value || undefined)}
        className="max-w-xs"
      />
      <select
        value={powerState ?? ""}
        onChange={(e) => onPowerStateChange(e.target.value || undefined)}
        className="rounded-md border px-3 py-2 text-sm"
      >
        {powerOptions.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
      {hasFilter && (
        <Button
          variant="ghost"
          size="sm"
          onClick={onClear}
          aria-label={t("common.clearFilters")}
        >
          {t("common.clearFilters")}
        </Button>
      )}
    </div>
  )
}
