import { useMemo, useState } from "react";
import { ArrowLeft } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";

import {
  useOrganizationsEventsPriceAssignmentsList,
  useOrganizationsEventsRetrieve,
  useOrganizationsEventsTicketTypesList,
  useOrganizationsEventsTicketTypesSeatsCreate,
  useOrganizationsVenuesSeatsList,
} from "@/api/generated/organizations/organizations";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import type { CanvasSeat } from "@/features/venue-editor/components/seat-node";
import { SeatCanvas } from "@/features/venue-editor/components/seat-canvas";

const UNASSIGNED_FILL = "#cbd5e1";

export function EventSeatMapPage() {
  const { organizationId, eventId } = useParams<{ organizationId: string; eventId: string }>();
  const event = useOrganizationsEventsRetrieve(organizationId!, eventId!);
  const venueId = event.data?.venue_id;

  const seats = useOrganizationsVenuesSeatsList(organizationId!, venueId!, {
    query: { enabled: Boolean(venueId) },
  });
  const ticketTypes = useOrganizationsEventsTicketTypesList(organizationId!, eventId!);
  const assignments = useOrganizationsEventsPriceAssignmentsList(organizationId!, eventId!);

  const assignSeats = useOrganizationsEventsTicketTypesSeatsCreate();

  const [selectedTypeId, setSelectedTypeId] = useState<string | undefined>();
  const [selectedSeatIds, setSelectedSeatIds] = useState<Set<string>>(new Set());

  const typeById = useMemo(
    () => new Map(ticketTypes.data?.map((type) => [type.id, type]) ?? []),
    [ticketTypes.data],
  );
  const seatTypeId = useMemo(() => {
    const map = new Map<string, string>();
    for (const assignment of assignments.data ?? []) {
      map.set(assignment.seat_id, assignment.ticket_type_id);
    }
    return map;
  }, [assignments.data]);

  const canvasSeats = useMemo<CanvasSeat[]>(
    () =>
      (seats.data ?? []).map((seat) => {
        const typeId = seatTypeId.get(seat.id);
        return {
          id: seat.id,
          x: seat.x,
          y: seat.y,
          label: `${seat.section_name}${seat.row_name}-${seat.label}`,
          fill: typeId ? (typeById.get(typeId)?.color ?? UNASSIGNED_FILL) : UNASSIGNED_FILL,
        };
      }),
    [seats.data, seatTypeId, typeById],
  );

  const handleAssign = () => {
    if (!selectedTypeId) {
      toast.error("Pick a ticket type first.");
      return;
    }
    if (selectedSeatIds.size === 0) {
      toast.error("Select at least one seat.");
      return;
    }
    assignSeats.mutate(
      {
        organizationId: organizationId!,
        eventId: eventId!,
        ticketTypeId: selectedTypeId,
        data: { seat_ids: [...selectedSeatIds] },
      },
      {
        onSuccess: () => {
          toast.success("Ticket type assigned");
          setSelectedSeatIds(new Set());
          void assignments.refetch();
        },
        onError: () => toast.error("Could not assign the ticket type."),
      },
    );
  };

  if (event.isLoading || seats.isLoading) {
    return <p className="p-6 text-muted-foreground">Loading seat map…</p>;
  }

  return (
    <div className="flex h-[75vh] min-h-[480px] flex-col">
      <div className="flex flex-wrap items-center gap-3 border-b border-border p-4">
        <Link
          to={`/organizer/${organizationId}/events/${eventId}`}
          className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-4" />
          Back to event
        </Link>
        <h1 className="font-display text-lg font-semibold">{event.data?.name} — seat map</h1>

        <div className="ml-auto flex items-center gap-2">
          <Select value={selectedTypeId} onValueChange={setSelectedTypeId}>
            <SelectTrigger className="w-48">
              <SelectValue placeholder="Pick a ticket type" />
            </SelectTrigger>
            <SelectContent>
              {ticketTypes.data
                ?.filter((type) => type.capacity === null)
                .map((type) => (
                  <SelectItem key={type.id} value={type.id}>
                    {type.name}
                  </SelectItem>
                ))}
            </SelectContent>
          </Select>
          <Button
            onClick={handleAssign}
            isLoading={assignSeats.isPending}
            disabled={selectedSeatIds.size === 0}
          >
            Assign ({selectedSeatIds.size})
          </Button>
        </div>
      </div>

      <div className="flex flex-1 overflow-hidden">
        <SeatCanvas
          seats={canvasSeats}
          selectedIds={selectedSeatIds}
          onSelectionChange={setSelectedSeatIds}
          tool="select"
          className="flex-1 bg-muted/20"
        />
      </div>
    </div>
  );
}
