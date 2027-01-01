import { CalendarDays, MapPin } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { useCatalogEventsRetrieve } from "@/api/generated/catalog/catalog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ResaleListings } from "@/features/catalog/components/resale-listings";
import { categoryLabel } from "@/features/catalog/lib/categories";
import { formatMoney } from "@/lib/money";

export function EventDetailPage() {
  const { eventId } = useParams<{ eventId: string }>();
  const event = useCatalogEventsRetrieve(eventId!);

  if (event.isLoading) {
    return (
      <div className="mx-auto max-w-3xl animate-pulse px-4 py-10 sm:px-6">
        <div className="h-40 rounded-md bg-muted" />
        <div className="mt-6 h-8 w-2/3 rounded bg-muted" />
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
  const starts = new Date(data.starts_at);

  return (
    <div className="pb-24">
      <div className="border-b-2 border-foreground bg-secondary">
        <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6 sm:py-14">
          <div className="flex items-center gap-2">
            <Badge variant="outline" className="border-foreground/40">
              {categoryLabel(data.category)}
            </Badge>
            {data.status === "sold_out" && <Badge variant="destructive">Sold out</Badge>}
          </div>
          <h1 className="mt-3 text-balance font-display text-4xl font-bold leading-[1.02] sm:text-5xl">
            {data.name}
          </h1>
          <div className="mt-5 flex flex-wrap gap-x-6 gap-y-2 text-sm text-foreground/80">
            <span className="flex items-center gap-1.5">
              <CalendarDays className="size-4" />
              {starts.toLocaleString(undefined, { dateStyle: "full", timeStyle: "short" })}
            </span>
            <span className="flex items-center gap-1.5">
              <MapPin className="size-4" />
              {data.venue_name}, {data.venue_city}
            </span>
          </div>
        </div>
      </div>

      <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
        {data.description && (
          <p className="max-w-2xl text-foreground/90">{data.description}</p>
        )}

        <div className="mt-10 flex flex-col gap-3">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-xl font-semibold">Tickets</h2>
            {data.status !== "sold_out" && (
              <Button asChild>
                <Link to={`/events/${data.id}/seats`}>Select seats</Link>
              </Button>
            )}
          </div>
          {data.price_tiers.length === 0 && (
            <p className="text-muted-foreground">Pricing isn&apos;t available yet.</p>
          )}
          <div className="divide-y divide-dashed divide-border rounded-md border-2 border-foreground">
            {data.price_tiers.map((tier) => (
              <div key={tier.id} className="flex items-center justify-between gap-4 p-4">
                <span className="flex items-center gap-2.5 font-medium">
                  <span
                    className="size-3 shrink-0 rounded-full"
                    style={{ backgroundColor: tier.color }}
                    aria-hidden="true"
                  />
                  {tier.name}
                </span>
                <span className="flex flex-col items-end">
                  <span className="font-display text-lg font-semibold">
                    {formatMoney(tier.total_price_amount, tier.price_currency)}
                  </span>
                  <span className="text-xs text-muted-foreground">incl. service fee</span>
                </span>
              </div>
            ))}
          </div>
        </div>

        <ResaleListings eventId={data.id} />
      </div>
    </div>
  );
}
