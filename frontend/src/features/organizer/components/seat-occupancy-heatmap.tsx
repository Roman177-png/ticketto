import { useMemo } from "react";

import { useOrganizationsEventsAnalyticsSeatOccupancyList } from "@/api/generated/organizations/organizations";

const SEAT_RADIUS = 10;

const COLOR_BY_STATUS: Record<string, string> = {
  sold: "var(--color-primary)",
  held: "var(--color-accent)",
  blocked: "var(--color-muted-foreground)",
  available: "var(--color-border)",
};

interface SeatOccupancyHeatmapProps {
  organizationId: string;
  eventId: string;
}

export function SeatOccupancyHeatmap({ organizationId, eventId }: SeatOccupancyHeatmapProps) {
  const occupancy = useOrganizationsEventsAnalyticsSeatOccupancyList(organizationId, eventId);
  const seats = useMemo(() => occupancy.data ?? [], [occupancy.data]);

  const bounds = useMemo(() => {
    if (seats.length === 0) return { minX: 0, minY: 0, width: 400, height: 300 };
    const xs = seats.map((seat) => seat.x);
    const ys = seats.map((seat) => seat.y);
    const minX = Math.min(...xs) - 30;
    const minY = Math.min(...ys) - 30;
    return {
      minX,
      minY,
      width: Math.max(...xs) - minX + 30,
      height: Math.max(...ys) - minY + 30,
    };
  }, [seats]);

  if (seats.length === 0) {
    return <p className="text-sm text-muted-foreground">No seat map yet for this event.</p>;
  }

  const sold = seats.filter((seat) => seat.status === "sold").length;

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <h3 className="font-display text-lg font-semibold">Seat occupancy</h3>
        <p className="text-sm text-muted-foreground">
          {sold} / {seats.length} sold
        </p>
      </div>
      <svg
        viewBox={`${bounds.minX} ${bounds.minY} ${bounds.width} ${bounds.height}`}
        role="img"
        aria-label="Seat occupancy heatmap"
        className="max-h-80 w-full rounded-md border border-border bg-card"
      >
        {seats.map((seat) => (
          <circle
            key={seat.seat_id}
            cx={seat.x}
            cy={seat.y}
            r={SEAT_RADIUS}
            fill={COLOR_BY_STATUS[seat.status] ?? COLOR_BY_STATUS.available}
          >
            <title>
              Row {seat.row_name} · Seat {seat.seat_label} — {seat.status}
            </title>
          </circle>
        ))}
      </svg>
      <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
        {Object.entries(COLOR_BY_STATUS).map(([status, color]) => (
          <span key={status} className="flex items-center gap-1.5">
            <span
              className="size-2.5 rounded-full"
              style={{ backgroundColor: color }}
              aria-hidden="true"
            />
            {status}
          </span>
        ))}
      </div>
    </div>
  );
}
