import { useState } from "react"
import { toast } from "sonner"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useCreateVM } from "@/features/vms/api"
import { ApiError } from "@/lib/api"
import { useTranslation } from "react-i18next"

export function CreateVMDialog() {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const [name, setName] = useState("")
  const [clusterId, setClusterId] = useState("mock-cluster-001")
  const [memory, setMemory] = useState(1024)
  const [sockets, setSockets] = useState(1)
  const [cores, setCores] = useState(1)

  const create = useCreateVM()

  function resetForm() {
    setName("")
    setClusterId("mock-cluster-001")
    setMemory(1024)
    setSockets(1)
    setCores(1)
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    create.mutate(
      {
        name: name.trim(),
        cluster_ext_id: clusterId.trim(),
        memory_size_mib: memory,
        num_sockets: sockets,
        num_cores_per_socket: cores,
      },
      {
        onSuccess: (data) => {
          toast.success(t("vms.create.success"), {
          description: t("vms.create.successDesc", { opId: data.operation_id }),
        })
          resetForm()
          setOpen(false)
        },
        onError: (err) => {
          const msg =
            err instanceof ApiError ? `${err.code}: ${err.message}` : "Unknown error"
          toast.error(t("vms.create.error"), { description: msg })
        },
      }
    )
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button />}>
        Create VM
      </DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Create Virtual Machine</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Label htmlFor="vm-name">Name</Label>
            <Input
              id="vm-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="web-01"
              required
              maxLength={80}
            />
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="cluster-id">Cluster ID</Label>
            <Input
              id="cluster-id"
              value={clusterId}
              onChange={(e) => setClusterId(e.target.value)}
              required
            />
          </div>
          <div className="grid grid-cols-3 gap-2">
            <div className="flex flex-col gap-2">
              <Label htmlFor="memory">Memory (MiB)</Label>
              <Input
                id="memory"
                type="number"
                value={memory}
                onChange={(e) => setMemory(Number(e.target.value))}
                min={512}
                max={65536}
                required
              />
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="sockets">Sockets</Label>
              <Input
                id="sockets"
                type="number"
                value={sockets}
                onChange={(e) => setSockets(Number(e.target.value))}
                min={1}
                max={8}
                required
              />
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="cores">Cores</Label>
              <Input
                id="cores"
                type="number"
                value={cores}
                onChange={(e) => setCores(Number(e.target.value))}
                min={1}
                max={32}
                required
              />
            </div>
          </div>
          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={() => setOpen(false)}
              disabled={create.isPending}
            >
              Cancel
            </Button>
            <Button type="submit" disabled={create.isPending}>
              {create.isPending ? "Creating..." : "Create"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
