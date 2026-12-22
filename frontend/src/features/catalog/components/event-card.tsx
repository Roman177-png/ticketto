import { CalendarDays, MapPin } from "lucide-react";
import { Link } from "react-router-dom";

import type { PublicEventList } from "@/api/generated/models";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { categoryLabel } from "@/features/catalog/lib/categories";

function priceLabel(event: PublicEventList): string {
  if (event.min_price === null || event.max_price === null) return "Price TBA";
  if (event.min_price === event.max_price) return `$${event.min_price}`;
  return `$${event.min_price} – $${event.max_price}`;
}

export function EventCard({ event }: { event: PublicEventList }) {
  return (
    <Link to={`/events/${event.id}`}>
      <Card className="flex h-full flex-col gap-3 p-5 transition-shadow hover:shadow-lg">
        <div className="flex items-start justify-between gap-2">
          <Badge variant="secondary">{categoryLabel(event.category)}</Badge>
          {event.status === "sold_out" && <Badge variant="destructive">Sold out</Badge>}
        </div>
        <h3 className="font-display text-lg font-semibold">{event.name}</h3>
        <div className="flex flex-col gap-1 text-sm text-muted-foreground">
          <span className="flex items-center gap-1.5">
            <CalendarDays className="size-4" />
            {new Date(event.starts_at).toLocaleDateString(undefined, {
              dateStyle: "medium",
            })}
          </span>
          <span className="flex items-center gap-1.5">
            <MapPin className="size-4" />
            {event.venue_name}, {event.venue_city}
          </span>
        </div>
        <div className="mt-auto pt-2 font-medium">{priceLabel(event)}</div>
      </Card>
    </Link>
  );
}
