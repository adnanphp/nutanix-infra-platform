import { useParams, Link } from "react-router"
import { useVM } from "@/features/vms/api"
import { PowerStateBadge } from "@/features/vms/components/PowerStateBadge"
import { Skeleton } from "@/components/ui/skeleton"
import { PowerButtons } from "@/features/vms/components/PowerButtons"
import { DeleteVMButton } from "@/features/vms/components/DeleteVMButton"
import { ApiError } from "@/lib/api"

export function VMDetailPage() {
  const { id } = useParams()
  const vmId = Number(id)
  const { data: vm, isLoading, error } = useVM(vmId)

  if (isLoading) {
    return (
      <div className="grid grid-cols-2 gap-4 rounded-md border p-4">
        {Array.from({ length: 6 }).map((_, i) => (
          <div key={i} className="space-y-1">
            <Skeleton className="h-3 w-20" />
            <Skeleton className="h-4 w-32" />
          </div>
        ))}
      </div>
    )
  }

  if (error || !vm) {
    return (
      <div className="rounded-md border border-destructive/50 p-6">
        <p className="text-destructive">
          {error instanceof ApiError
            ? `${error.code}: ${error.message}`
            : "VM not found"}
        </p>
        <Link to="/vms" className="mt-3 inline-block text-sm underline">
          Back to VMs
        </Link>
      </div>
    )
  }

  return (
    <div>
      <div className="mb-6 flex items-center justify-between">
        <div>
          <Link to="/vms" className="text-sm text-muted-foreground hover:underline">
            ← Back to VMs
          </Link>
          <h2 className="mt-1 text-2xl font-bold">{vm.name}</h2>
        </div>
        <div className="flex items-center gap-3">
          <PowerStateBadge state={vm.power_state} />
          <PowerButtons vm={vm} />
          <DeleteVMButton vmId={vm.id} vmName={vm.name} />
        </div>
      </div>

      <dl className="grid grid-cols-2 gap-4 rounded-md border p-4 text-sm">
        <div>
          <dt className="text-muted-foreground">ID</dt>
          <dd>{vm.id}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">External ID</dt>
          <dd className="font-mono text-xs">{vm.ext_id}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Cluster</dt>
          <dd>{vm.cluster_ext_id}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Organization</dt>
          <dd>{vm.organization_id}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Memory</dt>
          <dd>{vm.memory_size_mib} MiB</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">CPU</dt>
          <dd>{vm.num_sockets} sockets × {vm.num_cores_per_socket} cores</dd>
        </div>
        <div className="col-span-2">
          <dt className="text-muted-foreground">Created</dt>
          <dd>{new Date(vm.created_at).toLocaleString()}</dd>
        </div>
      </dl>
    </div>
  )
}
