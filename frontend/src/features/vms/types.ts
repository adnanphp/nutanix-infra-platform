export interface VM {
  id: number
  ext_id: string | null
  name: string
  cluster_ext_id: string
  organization_id: number
  memory_size_mib: number
  num_sockets: number
  num_cores_per_socket: number
  power_state: "ON" | "OFF" | "PAUSED"
  created_at: string
}

export interface VMListResponse {
  data: VM[]
  total: number
  limit: number
  offset: number
}

export interface VMCreateRequest {
  name: string
  cluster_ext_id: string
  memory_size_mib?: number
  num_sockets?: number
  num_cores_per_socket?: number
}

export interface PowerActionRequest {
  action: "on" | "off" | "restart"
}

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

export interface AcceptedResponse {
  operation_id: number
  status: string
  status_url: string
}
