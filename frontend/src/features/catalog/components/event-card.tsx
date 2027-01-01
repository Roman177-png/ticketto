import { MapPin } from "lucide-react";
import { Link } from "react-router-dom";

import type { PublicEventList } from "@/api/generated/models";
import { Badge } from "@/components/ui/badge";
import { categoryLabel } from "@/features/catalog/lib/categories";
import { formatMoney } from "@/lib/money";

function priceLabel(event: PublicEventList): string {
  const min = event.total_min_price ?? event.min_price;
  const max = event.total_max_price ?? event.max_price;
  if (min === null || max === null) return "Price TBA";
  if (min === max) return formatMoney(min, "PLN");
  return `${formatMoney(min, "PLN")} – ${formatMoney(max, "PLN")}`;
}

// deterministic per-event tint so the grid isn't a row of identical tiles
function tintFor(id: string): number {
  let hash = 0;
  for (let i = 0; i < id.length; i += 1) hash = (hash * 31 + id.charCodeAt(i)) % 360;
  return hash;
}

export function EventCard({ event }: { event: PublicEventList }) {
  const starts = new Date(event.starts_at);
  const tint = tintFor(event.id);

  return (
    <Link
      to={`/events/${event.id}`}
      className="group flex h-full flex-col overflow-hidden rounded-md border border-border bg-card transition-transform duration-200 hover:-translate-y-1 hover:shadow-raised"
    >
      <div
        className="relative flex h-32 items-start justify-between p-4"
        style={{
          backgroundColor: `color-mix(in oklch, var(--primary) ${12 + (tint % 20)}%, var(--muted))`,
        }}
      >
        <Badge variant="outline" className="border-foreground/40 bg-background/80">
          {categoryLabel(event.category)}
        </Badge>
        {event.status === "sold_out" && <Badge variant="destructive">Sold out</Badge>}
        <span
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-6 right-3 font-display text-7xl font-bold opacity-15"
        >
          {event.name.charAt(0).toUpperCase()}
        </span>
      </div>

      <div className="flex flex-1 flex-col gap-3 p-5">
        <div className="flex items-start gap-3">
          <div className="flex shrink-0 flex-col items-center rounded-sm border-2 border-foreground px-2 py-1 leading-none">
            <span className="text-[0.6rem] font-semibold uppercase tracking-wider">
              {starts.toLocaleDateString(undefined, { month: "short" })}
            </span>
            <span className="font-display text-xl font-bold">{starts.getDate()}</span>
          </div>
          <h3 className="font-display text-lg font-semibold leading-tight group-hover:text-primary">
            {event.name}
          </h3>
        </div>
        <span className="flex items-center gap-1.5 text-sm text-muted-foreground">
          <MapPin className="size-4 shrink-0" />
          {event.venue_name}, {event.venue_city}
        </span>
        <div className="mt-auto flex items-center justify-between pt-2">
          <span className="font-display text-lg font-semibold">{priceLabel(event)}</span>
          <span className="text-xs font-semibold uppercase tracking-wider text-primary opacity-0 transition-opacity group-hover:opacity-100">
            View &rarr;
          </span>
        </div>
      </div>
    </Link>
  );
}
