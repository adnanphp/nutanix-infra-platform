import { Badge } from "@/components/ui/badge"
import type { VM } from "@/features/vms/types"

const VARIANT_MAP: Record<VM["power_state"], "default" | "secondary" | "destructive"> = {
  ON: "default",
  OFF: "secondary",
  PAUSED: "destructive",
}

export function PowerStateBadge({ state }: { state: VM["power_state"] }) {
  return <Badge variant={VARIANT_MAP[state]}>{state}</Badge>
}
