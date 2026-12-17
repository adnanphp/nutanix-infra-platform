import { useQuery } from "@tanstack/react-query"
import { apiFetch } from "@/lib/api"
import { queryKeys } from "@/lib/queryKeys"
import type { Operation } from "./types"

export function useOperation(id: number) {
  return useQuery({
    queryKey: queryKeys.operations.detail(id),
    queryFn: () => apiFetch<Operation>(`/api/v1/operations/${id}`),
    enabled: id > 0,
  })
}
