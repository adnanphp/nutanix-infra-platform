import { useTranslation } from "react-i18next"
import { useMetrics } from "@/features/metrics/api"
import { VMStateChart } from "@/features/metrics/components/VMStateChart"
import { EventsOverTimeChart } from "@/features/metrics/components/EventsOverTimeChart"
import { OperationsChart } from "@/features/metrics/components/OperationsChart"
import { Skeleton } from "@/components/ui/skeleton"
import { ApiError } from "@/lib/api"

export function MetricsPage() {
  const { t } = useTranslation()
  const { data, isLoading, error, refetch } = useMetrics()

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold">{t("metrics.title")}</h2>
        <p className="text-sm text-muted-foreground">{t("metrics.subtitle")}</p>
      </div>

      {isLoading && !data && (
        <div className="grid gap-4 md:grid-cols-2">
          {Array.from({ length: 3 }).map((_, i) => (
            <div key={i} className="rounded-md border p-4">
              <Skeleton className="mb-4 h-4 w-32" />
              <Skeleton className="h-48 w-full" />
            </div>
          ))}
        </div>
      )}

      {error && (
        <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
          {error instanceof ApiError
            ? `${error.code}: ${error.message}`
            : "Failed to load metrics"}
          <button onClick={() => refetch()} className="ml-2 underline">
            {t("common.retry")}
          </button>
        </div>
      )}

      {data && (
        <div className="grid gap-4 md:grid-cols-2">
          <div className="rounded-md border p-4">
            <h3 className="mb-2 text-sm font-medium">{t("metrics.vmByState")}</h3>
            <VMStateChart data={data.vm_by_state} />
          </div>
          <div className="rounded-md border p-4">
            <h3 className="mb-2 text-sm font-medium">{t("metrics.eventsOverTime")}</h3>
            <EventsOverTimeChart data={data.events_over_time} />
          </div>
          <div className="rounded-md border p-4 md:col-span-2">
            <h3 className="mb-2 text-sm font-medium">{t("metrics.operationsOverTime")}</h3>
            <OperationsChart data={data.operations_over_time} />
          </div>
        </div>
      )}
    </div>
  )
}
