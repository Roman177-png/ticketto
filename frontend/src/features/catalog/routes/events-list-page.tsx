import { CalendarX, ChevronLeft, ChevronRight, Search } from "lucide-react";
import { useSearchParams } from "react-router-dom";

import { useCatalogEventsList } from "@/api/generated/catalog/catalog";
import { Button } from "@/components/ui/button";
import { Card, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { EventCard } from "@/features/catalog/components/event-card";
import { CATEGORY_LABELS } from "@/features/catalog/lib/categories";

const PAGE_SIZE = 12;

export function EventsListPage() {
  const [searchParams, setSearchParams] = useSearchParams();

  const page = Number(searchParams.get("page") ?? "1");
  const q = searchParams.get("q") ?? "";
  const city = searchParams.get("city") ?? "";
  const category = searchParams.get("category") ?? "";

  const events = useCatalogEventsList({
    page,
    page_size: PAGE_SIZE,
    q: q || undefined,
    city: city || undefined,
    category: category || undefined,
  });

  const updateParams = (patch: Record<string, string | null>) => {
    const next = new URLSearchParams(searchParams);
    for (const [key, value] of Object.entries(patch)) {
      if (value) next.set(key, value);
      else next.delete(key);
    }
    if (!("page" in patch)) next.delete("page");
    setSearchParams(next);
  };

  const pageCount = Math.max(1, Math.ceil((events.data?.count ?? 0) / PAGE_SIZE));

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-10">
      <div>
        <p className="mb-2 text-xs font-semibold uppercase tracking-[0.2em] text-primary">
          The catalog
        </p>
        <h1 className="font-display text-4xl font-bold">Find your next event</h1>
        <p className="mt-1 text-muted-foreground">
          Reserved seating and general admission, all in one place.
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div className="relative max-w-xs flex-1">
          <Search className="absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            placeholder="Search events…"
            defaultValue={q}
            className="pl-9"
            onBlur={(event) => updateParams({ q: event.target.value || null })}
            onKeyDown={(event) => {
              if (event.key === "Enter") {
                updateParams({ q: (event.target as HTMLInputElement).value || null });
              }
            }}
          />
        </div>
        <Input
          placeholder="City"
          defaultValue={city}
          className="max-w-40"
          onBlur={(event) => updateParams({ city: event.target.value || null })}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              updateParams({ city: (event.target as HTMLInputElement).value || null });
            }
          }}
        />
        <Select
          value={category || "all"}
          onValueChange={(value) => updateParams({ category: value === "all" ? null : value })}
        >
          <SelectTrigger className="w-44">
            <SelectValue placeholder="All categories" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All categories</SelectItem>
            {Object.entries(CATEGORY_LABELS).map(([value, label]) => (
              <SelectItem key={value} value={value}>
                {label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {events.isLoading && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, index) => (
            <div
              key={index}
              className="h-72 animate-pulse rounded-md border border-border bg-muted"
            />
          ))}
        </div>
      )}

      {events.isError && (
        <Card className="flex flex-col items-center p-10 text-center">
          <CardTitle>Couldn't load events</CardTitle>
          <p className="text-muted-foreground">Please try again in a moment.</p>
        </Card>
      )}

      {events.data?.count === 0 && (
        <Card className="flex flex-col items-center gap-2 p-10 text-center">
          <CalendarX className="size-10 text-muted-foreground" aria-hidden="true" />
          <CardTitle>No events match these filters</CardTitle>
          <p className="text-muted-foreground">Try a different search or clear the filters.</p>
        </Card>
      )}

      {events.data && events.data.count > 0 && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {events.data.results.map((event) => (
              <EventCard key={event.id} event={event} />
            ))}
          </div>
          {pageCount > 1 && (
            <div className="flex items-center justify-between pt-2 text-sm text-muted-foreground">
              <span>
                Page {page} of {pageCount} &middot; {events.data.count} events
              </span>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={page <= 1}
                  onClick={() => updateParams({ page: String(page - 1) })}
                >
                  <ChevronLeft className="size-4" />
                  Previous
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={page >= pageCount}
                  onClick={() => updateParams({ page: String(page + 1) })}
                >
                  Next
                  <ChevronRight className="size-4" />
                </Button>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
