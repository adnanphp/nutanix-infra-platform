export interface EventRecord {
  id: number
  event_type: string
  payload: Record<string, unknown>
  created_at: string
  published_at: string | null
  attempts: number
}

export interface EventsListResponse {
  data: EventRecord[]
  total: number
  limit: number
  offset: number
}
