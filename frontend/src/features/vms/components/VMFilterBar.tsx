import { Input } from "@/components/ui/input"
import { Button } from "@/components/ui/button"

interface VMFilterBarProps {
  powerState: string | undefined
  name: string | undefined
  onPowerStateChange: (v: string | undefined) => void
  onNameChange: (v: string | undefined) => void
  onClear: () => void
}

const POWER_OPTIONS = [
  { value: "", label: "All states" },
  { value: "ON", label: "ON" },
  { value: "OFF", label: "OFF" },
  { value: "PAUSED", label: "PAUSED" },
]

export function VMFilterBar({
  powerState,
  name,
  onPowerStateChange,
  onNameChange,
  onClear,
}: VMFilterBarProps) {
  const hasFilter = Boolean(powerState || name)

  return (
    <div className="mb-4 flex flex-wrap items-center gap-2">
      <Input
        placeholder="Filter by name..."
        value={name ?? ""}
        onChange={(e) => onNameChange(e.target.value || undefined)}
        className="max-w-xs"
      />
      <select
        value={powerState ?? ""}
        onChange={(e) => onPowerStateChange(e.target.value || undefined)}
        className="rounded-md border px-3 py-2 text-sm"
      >
        {POWER_OPTIONS.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
      {hasFilter && (
        <Button variant="ghost" size="sm" onClick={onClear}>
          Clear filters
        </Button>
      )}
    </div>
  )
}
