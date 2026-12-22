import { Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { AddZoneDialog } from "@/features/venue-editor/components/add-zone-dialog";
import type { LayoutAction } from "@/features/venue-editor/lib/layout-reducer";
import type { EditorZone } from "@/features/venue-editor/types";

interface ZonesPanelProps {
  zones: EditorZone[];
  dispatch: (action: LayoutAction) => void;
}

export function ZonesPanel({ zones, dispatch }: ZonesPanelProps) {
  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <h2 className="font-display text-sm font-semibold uppercase text-muted-foreground">
          General admission zones
        </h2>
        <AddZoneDialog
          onAdd={(name, capacity) =>
            dispatch({ type: "add_zone", zone: { id: crypto.randomUUID(), name, capacity } })
          }
        />
      </div>
      {zones.length === 0 && (
        <p className="text-sm text-muted-foreground">No zones yet.</p>
      )}
      <div className="flex flex-col gap-2">
        {zones.map((zone) => (
          <div
            key={zone.id}
            className="flex items-center gap-2 rounded-lg border border-border p-2"
          >
            <Input
              defaultValue={zone.name}
              className="h-8"
              onBlur={(event) =>
                dispatch({
                  type: "update_zone",
                  zoneId: zone.id,
                  name: event.target.value,
                  capacity: zone.capacity,
                })
              }
            />
            <Input
              type="number"
              min={1}
              defaultValue={zone.capacity}
              className="h-8 w-24"
              onBlur={(event) =>
                dispatch({
                  type: "update_zone",
                  zoneId: zone.id,
                  name: zone.name,
                  capacity: Number(event.target.value),
                })
              }
            />
            <Button
              variant="ghost"
              size="icon"
              aria-label={`Delete zone ${zone.name}`}
              onClick={() => dispatch({ type: "remove_zone", zoneId: zone.id })}
            >
              <Trash2 className="size-4" />
            </Button>
          </div>
        ))}
      </div>
    </div>
  );
}
