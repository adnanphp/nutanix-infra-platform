import { useQuery } from "@tanstack/react-query"
import { apiFetch } from "@/lib/api"
import { queryKeys } from "@/lib/queryKeys"
import type { EventsListResponse } from "./types"

export function useEvents(filters?: { event_type?: string }) {
  return useQuery({
    queryKey: [...queryKeys.events.all, filters ?? {}],
    queryFn: () =>
      apiFetch<EventsListResponse>("/api/v1/events", { params: filters }),
  })
}
