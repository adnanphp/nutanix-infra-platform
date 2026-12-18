import { useState } from "react"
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
import { ApiError } from "@/lib/api"

const EVENT_TYPE_OPTIONS = [
  { value: "", label: "All events" },
  { value: "vm.created", label: "vm.created" },
  { value: "vm.powered_on", label: "vm.powered_on" },
  { value: "vm.powered_off", label: "vm.powered_off" },
  { value: "vm.restarted", label: "vm.restarted" },
  { value: "vm.deleted", label: "vm.deleted" },
]

export function EventsPage() {
  const [eventType, setEventType] = useState<string | undefined>()
  const { data, isLoading, error, refetch } = useEvents({
    event_type: eventType,
  })

  return (
    <div>
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">Events</h2>
          <p className="text-sm text-muted-foreground">
            Audit trail of VM state changes (outbox event log).
          </p>
        </div>
        <select
          value={eventType ?? ""}
          onChange={(e) => setEventType(e.target.value || undefined)}
          className="rounded-md border px-3 py-2 text-sm"
        >
          {EVENT_TYPE_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      {isLoading && <p className="text-muted-foreground">Loading events...</p>}

      {error && (
        <div className="rounded-md border border-destructive/50 p-4 text-sm text-destructive">
          {error instanceof ApiError
            ? `${error.code}: ${error.message}`
            : "Failed to load events"}
          <button onClick={() => refetch()} className="ml-2 underline">
            Retry
          </button>
        </div>
      )}

      {data && data.total === 0 && (
        <p className="text-muted-foreground">No events recorded yet.</p>
      )}

      {data && data.total > 0 && (
        <div className="rounded-md border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>ID</TableHead>
                <TableHead>Event type</TableHead>
                <TableHead>Created</TableHead>
                <TableHead>Published</TableHead>
                <TableHead>Attempts</TableHead>
                <TableHead>Payload</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.data.map((evt) => (
                <TableRow key={evt.id}>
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
                      : "pending"}
                  </TableCell>
                  <TableCell>{evt.attempts}</TableCell>
                  <TableCell>
                    <pre className="max-w-xs overflow-auto text-xs">
                      {JSON.stringify(evt.payload)}
                    </pre>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  )
}
