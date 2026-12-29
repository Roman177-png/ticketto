import { useState } from "react";
import { toast } from "sonner";

import {
  useOrganizationsEventsWaitingRoomRetrieve,
  useOrganizationsEventsWaitingRoomUpdate,
} from "@/api/generated/organizations/organizations";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

interface WaitingRoomToggleProps {
  organizationId: string;
  eventId: string;
}

export function WaitingRoomToggle({ organizationId, eventId }: WaitingRoomToggleProps) {
  const config = useOrganizationsEventsWaitingRoomRetrieve(organizationId, eventId);
  const update = useOrganizationsEventsWaitingRoomUpdate();
  const [rate, setRate] = useState<number | null>(null);

  if (!config.data) return null;

  const admitRatePerMinute = rate ?? config.data.admit_rate_per_minute;

  const save = (enabled: boolean, admit_rate_per_minute: number) => {
    update.mutate(
      { organizationId, eventId, data: { enabled, admit_rate_per_minute } },
      { onError: () => toast.error("Couldn't update the waiting room settings.") },
    );
  };

  return (
    <div className="flex flex-wrap items-center gap-3 rounded-md border border-border px-4 py-3">
      <div>
        <p className="font-medium">Virtual waiting room</p>
        <p className="text-sm text-muted-foreground">
          Queue buyers before they can hold seats — useful for high-demand on-sales.
        </p>
      </div>
      <div className="ml-auto flex items-center gap-2">
        {config.data.enabled && (
          <label className="flex items-center gap-1 text-sm text-muted-foreground">
            admits/min
            <Input
              type="number"
              min={1}
              className="w-20"
              value={admitRatePerMinute}
              onChange={(event) => setRate(Number(event.target.value))}
              onBlur={() => save(true, admitRatePerMinute)}
            />
          </label>
        )}
        <Button
          variant={config.data.enabled ? "outline" : "default"}
          isLoading={update.isPending}
          onClick={() => save(!config.data!.enabled, admitRatePerMinute)}
        >
          {config.data.enabled ? "Disable" : "Enable"}
        </Button>
      </div>
    </div>
  );
}
