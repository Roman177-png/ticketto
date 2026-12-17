import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowLeft } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";

import {
  useOrganizationsVenuesLayoutCreate,
  useOrganizationsVenuesLayoutRetrieve,
  useOrganizationsVenuesRetrieve,
} from "@/api/generated/organizations/organizations";
import type { CanvasSeat } from "@/features/venue-editor/components/seat-node";
import { EditorToolbar } from "@/features/venue-editor/components/editor-toolbar";
import { SeatCanvas, type CanvasTool } from "@/features/venue-editor/components/seat-canvas";
import { SectionsPanel } from "@/features/venue-editor/components/sections-panel";
import { ZonesPanel } from "@/features/venue-editor/components/zones-panel";
import { useLayoutHistory } from "@/features/venue-editor/lib/use-layout-history";
import {
  countSeats,
  createEmptyLayout,
  fromVenueLayoutInput,
  toVenueLayoutInput,
} from "@/features/venue-editor/types";

export function VenueLayoutEditorPage() {
  const { organizationId, venueId } = useParams<{ organizationId: string; venueId: string }>();
  const venue = useOrganizationsVenuesRetrieve(organizationId!, venueId!);
  const layoutQuery = useOrganizationsVenuesLayoutRetrieve(organizationId!, venueId!);
  const saveLayout = useOrganizationsVenuesLayoutCreate();

  const { layout, dispatch, undo, redo, canUndo, canRedo } = useLayoutHistory(createEmptyLayout());
  const loadedFor = useRef<string | null>(null);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [tool, setTool] = useState<CanvasTool>("select");

  useEffect(() => {
    if (layoutQuery.data && loadedFor.current !== venueId) {
      dispatch({ type: "set_layout", layout: fromVenueLayoutInput(layoutQuery.data) });
      loadedFor.current = venueId ?? null;
    }
    // dispatch is stable across renders (useCallback in useLayoutHistory); only re-run when the
    // loaded venue or its fetched data changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [layoutQuery.data, venueId]);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      const isMeta = event.metaKey || event.ctrlKey;
      if (isMeta && event.key.toLowerCase() === "z" && !event.shiftKey) {
        event.preventDefault();
        undo();
      } else if (isMeta && (event.key.toLowerCase() === "y" || (event.shiftKey && event.key.toLowerCase() === "z"))) {
        event.preventDefault();
        redo();
      } else if (event.key === "Delete" || event.key === "Backspace") {
        const active = document.activeElement;
        if (active && (active.tagName === "INPUT" || active.tagName === "TEXTAREA")) return;
        if (selectedIds.size > 0) {
          dispatch({ type: "remove_seats", seatIds: selectedIds });
          setSelectedIds(new Set());
        }
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [undo, redo, dispatch, selectedIds]);

  const canvasSeats = useMemo<CanvasSeat[]>(
    () =>
      layout.sections.flatMap((section) =>
        section.rows.flatMap((row) =>
          row.seats.map((seat) => ({
            id: seat.id,
            x: seat.x,
            y: seat.y,
            label: `${section.name}${row.name}-${seat.label}`,
            fill: seat.seatType === "accessible" ? "#60a5fa" : "#94a3b8",
          })),
        ),
      ),
    [layout],
  );

  const handleSave = () => {
    saveLayout.mutate(
      { organizationId: organizationId!, venueId: venueId!, data: toVenueLayoutInput(layout) },
      {
        onSuccess: (summary) => {
          toast.success(`Saved ${summary.seats} seats across ${summary.sections} sections`);
          void layoutQuery.refetch();
        },
        onError: () => toast.error("Could not save the layout. Try again."),
      },
    );
  };

  if (layoutQuery.isLoading || venue.isLoading) {
    return <p className="p-6 text-muted-foreground">Loading venue…</p>;
  }

  return (
    <div className="flex h-[75vh] min-h-[480px] flex-col">
      <div className="flex items-center gap-3 border-b border-border p-4">
        <Link
          to={`/organizer/${organizationId}/venues`}
          className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-4" />
          Venues
        </Link>
        <h1 className="font-display text-lg font-semibold">{venue.data?.name}</h1>
      </div>

      <EditorToolbar
        tool={tool}
        onToolChange={setTool}
        canUndo={canUndo}
        canRedo={canRedo}
        onUndo={undo}
        onRedo={redo}
        selectedCount={selectedIds.size}
        onDeleteSelected={() => {
          dispatch({ type: "remove_seats", seatIds: selectedIds });
          setSelectedIds(new Set());
        }}
        seatCount={countSeats(layout)}
        onSave={handleSave}
        isSaving={saveLayout.isPending}
      />

      <div className="flex flex-1 overflow-hidden">
        <aside className="w-72 shrink-0 overflow-y-auto border-r border-border p-4">
          <div className="flex flex-col gap-8">
            <SectionsPanel sections={layout.sections} dispatch={dispatch} />
            <ZonesPanel zones={layout.zones} dispatch={dispatch} />
          </div>
        </aside>
        <SeatCanvas
          seats={canvasSeats}
          selectedIds={selectedIds}
          onSelectionChange={setSelectedIds}
          onSeatsMove={(seatIds, dx, dy) =>
            dispatch({ type: "move_seats", seatIds: new Set(seatIds), dx, dy })
          }
          tool={tool}
          className="flex-1 bg-muted/20"
        />
      </div>
    </div>
  );
}
