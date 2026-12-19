import { useMemo } from "react"
import { useVMs } from "@/features/vms/api"
import { useEvents } from "@/features/events/api"
import type { MetricsSummary } from "./types"

export function useMetrics() {
  const vms = useVMs({})
  const events = useEvents({})

  const data: MetricsSummary | undefined = useMemo(() => {
    if (!vms.data || !events.data) return undefined

    const byState: Record<string, number> = {}
    for (const vm of vms.data.data) {
      byState[vm.power_state] = (byState[vm.power_state] ?? 0) + 1
    }

    const eventsByDay: Record<string, number> = {}
    for (const e of events.data.data) {
      const day = e.created_at.slice(0, 10)
      eventsByDay[day] = (eventsByDay[day] ?? 0) + 1
    }

    return {
      vm_by_state: Object.entries(byState).map(([power_state, count]) => ({ power_state, count })),
      events_over_time: Object.entries(eventsByDay)
        .map(([date, count]) => ({ date, count }))
        .sort((a, b) => a.date.localeCompare(b.date)),
      operations_over_time: [],
      total_vms: vms.data.total,
      total_events: events.data.total,
      total_operations: 0,
    }
  }, [vms.data, events.data])

  return {
    data,
    isLoading: vms.isLoading || events.isLoading,
    error: vms.error || events.error,
    refetch: () => {
      vms.refetch()
      events.refetch()
    },
  }
}
