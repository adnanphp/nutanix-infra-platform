export interface Operation {
  operation_id: number
  action: string
  status: string
  vm_ext_id: string
  user_id: number | null
  message: string
  result: Record<string, unknown> | null
  started_at: string
  finished_at: string | null
}
