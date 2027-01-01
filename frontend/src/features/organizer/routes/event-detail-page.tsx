import { ArrowLeft } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import {
  useOrganizationsEventsRetrieve,
  useOrganizationsEventsTicketTypesList,
} from "@/api/generated/organizations/organizations";
import { Button } from "@/components/ui/button";
import { CancellationRefundReport } from "@/features/organizer/components/cancellation-refund-report";
import { CreateTicketTypeDialog } from "@/features/organizer/components/create-ticket-type-dialog";
import { EventStatusBadge } from "@/features/organizer/components/event-status-badge";
import { EventTransitionButtons } from "@/features/organizer/components/event-transition-buttons";
import { WaitingRoomToggle } from "@/features/organizer/components/waiting-room-toggle";
import { formatMoney } from "@/lib/money";

export function EventDetailPage() {
  const { organizationId, eventId } = useParams<{ organizationId: string; eventId: string }>();
  const event = useOrganizationsEventsRetrieve(organizationId!, eventId!);
  const ticketTypes = useOrganizationsEventsTicketTypesList(organizationId!, eventId!);

  if (event.isLoading) {
    return <p className="text-muted-foreground">Loading event…</p>;
  }

  if (!event.data) {
    return <p className="text-destructive">This event could not be found.</p>;
  }

  return (
    <div className="flex flex-col gap-6">
      <Link
        to={`/organizer/${organizationId}/events`}
        className="inline-flex w-fit items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" />
        Back to events
      </Link>

      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <h1 className="font-display text-2xl font-semibold">{event.data.name}</h1>
          <EventStatusBadge status={event.data.status} />
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" asChild>
            <Link to={`/organizer/${organizationId}/events/${eventId}/analytics`}>Analytics</Link>
          </Button>
          <EventTransitionButtons
            organizationId={organizationId!}
            eventId={eventId!}
            status={event.data.status}
          />
        </div>
      </div>

      <dl className="grid grid-cols-2 gap-4 text-sm sm:grid-cols-4">
        <div>
          <dt className="text-muted-foreground">Venue</dt>
          <dd>{event.data.venue_name}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Starts</dt>
          <dd>{new Date(event.data.starts_at).toLocaleString()}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Ends</dt>
          <dd>{new Date(event.data.ends_at).toLocaleString()}</dd>
        </div>
        <div>
          <dt className="text-muted-foreground">Max tickets / person</dt>
          <dd>{event.data.max_tickets_per_person ?? "No limit"}</dd>
        </div>
      </dl>

      <WaitingRoomToggle organizationId={organizationId!} eventId={eventId!} />

      {event.data.status === "cancelled" && (
        <CancellationRefundReport organizationId={organizationId!} eventId={eventId!} />
      )}

      <div className="flex flex-col gap-4">
        <div className="flex items-center justify-between">
          <h2 className="font-display text-lg font-semibold">Ticket types</h2>
          <div className="flex items-center gap-2">
            <Button variant="outline" asChild>
              <Link to={`/organizer/${organizationId}/events/${eventId}/seat-map`}>
                Seat map
              </Link>
            </Button>
            <CreateTicketTypeDialog organizationId={organizationId!} eventId={eventId!} />
          </div>
        </div>

        {ticketTypes.data?.length === 0 && (
          <p className="text-muted-foreground">No ticket types yet.</p>
        )}

        <div className="flex flex-wrap gap-3">
          {ticketTypes.data?.map((type) => (
            <div
              key={type.id}
              className="flex items-center gap-2 rounded-lg border border-border px-4 py-2"
            >
              <span
                className="size-3 rounded-full"
                style={{ backgroundColor: type.color }}
                aria-hidden="true"
              />
              <span className="font-medium">{type.name}</span>
              <span className="text-muted-foreground">
                {formatMoney(type.price_amount, type.price_currency)}
              </span>
              <span className="text-xs text-muted-foreground">
                {type.capacity !== null ? `GA · ${type.sold}/${type.capacity}` : "Seated"}
              </span>
              {type.visibility === "hidden" && (
                <span className="text-xs text-muted-foreground">Hidden</span>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
