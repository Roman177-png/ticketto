import { toast } from "sonner";

import { useOrganizationsEventsTransitionCreate } from "@/api/generated/organizations/organizations";
import type { ToStatusEnum } from "@/api/generated/models";
import { Button } from "@/components/ui/button";
import { ALLOWED_TRANSITIONS, STATUS_LABELS } from "@/features/organizer/lib/event-status";

interface EventTransitionButtonsProps {
  organizationId: string;
  eventId: string;
  status: string;
}

export function EventTransitionButtons({
  organizationId,
  eventId,
  status,
}: EventTransitionButtonsProps) {
  const transition = useOrganizationsEventsTransitionCreate();
  const nextStatuses = ALLOWED_TRANSITIONS[status] ?? [];

  if (nextStatuses.length === 0) {
    return null;
  }

  const handleTransition = (toStatus: ToStatusEnum) => {
    transition.mutate(
      { organizationId, eventId, data: { to_status: toStatus } },
      {
        onSuccess: () => toast.success(`Moved to ${STATUS_LABELS[toStatus] ?? toStatus}`),
        onError: () => toast.error("That transition isn't allowed right now."),
      },
    );
  };

  return (
    <div className="flex flex-wrap gap-2">
      {nextStatuses.map((toStatus) => (
        <Button
          key={toStatus}
          size="sm"
          variant={toStatus === "cancelled" ? "destructive" : "outline"}
          isLoading={transition.isPending}
          onClick={() => handleTransition(toStatus)}
        >
          {STATUS_LABELS[toStatus] ?? toStatus}
        </Button>
      ))}
    </div>
  );
}
