import { useState } from "react"
import { useTranslation } from "react-i18next"
import { Input } from "@/components/ui/input"
import { Button } from "@/components/ui/button"
import { useOperation } from "@/features/operations/api"
import { useOperationEvents } from "@/features/operations/useOperationEvents"
import { Skeleton } from "@/components/ui/skeleton"
import { ApiError } from "@/lib/api"

export function OperationsPage() {
  const { t } = useTranslation()
  const [opIdInput, setOpIdInput] = useState("")
  const [opId, setOpId] = useState<number | null>(null)

  // Polling fallback (from 10.3)
  const polled = useOperation(opId ?? 0)
  // SSE live updates (from 10.6)
  const live = useOperationEvents(opId)

  // Prefer the SSE event when available, fall back to polled data
  const current = live.event ?? polled.data ?? null

  function handleTrack(e: React.FormEvent) {
    e.preventDefault()
    const n = Number(opIdInput)
    if (n > 0) setOpId(n)
  }

  return (
    <div>
      <h2 className="mb-2 text-2xl font-bold">{t("operations.title")}</h2>
      <p className="mb-6 text-sm text-muted-foreground">
        {t("operations.subtitle")}
      </p>

      <form onSubmit={handleTrack} className="mb-6 flex gap-2">
        <Input
          type="number"
          placeholder={t("operations.placeholder")}
          value={opIdInput}
          onChange={(e) => setOpIdInput(e.target.value)}
          className="max-w-xs"
        />
        <Button type="submit">{t("operations.track")}</Button>
      </form>

      {opId && live.error && (
        <div className="mb-4 rounded-md border border-destructive/50 p-4 text-sm text-destructive">
          {t("operations.sseError", { message: live.error })}
        </div>
      )}

      {opId && polled.error && !live.event && (
        <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
          {polled.error instanceof ApiError
            ? `${polled.error.code}: ${polled.error.message}`
            : t("operations.loadError")}
        </div>
      )}

      {opId && current && (
        <div className="rounded-md border p-4">
          <div className="mb-4 flex items-center gap-2">
            <span
              className={`inline-block h-2 w-2 rounded-full ${
                live.connected ? "bg-green-500" : "bg-muted-foreground"
              }`}
              aria-live="polite"
              aria-label={live.connected ? t("operations.connected") : t("operations.polling")}
            />
            <span className="text-xs text-muted-foreground">
              {live.connected ? t("operations.connected") : t("operations.polling")}
            </span>
          </div>

          <dl className="grid grid-cols-2 gap-3 text-sm">
            <div>
              <dt className="text-muted-foreground">{t("operations.fields.operation")}</dt>
              <dd>#{current.operation_id}</dd>
            </div>
            <div>
              <dt className="text-muted-foreground">{t("operations.fields.status")}</dt>
              <dd className="font-medium">{current.status}</dd>
            </div>
            <div>
              <dt className="text-muted-foreground">{t("operations.fields.action")}</dt>
              <dd>{current.action ?? "—"}</dd>
            </div>
            <div>
              <dt className="text-muted-foreground">{t("operations.fields.vm")}</dt>
              <dd className="font-mono text-xs">{current.vm_ext_id || "—"}</dd>
            </div>
            <div className="col-span-2">
              <dt className="text-muted-foreground">{t("operations.fields.message")}</dt>
              <dd>{current.message || "—"}</dd>
            </div>
            {current.result && (
              <div className="col-span-2">
                <dt className="text-muted-foreground">{t("operations.fields.result")}</dt>
                <dd>
                  <pre className="overflow-auto rounded bg-muted p-2 text-xs">
                    {JSON.stringify(current.result, null, 2)}
                  </pre>
                </dd>
              </div>
            )}
          </dl>
        </div>
      )}

      {opId && !current && polled.isLoading && (
        <div className="rounded-md border p-4">
          <Skeleton className="mb-4 h-4 w-24" />
          <div className="grid grid-cols-2 gap-3">
            {Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="space-y-1">
                <Skeleton className="h-3 w-16" />
                <Skeleton className="h-4 w-28" />
              </div>
            ))}
          </div>
        </div>
      )}

      {opId && !current && !polled.isLoading && (
        <p className="text-muted-foreground">Waiting for operation data...</p>
      )}
    </div>
  )
}
