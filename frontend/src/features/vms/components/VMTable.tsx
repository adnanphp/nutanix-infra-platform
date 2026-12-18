import { Link } from "react-router"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { DeleteVMButton } from "./DeleteVMButton"
import { PowerButtons } from "./PowerButtons"
import { PowerStateBadge } from "./PowerStateBadge"
import type { VM } from "@/features/vms/types"

export function VMTable({ vms }: { vms: VM[] }) {
  if (vms.length === 0) {
    return (
      <div className="rounded-md border p-8 text-center text-muted-foreground">
        No VMs yet. Click "Create VM" to get started.
      </div>
    )
  }

  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Name</TableHead>
            <TableHead>Status</TableHead>
            <TableHead>Memory</TableHead>
            <TableHead>CPU</TableHead>
            <TableHead>Cluster</TableHead>
            <TableHead className="text-right">Actions</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {vms.map((vm) => (
            <TableRow key={vm.id}>
              <TableCell className="font-medium">
                <Link to={`/vms/${vm.id}`} className="hover:underline">
                  {vm.name}
                </Link>
              </TableCell>
              <TableCell>
                <PowerStateBadge state={vm.power_state} />
              </TableCell>
              <TableCell>{vm.memory_size_mib} MiB</TableCell>
              <TableCell>
                {vm.num_sockets}×{vm.num_cores_per_socket}
              </TableCell>
              <TableCell className="text-xs text-muted-foreground">
                {vm.cluster_ext_id}
              </TableCell>
              <TableCell className="text-right">
                <div className="flex justify-end gap-2">
                  <PowerButtons vm={vm} />
                  <DeleteVMButton vmId={vm.id} vmName={vm.name} />
                </div>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}
