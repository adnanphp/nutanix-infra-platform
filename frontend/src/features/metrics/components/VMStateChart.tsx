import { Bar, BarChart, CartesianGrid, XAxis, YAxis } from "recharts"
import {
  ChartContainer,
  ChartTooltip,
  ChartTooltipContent,
  type ChartConfig,
} from "@/components/ui/chart"
import type { VMPowerStateCount } from "@/features/metrics/types"

const chartConfig = {
  count: {
    label: "VMs",
    color: "var(--chart-1)",
  },
} satisfies ChartConfig

export function VMStateChart({ data }: { data: VMPowerStateCount[] }) {
  return (
    <ChartContainer config={chartConfig} className="h-48 w-full">
      <BarChart data={data} accessibilityLayer>
        <CartesianGrid vertical={false} />
        <XAxis
          dataKey="power_state"
          tickLine={false}
          tickMargin={10}
          axisLine={false}
        />
        <YAxis tickLine={false} axisLine={false} allowDecimals={false} />
        <ChartTooltip content={<ChartTooltipContent />} />
        <Bar dataKey="count" fill="var(--color-count)" radius={4} />
      </BarChart>
    </ChartContainer>
  )
}
