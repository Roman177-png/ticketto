import { ArrowDown, ArrowUp, CalendarDays } from "lucide-react";
import { Link, useParams, useSearchParams } from "react-router-dom";

import { useOrganizationsEventsList } from "@/api/generated/organizations/organizations";
import { Card, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { CreateEventDialog } from "@/features/organizer/components/create-event-dialog";
import { EventStatusBadge } from "@/features/organizer/components/event-status-badge";
import { EventTransitionButtons } from "@/features/organizer/components/event-transition-buttons";
import { PaginationControls } from "@/features/organizer/components/pagination-controls";
import { STATUS_LABELS } from "@/features/organizer/lib/event-status";

const PAGE_SIZE = 10;

const SORTABLE_COLUMNS: { field: string; label: string }[] = [
  { field: "name", label: "Name" },
  { field: "starts_at", label: "Starts" },
  { field: "status", label: "Status" },
];

export function EventsListPage() {
  const { organizationId } = useParams<{ organizationId: string }>();
  const [searchParams, setSearchParams] = useSearchParams();

  const page = Number(searchParams.get("page") ?? "1");
  const ordering = searchParams.get("ordering") ?? "starts_at";
  const status = searchParams.get("status") ?? "";
  const search = searchParams.get("search") ?? "";

  const events = useOrganizationsEventsList(organizationId!, {
    page,
    page_size: PAGE_SIZE,
    ordering,
    status: status || undefined,
    search: search || undefined,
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

  const toggleOrdering = (field: string) => {
    const isActive = ordering === field || ordering === `-${field}`;
    const next = isActive && !ordering.startsWith("-") ? `-${field}` : field;
    updateParams({ ordering: next });
  };

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-display text-2xl font-semibold">Events</h1>
          <p className="text-muted-foreground">Take an event from draft to on sale from here.</p>
        </div>
        <CreateEventDialog organizationId={organizationId!} />
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <Input
          placeholder="Search events…"
          defaultValue={search}
          onBlur={(event) => updateParams({ search: event.target.value || null })}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              updateParams({ search: (event.target as HTMLInputElement).value || null });
            }
          }}
          className="max-w-xs"
        />
        <Select
          value={status || "all"}
          onValueChange={(value) => updateParams({ status: value === "all" ? null : value })}
        >
          <SelectTrigger className="w-48">
            <SelectValue placeholder="All statuses" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All statuses</SelectItem>
            {Object.entries(STATUS_LABELS).map(([value, label]) => (
              <SelectItem key={value} value={value}>
                {label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {events.isLoading && <p className="text-muted-foreground">Loading events…</p>}

      {events.data?.count === 0 && (
        <Card className="flex flex-col items-center p-10 text-center">
          <CalendarDays className="mb-4 size-10 text-muted-foreground" aria-hidden="true" />
          <CardTitle>No events match these filters</CardTitle>
        </Card>
      )}

      {events.data && events.data.count > 0 && (
        <>
          <Table>
            <TableHeader>
              <TableRow>
                {SORTABLE_COLUMNS.map((column) => (
                  <TableHead key={column.field}>
                    <button
                      type="button"
                      className="inline-flex items-center gap-1 hover:text-foreground"
                      onClick={() => toggleOrdering(column.field)}
                    >
                      {column.label}
                      {ordering === column.field && <ArrowUp className="size-3" />}
                      {ordering === `-${column.field}` && <ArrowDown className="size-3" />}
                    </button>
                  </TableHead>
                ))}
                <TableHead>Venue</TableHead>
                <TableHead>Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {events.data.results.map((event) => (
                <TableRow key={event.id}>
                  <TableCell>
                    <Link
                      to={`/organizer/${organizationId}/events/${event.id}`}
                      className="font-medium hover:underline"
                    >
                      {event.name}
                    </Link>
                  </TableCell>
                  <TableCell>{new Date(event.starts_at).toLocaleString()}</TableCell>
                  <TableCell>
                    <EventStatusBadge status={event.status} />
                  </TableCell>
                  <TableCell>{event.venue_name}</TableCell>
                  <TableCell>
                    <EventTransitionButtons
                      organizationId={organizationId!}
                      eventId={event.id}
                      status={event.status}
                    />
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <PaginationControls
            page={page}
            pageSize={PAGE_SIZE}
            count={events.data.count}
            onPageChange={(nextPage) => updateParams({ page: String(nextPage) })}
          />
        </>
      )}
    </div>
  );
}
