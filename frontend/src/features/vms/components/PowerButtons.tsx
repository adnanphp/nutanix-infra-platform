import { toast } from "sonner"
import { Button } from "@/components/ui/button"
import { usePowerVM } from "@/features/vms/api"
import { ApiError } from "@/lib/api"
import type { VM } from "@/features/vms/types"
import { useTranslation } from "react-i18next"

export function PowerButtons({ vm }: { vm: VM }) {
  const { t } = useTranslation()
  const power = usePowerVM()

  function act(action: "on" | "off" | "restart") {
    power.mutate(
      { id: vm.id, action },
      {
        onSuccess: () => toast.success(t("vms.power.success"), { description: `${vm.name}: ${action}` }),
        onError: (err) => {
          const msg =
            err instanceof ApiError ? `${err.code}: ${err.message}` : "Unknown error"
          toast.error(t("vms.power.error"), { description: msg })
        },
      }
    )
  }

  return (
    <div className="flex gap-1">
      <Button
        variant="outline"
        size="sm"
        disabled={power.isPending || vm.power_state === "ON"}
        onClick={() => act("on")}
      >
        On
      </Button>
      <Button
        variant="outline"
        size="sm"
        disabled={power.isPending || vm.power_state === "OFF"}
        onClick={() => act("off")}
      >
        Off
      </Button>
      <Button
        variant="outline"
        size="sm"
        disabled={power.isPending || vm.power_state === "OFF"}
        onClick={() => act("restart")}
      >
        Restart
      </Button>
    </div>
  )
}
