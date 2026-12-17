import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { apiFetch } from "@/lib/api"
import { queryKeys } from "@/lib/queryKeys"
import type {
  AcceptedResponse,
  PowerActionRequest,
  VM,
  VMCreateRequest,
  VMListResponse,
} from "./types"

// --- Queries ---

export function useVMs(filters?: { power_state?: string; name?: string }) {
  return useQuery({
    queryKey: queryKeys.vms.list(filters),
    queryFn: () =>
      apiFetch<VMListResponse>("/api/v1/vms", { params: filters }),
  })
}

export function useVM(id: number) {
  return useQuery({
    queryKey: queryKeys.vms.detail(id),
    queryFn: () => apiFetch<VM>(`/api/v1/vms/${id}`),
    enabled: id > 0,
  })
}

// --- Mutations ---

export function useCreateVM() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (req: VMCreateRequest) =>
      apiFetch<AcceptedResponse>("/api/v1/vms", { method: "POST", body: req }),
    onSuccess: () => {
      // Invalidate all VM list queries — refetch on next render
      qc.invalidateQueries({ queryKey: queryKeys.vms.all })
    },
  })
}

export function usePowerVM() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, ...req }: PowerActionRequest & { id: number }) =>
      apiFetch<VM>(`/api/v1/vms/${id}/power`, { method: "POST", body: req }),
    onSuccess: (_data, variables) => {
      qc.invalidateQueries({ queryKey: queryKeys.vms.detail(variables.id) })
      qc.invalidateQueries({ queryKey: queryKeys.vms.all })
    },
  })
}

export function useDeleteVM() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: number) =>
      apiFetch<void>(`/api/v1/vms/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: queryKeys.vms.all })
    },
  })
}
