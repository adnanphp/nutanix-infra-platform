export const queryKeys = {
  vms: {
    all: ["vms"] as const,
    list: (filters?: { power_state?: string; name?: string }) =>
      ["vms", "list", filters ?? {}] as const,
    detail: (id: number) => ["vms", "detail", id] as const,
    operations: (id: number) => ["vms", "operations", id] as const,
  },
  operations: {
    all: ["operations"] as const,
    detail: (id: number) => ["operations", "detail", id] as const,
  },
  events: {
    all: ["events"] as const,
  },
  auth: {
    me: ["auth", "me"] as const,
  },
} as const
