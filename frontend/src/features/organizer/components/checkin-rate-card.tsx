import type { CheckInRate } from "@/api/generated/models";

export function CheckInRateCard({ rate }: { rate: CheckInRate }) {
  return (
    <div className="flex flex-col gap-1 rounded-md border border-border p-4">
      <p className="text-sm text-muted-foreground">Checked in</p>
      <p className="font-display text-3xl font-semibold">{rate.percentage.toFixed(0)}%</p>
      <p className="text-sm text-muted-foreground">
        {rate.checked_in} of {rate.tickets_valid} valid tickets
      </p>
    </div>
  );
}
