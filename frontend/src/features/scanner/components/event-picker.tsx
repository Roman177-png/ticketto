import { useState } from "react";

import { useOrganizationsEventsList, useOrganizationsList } from "@/api/generated/organizations/organizations";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

interface EventPickerProps {
  onSelect: (organizationId: string, eventId: string, eventName: string) => void;
}

export function EventPicker({ onSelect }: EventPickerProps) {
  const [organizationId, setOrganizationId] = useState<string>();
  const [eventId, setEventId] = useState<string>();

  const organizations = useOrganizationsList();
  const events = useOrganizationsEventsList(
    organizationId ?? "",
    { page_size: 100 },
    { query: { enabled: !!organizationId } },
  );

  const selectedEvent = events.data?.results.find((event) => event.id === eventId);

  return (
    <div className="flex flex-col gap-4 py-10">
      <div>
        <h1 className="font-display text-2xl font-bold">Pick an event to scan</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          The ticket list and signing key download once — scanning then works offline.
        </p>
      </div>

      <Select
        value={organizationId}
        onValueChange={(value) => {
          setOrganizationId(value);
          setEventId(undefined);
        }}
      >
        <SelectTrigger>
          <SelectValue placeholder="Organization" />
        </SelectTrigger>
        <SelectContent>
          {organizations.data?.map((organization) => (
            <SelectItem key={organization.id} value={organization.id}>
              {organization.name}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>

      {organizationId && (
        <Select value={eventId} onValueChange={setEventId}>
          <SelectTrigger>
            <SelectValue placeholder={events.isLoading ? "Loading events…" : "Event"} />
          </SelectTrigger>
          <SelectContent>
            {events.data?.results.map((event) => (
              <SelectItem key={event.id} value={event.id}>
                {event.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      )}

      <Button
        disabled={!organizationId || !eventId}
        onClick={() => {
          if (organizationId && eventId && selectedEvent) {
            onSelect(organizationId, eventId, selectedEvent.name);
          }
        }}
      >
        Load this event
      </Button>
    </div>
  );
}
