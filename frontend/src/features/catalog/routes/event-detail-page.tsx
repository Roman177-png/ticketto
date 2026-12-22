import { CalendarDays, MapPin } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { useCatalogEventsRetrieve } from "@/api/generated/catalog/catalog";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { categoryLabel } from "@/features/catalog/lib/categories";

export function EventDetailPage() {
  const { eventId } = useParams<{ eventId: string }>();
  const event = useCatalogEventsRetrieve(eventId!);

  if (event.isLoading) {
    return (
      <div className="mx-auto max-w-3xl animate-pulse px-4 py-10">
        <div className="h-8 w-2/3 rounded bg-muted" />
        <div className="mt-4 h-24 rounded bg-muted" />
      </div>
    );
  }

  if (event.isError || !event.data) {
    return (
      <div className="mx-auto flex max-w-3xl flex-col items-center gap-3 px-4 py-20 text-center">
        <h1 className="font-display text-2xl font-semibold">Event not found</h1>
        <p className="text-muted-foreground">
          It may have been cancelled, or the link is wrong.
        </p>
        <Link to="/events" className="text-sm font-medium hover:underline">
          Back to all events
        </Link>
      </div>
    );
  }

  const data = event.data;

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-6 px-4 py-10">
      <div className="flex flex-col gap-2">
        <div className="flex items-center gap-2">
          <Badge variant="secondary">{categoryLabel(data.category)}</Badge>
          {data.status === "sold_out" && <Badge variant="destructive">Sold out</Badge>}
        </div>
        <h1 className="font-display text-3xl font-semibold">{data.name}</h1>
        <div className="flex flex-wrap gap-4 text-muted-foreground">
          <span className="flex items-center gap-1.5">
            <CalendarDays className="size-4" />
            {new Date(data.starts_at).toLocaleString(undefined, { dateStyle: "full", timeStyle: "short" })}
          </span>
          <span className="flex items-center gap-1.5">
            <MapPin className="size-4" />
            {data.venue_name}, {data.venue_city}
          </span>
        </div>
      </div>

      {data.description && <p className="text-foreground/90">{data.description}</p>}

      <div className="flex flex-col gap-3">
        <h2 className="font-display text-lg font-semibold">Tickets</h2>
        {data.price_tiers.length === 0 && (
          <p className="text-muted-foreground">Pricing isn't available yet.</p>
        )}
        <div className="flex flex-col gap-2">
          {data.price_tiers.map((tier) => (
            <Card key={tier.id}>
              <CardContent className="flex items-center justify-between p-4">
                <span className="flex items-center gap-2 font-medium">
                  <span
                    className="size-3 rounded-full"
                    style={{ backgroundColor: tier.color }}
                    aria-hidden="true"
                  />
                  {tier.name}
                </span>
                <span className="font-medium">
                  {tier.price_amount} {tier.price_currency}
                </span>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </div>
  );
}
