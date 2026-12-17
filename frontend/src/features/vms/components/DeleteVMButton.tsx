import { toast } from "sonner"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog"
import { Button } from "@/components/ui/button"
import { useDeleteVM } from "@/features/vms/api"
import { ApiError } from "@/lib/api"

export function DeleteVMButton({ vmId, vmName }: { vmId: number; vmName: string }) {
  const del = useDeleteVM()

  function handleDelete() {
    del.mutate(vmId, {
      onSuccess: () => toast.success(`Deleted ${vmName}`),
      onError: (err) => {
        const msg =
          err instanceof ApiError ? `${err.code}: ${err.message}` : "Unknown error"
        toast.error(msg)
      },
    })
  }

  return (
    <AlertDialog>
      <AlertDialogTrigger
        render={<Button variant="destructive" size="sm" disabled={del.isPending} />}
      >
        Delete
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete {vmName}?</AlertDialogTitle>
          <AlertDialogDescription>
            This will remove the VM from the platform and call the upstream AHV
            API to delete it. This cannot be undone.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <AlertDialogAction onClick={handleDelete} disabled={del.isPending}>
            {del.isPending ? "Deleting..." : "Delete"}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
