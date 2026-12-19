import { useRef, useState } from "react"
import { useVirtualizer } from "@tanstack/react-virtual"
import { useTranslation } from "react-i18next"
import { useEvents } from "@/features/events/api"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { Badge } from "@/components/ui/badge"
import { Skeleton } from "@/components/ui/skeleton"
import { ApiError } from "@/lib/api"

export function EventsPage() {
  const { t } = useTranslation()
  const [eventType, setEventType] = useState<string | undefined>()
  const { data, isLoading, error, refetch } = useEvents({
    event_type: eventType,
  })

  const parentRef = useRef<HTMLDivElement>(null)
  const events = data?.data ?? []
  const rowVirtualizer = useVirtualizer({
    count: events.length,
    getScrollElement: () => parentRef.current,
    estimateSize: () => 56,
    overscan: 10,
    useFlushSync: false,
  })

  const eventTypeOptions = [
    { value: "", label: t("events.filter.all") },
    { value: "vm.created", label: t("events.filter.vmCreated") },
    { value: "vm.powered_on", label: t("events.filter.vmPoweredOn") },
    { value: "vm.powered_off", label: t("events.filter.vmPoweredOff") },
    { value: "vm.restarted", label: t("events.filter.vmRestarted") },
    { value: "vm.deleted", label: t("events.filter.vmDeleted") },
  ]

  return (
    <div>
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">{t("events.title")}</h2>
          <p className="text-sm text-muted-foreground">{t("events.subtitle")}</p>
        </div>
        <select
          value={eventType ?? ""}
          onChange={(e) => setEventType(e.target.value || undefined)}
          className="rounded-md border px-3 py-2 text-sm"
        >
          {eventTypeOptions.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      {isLoading && !data && (
        <div className="rounded-md border">
          <div className="space-y-3 p-4">
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="flex items-center gap-4">
                <Skeleton className="h-4 w-8" />
                <Skeleton className="h-4 w-24" />
                <Skeleton className="h-4 w-32" />
                <Skeleton className="h-4 w-16" />
              </div>
            ))}
          </div>
        </div>
      )}

      {error && (
        <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
          {error instanceof ApiError
            ? `${error.code}: ${error.message}`
            : "Failed to load events"}
          <button onClick={() => refetch()} className="ml-2 underline">
            {t("common.retry")}
          </button>
        </div>
      )}

      {data && data.total === 0 && (
        <p className="text-muted-foreground">{t("events.empty")}</p>
      )}

      {data && data.total > 0 && (
        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>{t("events.columns.id")}</TableHead>
                <TableHead>{t("events.columns.eventType")}</TableHead>
                <TableHead>{t("events.columns.created")}</TableHead>
                <TableHead>{t("events.columns.published")}</TableHead>
                <TableHead>{t("events.columns.attempts")}</TableHead>
                <TableHead>{t("events.columns.payload")}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {events.length > 0 && (
                <TableRow>
                  <TableCell colSpan={6} className="p-0">
                    <div
                      ref={parentRef}
                      className="max-h-[480px] overflow-auto"
                      style={{ height: `${Math.min(events.length * 56, 480)}px` }}
                    >
                      <div
                        style={{
                          height: `${rowVirtualizer.getTotalSize()}px`,
                          width: "100%",
                          position: "relative",
                        }}
                      >
                        {rowVirtualizer.getVirtualItems().map((virtualRow) => {
                          const evt = events[virtualRow.index]
                          return (
                            <div
                              key={evt.id}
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
                                    <TableCell>{evt.id}</TableCell>
                                    <TableCell>
                                      <Badge variant="secondary">{evt.event_type}</Badge>
                                    </TableCell>
                                    <TableCell className="text-xs">
                                      {new Date(evt.created_at).toLocaleString()}
                                    </TableCell>
                                    <TableCell className="text-xs">
                                      {evt.published_at
                                        ? new Date(evt.published_at).toLocaleString()
                                        : t("events.pending")}
                                    </TableCell>
                                    <TableCell>{evt.attempts}</TableCell>
                                    <TableCell>
                                      <pre className="max-w-xs overflow-auto text-xs">
                                        {JSON.stringify(evt.payload)}
                                      </pre>
                                    </TableCell>
                                  </TableRow>
                                </TableBody>
                              </Table>
                            </div>
                          )
                        })}
                      </div>
                    </div>
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  )
}
