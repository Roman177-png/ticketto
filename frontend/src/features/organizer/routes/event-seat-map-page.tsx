import { useMemo, useState } from "react";
import { ArrowLeft } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";

import {
  useOrganizationsEventsPriceAssignmentsList,
  useOrganizationsEventsPriceTiersList,
  useOrganizationsEventsPriceTiersSeatsCreate,
  useOrganizationsEventsPriceTiersZonesCreate,
  useOrganizationsEventsRetrieve,
  useOrganizationsVenuesSeatsList,
  useOrganizationsVenuesZonesList,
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
  const zones = useOrganizationsVenuesZonesList(organizationId!, venueId!, {
    query: { enabled: Boolean(venueId) },
  });
  const priceTiers = useOrganizationsEventsPriceTiersList(organizationId!, eventId!);
  const assignments = useOrganizationsEventsPriceAssignmentsList(organizationId!, eventId!);

  const assignSeats = useOrganizationsEventsPriceTiersSeatsCreate();
  const assignZones = useOrganizationsEventsPriceTiersZonesCreate();

  const [selectedTierId, setSelectedTierId] = useState<string | undefined>();
  const [selectedSeatIds, setSelectedSeatIds] = useState<Set<string>>(new Set());
  const [selectedZoneIds, setSelectedZoneIds] = useState<Set<string>>(new Set());

  const tierById = useMemo(
    () => new Map(priceTiers.data?.map((tier) => [tier.id, tier]) ?? []),
    [priceTiers.data],
  );
  const seatTierId = useMemo(() => {
    const map = new Map<string, string>();
    for (const assignment of assignments.data ?? []) {
      if (assignment.seat_id) map.set(assignment.seat_id, assignment.price_tier_id);
    }
    return map;
  }, [assignments.data]);
  const zoneTierId = useMemo(() => {
    const map = new Map<string, string>();
    for (const assignment of assignments.data ?? []) {
      if (assignment.zone_id) map.set(assignment.zone_id, assignment.price_tier_id);
    }
    return map;
  }, [assignments.data]);

  const canvasSeats = useMemo<CanvasSeat[]>(
    () =>
      (seats.data ?? []).map((seat) => {
        const tierId = seatTierId.get(seat.id);
        return {
          id: seat.id,
          x: seat.x,
          y: seat.y,
          label: `${seat.section_name}${seat.row_name}-${seat.label}`,
          fill: tierId ? (tierById.get(tierId)?.color ?? UNASSIGNED_FILL) : UNASSIGNED_FILL,
        };
      }),
    [seats.data, seatTierId, tierById],
  );

  const handleAssign = () => {
    if (!selectedTierId) {
      toast.error("Pick a price tier first.");
      return;
    }
    const tasks: Promise<unknown>[] = [];
    if (selectedSeatIds.size > 0) {
      tasks.push(
        assignSeats.mutateAsync({
          organizationId: organizationId!,
          eventId: eventId!,
          priceTierId: selectedTierId,
          data: { seat_ids: [...selectedSeatIds] },
        }),
      );
    }
    if (selectedZoneIds.size > 0) {
      tasks.push(
        assignZones.mutateAsync({
          organizationId: organizationId!,
          eventId: eventId!,
          priceTierId: selectedTierId,
          data: { zone_ids: [...selectedZoneIds] },
        }),
      );
    }
    if (tasks.length === 0) {
      toast.error("Select at least one seat or zone.");
      return;
    }
    void Promise.all(tasks).then(
      () => {
        toast.success("Price tier assigned");
        setSelectedSeatIds(new Set());
        setSelectedZoneIds(new Set());
        void assignments.refetch();
      },
      () => toast.error("Could not assign the price tier."),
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
          <Select value={selectedTierId} onValueChange={setSelectedTierId}>
            <SelectTrigger className="w-48">
              <SelectValue placeholder="Pick a price tier" />
            </SelectTrigger>
            <SelectContent>
              {priceTiers.data?.map((tier) => (
                <SelectItem key={tier.id} value={tier.id}>
                  {tier.name}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Button
            onClick={handleAssign}
            isLoading={assignSeats.isPending || assignZones.isPending}
            disabled={selectedSeatIds.size === 0 && selectedZoneIds.size === 0}
          >
            Assign ({selectedSeatIds.size + selectedZoneIds.size})
          </Button>
        </div>
      </div>

      <div className="flex flex-1 overflow-hidden">
        <aside className="w-64 shrink-0 overflow-y-auto border-r border-border p-4">
          <h2 className="mb-3 font-display text-sm font-semibold uppercase text-muted-foreground">
            Zones
          </h2>
          <div className="flex flex-col gap-2">
            {zones.data?.map((zone) => {
              const tierId = zoneTierId.get(zone.id);
              const color = tierId ? tierById.get(tierId)?.color : undefined;
              const selected = selectedZoneIds.has(zone.id);
              return (
                <button
                  key={zone.id}
                  type="button"
                  onClick={() =>
                    setSelectedZoneIds((current) => {
                      const next = new Set(current);
                      if (next.has(zone.id)) next.delete(zone.id);
                      else next.add(zone.id);
                      return next;
                    })
                  }
                  className={`flex items-center justify-between rounded-md border px-3 py-2 text-sm ${
                    selected ? "border-ring" : "border-border"
                  }`}
                >
                  <span className="flex items-center gap-2">
                    <span
                      className="size-3 rounded-full"
                      style={{ backgroundColor: color ?? UNASSIGNED_FILL }}
                    />
                    {zone.name}
                  </span>
                  <span className="text-muted-foreground">{zone.capacity}</span>
                </button>
              );
            })}
            {zones.data?.length === 0 && (
              <p className="text-sm text-muted-foreground">No zones for this venue.</p>
            )}
          </div>
        </aside>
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
