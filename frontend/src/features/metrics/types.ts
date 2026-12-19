export interface VMPowerStateCount {
  power_state: string
  count: number
}

export interface EventsOverTimePoint {
  date: string
  count: number
}

export interface OperationsOverTimePoint {
  date: string
  succeeded: number
  failed: number
}

export interface MetricsSummary {
  vm_by_state: VMPowerStateCount[]
  events_over_time: EventsOverTimePoint[]
  operations_over_time: OperationsOverTimePoint[]
  total_vms: number
  total_events: number
  total_operations: number
}
