import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { TierRevenue } from "@/api/generated/models";
import { formatMoney } from "@/lib/money";

export function RevenuePerTierChart({ data }: { data: readonly TierRevenue[] }) {
  if (data.length === 0) {
    return <p className="text-sm text-muted-foreground">No revenue recorded yet.</p>;
  }

  const chartData = data.map((row) => ({ ...row, revenue_amount: Number(row.revenue_amount) }));

  return (
    <ResponsiveContainer width="100%" height={240}>
      <BarChart data={chartData} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
        <XAxis dataKey="ticket_type_name" stroke="var(--color-muted-foreground)" fontSize={12} />
        <YAxis stroke="var(--color-muted-foreground)" fontSize={12} />
        <Tooltip
          contentStyle={{
            backgroundColor: "var(--color-card)",
            border: "1px solid var(--color-border)",
            borderRadius: "var(--radius)",
          }}
          formatter={(value, _name, item) => [
            formatMoney(value as number, item.payload.revenue_currency),
            "Revenue",
          ]}
        />
        <Bar dataKey="revenue_amount" name="Revenue" fill="var(--color-primary)" radius={4} />
      </BarChart>
    </ResponsiveContainer>
  );
}
