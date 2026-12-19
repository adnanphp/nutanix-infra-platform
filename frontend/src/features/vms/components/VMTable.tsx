import { useRef } from "react"
import { Link } from "react-router"
import { useVirtualizer } from "@tanstack/react-virtual"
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

const ROW_HEIGHT = 52

export function VMTable({ vms }: { vms: VM[] }) {
  const parentRef = useRef<HTMLDivElement>(null)

  const rowVirtualizer = useVirtualizer({
    count: vms.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => ROW_HEIGHT,
    overscan: 10,
    useFlushSync: false,
  })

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
      </Table>
      <div
        ref={parentRef}
        className="max-h-[480px] overflow-auto"
        style={{ height: `${Math.min(vms.length * ROW_HEIGHT, 480)}px` }}
      >
        <div
          style={{
            height: `${rowVirtualizer.getTotalSize()}px`,
            width: "100%",
            position: "relative",
          }}
        >
          {rowVirtualizer.getVirtualItems().map((virtualRow) => {
            const vm = vms[virtualRow.index]
            return (
              <div
                key={vm.id}
                style={{
                  position: "absolute",
                  top: 0,
                  left: 0,
                  width: "100%",
                  height: `${virtualRow.size}px`,
                  transform: `translateY(${virtualRow.start}px)`,
                }}
              >
                <Table>
                  <TableBody>
                    <TableRow>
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
                  </TableBody>
                </Table>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
