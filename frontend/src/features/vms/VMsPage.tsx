import { useState } from "react"
import { useTranslation } from "react-i18next"
import { useVMs } from "@/features/vms/api"
import { CreateVMDialog } from "@/features/vms/components/CreateVMDialog"
import { VMTable } from "@/features/vms/components/VMTable"
import { VMFilterBar } from "@/features/vms/components/VMFilterBar"
import { Skeleton } from "@/components/ui/skeleton"
import { ApiError } from "@/lib/api"

export function VMsPage() {
  const { t } = useTranslation()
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
          <h2 className="text-2xl font-bold">{t("vms.title")}</h2>
          <p className="text-sm text-muted-foreground">
            {data ? t("vms.count", { count: data.total }) : t("common.loading")}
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

      {isLoading && !data && (
        <div className="rounded-md border">
          <div className="space-y-3 p-4">
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="flex items-center gap-4">
                <Skeleton className="h-4 w-32" />
                <Skeleton className="h-4 w-16" />
                <Skeleton className="h-4 w-24" />
                <Skeleton className="ml-auto h-8 w-20" />
              </div>
            ))}
          </div>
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
