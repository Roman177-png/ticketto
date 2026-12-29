import { useEffect } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Ticket } from "lucide-react";
import { AnimatePresence, motion } from "framer-motion";

import { useCatalogEventsRetrieve } from "@/api/generated/catalog/catalog";
import { storeAccessToken } from "@/features/waiting-room/lib/access-token";
import { useWaitingRoomSocket } from "@/features/waiting-room/lib/use-waiting-room-socket";

function formatEta(seconds: number): string {
  if (seconds < 60) return "less than a minute";
  const minutes = Math.round(seconds / 60);
  return `about ${minutes} minute${minutes === 1 ? "" : "s"}`;
}

export function WaitingRoomPage() {
  const { eventId } = useParams<{ eventId: string }>();
  const event = useCatalogEventsRetrieve(eventId!);
  const navigate = useNavigate();
  const { status, connectionState } = useWaitingRoomSocket(eventId!);

  useEffect(() => {
    if (!status || !eventId) return;
    if (status.status === "admitted") {
      storeAccessToken(eventId, status.access_token ?? "");
      navigate(`/events/${eventId}/seats`, { replace: true });
    } else if (status.status === "not_required") {
      navigate(`/events/${eventId}/seats`, { replace: true });
    }
  }, [status, eventId, navigate]);

  return (
    <div className="flex min-h-svh flex-col items-center justify-center bg-muted/30 px-4 py-16 text-center">
      <Link
        to={`/events/${eventId}`}
        className="mb-8 inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" />
        Back
      </Link>

      <div className="relative w-full max-w-sm rounded-md border-2 border-foreground bg-card px-8 py-10 shadow-raised">
        <div className="mx-auto mb-4 flex size-12 items-center justify-center rounded-full border-2 border-foreground">
          <Ticket className="size-6" />
        </div>
        <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          You're in the queue for
        </p>
        <h1 className="mt-1 truncate font-display text-xl font-semibold">{event.data?.name}</h1>

        <div className="my-8">
          <AnimatePresence mode="wait">
            <motion.p
              key={status?.position ?? "pending"}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.2 }}
              className="font-display text-6xl font-bold tabular-nums"
            >
              {status?.position ?? "—"}
            </motion.p>
          </AnimatePresence>
          <p className="mt-1 text-sm text-muted-foreground">
            {status?.position == null
              ? "your place in line"
              : status.position === 1
                ? "you're next"
                : `${status.position - 1} people ahead of you`}
          </p>
        </div>

        <p className="text-sm text-muted-foreground">
          {status?.eta_seconds != null
            ? `Estimated wait: ${formatEta(status.eta_seconds)}.`
            : connectionState === "open"
              ? "Finding your spot…"
              : "Connecting…"}
        </p>
        <p className="mt-6 text-xs text-muted-foreground">
          You'll be moved to seat selection automatically — no need to refresh.
        </p>
      </div>
    </div>
  );
}
