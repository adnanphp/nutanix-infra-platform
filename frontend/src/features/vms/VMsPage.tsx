import { useState } from "react"
import { useVMs } from "@/features/vms/api"
import { CreateVMDialog } from "@/features/vms/components/CreateVMDialog"
import { VMTable } from "@/features/vms/components/VMTable"
import { VMFilterBar } from "@/features/vms/components/VMFilterBar"
import { ApiError } from "@/lib/api"

export function VMsPage() {
  const [powerState, setPowerState] = useState<string | undefined>()
  const [name, setName] = useState<string | undefined>()

  const { data, isLoading, error, refetch } = useVMs({
    power_state: powerState,
    name,
  })

  return (
    <div>
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Virtual Machines</h2>
          <p className="text-sm text-muted-foreground">
            {data ? `${data.total} VM${data.total === 1 ? "" : "s"}` : "Loading..."}
          </p>
        </div>
        <CreateVMDialog />
      </div>

      <VMFilterBar
        powerState={powerState}
        name={name}
        onPowerStateChange={setPowerState}
        onNameChange={setName}
        onClear={() => {
          setPowerState(undefined)
          setName(undefined)
        }}
      />

      {isLoading && (
        <div className="rounded-md border p-8 text-center text-muted-foreground">
          Loading VMs...
        </div>
      )}

      {error && (
        <div className="rounded-md border border-destructive/50 p-8 text-center">
          <p className="text-destructive">
            {error instanceof ApiError
              ? `${error.code}: ${error.message}`
              : "Failed to load VMs"}
          </p>
          <button onClick={() => refetch()} className="mt-3 text-sm underline">
            Retry
          </button>
        </div>
      )}

      {data && <VMTable vms={data.data} />}
    </div>
  )
}
