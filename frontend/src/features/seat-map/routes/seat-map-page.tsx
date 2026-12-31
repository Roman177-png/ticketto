import { useEffect, useMemo, useState } from "react";
import { ArrowLeft } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";

import { useCatalogEventsRetrieve } from "@/api/generated/catalog/catalog";
import {
  useEventsSeatHoldsCreate,
  useEventsSeatHoldsRelease,
  useEventsWaitingRoomStatusRetrieve,
} from "@/api/generated/events/events";
import type { SeatHold } from "@/api/generated/models";
import {
  useOrdersCheckout,
  useOrdersCreate,
  useOrdersCreateCheckoutSession,
} from "@/api/generated/orders/orders";
import { Button } from "@/components/ui/button";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { BuyerSeatCanvas } from "@/features/seat-map/components/buyer-seat-canvas";
import { HoldTimer } from "@/features/seat-map/components/hold-timer";
import {
  type SeatMapEntry,
  useSeatMapSocket,
} from "@/features/seat-map/lib/use-seat-map-socket";
import { getStoredAccessToken, storeAccessToken } from "@/features/waiting-room/lib/access-token";

function money(amount: string | null, currency: string | null): string {
  if (amount === null || currency === null) return "";
  return `${amount} ${currency}`;
}

export function SeatMapPage() {
  const { eventId } = useParams<{ eventId: string }>();
  const event = useCatalogEventsRetrieve(eventId!);
  const user = useAuthStore((state) => state.user);
  const navigate = useNavigate();

  const waitingRoomStatus = useEventsWaitingRoomStatusRetrieve(eventId!, {
    query: { enabled: !!user },
  });

  useEffect(() => {
    const data = waitingRoomStatus.data;
    if (!data || !eventId) return;
    if (data.status === "waiting") {
      navigate(`/events/${eventId}/waiting-room`, { replace: true });
    } else if (data.status === "admitted" && data.access_token) {
      storeAccessToken(eventId, data.access_token);
    }
  }, [waitingRoomStatus.data, eventId, navigate]);

  const { seats: seatMap, connectionState } = useSeatMapSocket(eventId!);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [hovered, setHovered] = useState<{ seat: SeatMapEntry; x: number; y: number } | null>(
    null,
  );
  const [hold, setHold] = useState<SeatHold | null>(null);

  const createHold = useEventsSeatHoldsCreate();
  const releaseHold = useEventsSeatHoldsRelease();
  const createOrder = useOrdersCreate();
  const checkoutOrder = useOrdersCheckout();
  const createCheckoutSession = useOrdersCreateCheckoutSession();
  const isBuying =
    createOrder.isPending || checkoutOrder.isPending || createCheckoutSession.isPending;

  const seats = useMemo(() => [...seatMap.values()], [seatMap]);

  const selectedSeats = useMemo(
    () => seats.filter((seat) => selectedIds.has(seat.seat_id)),
    [seats, selectedIds],
  );
  const total = selectedSeats.reduce(
    (sum, seat) => sum + Number(seat.total_price_amount ?? seat.price_amount ?? 0),
    0,
  );
  const currency = selectedSeats[0]?.price_currency ?? "USD";

  const toggleSeat = (seat: SeatMapEntry) => {
    if (hold) return;
    setSelectedIds((current) => {
      const next = new Set(current);
      if (next.has(seat.seat_id)) next.delete(seat.seat_id);
      else next.add(seat.seat_id);
      return next;
    });
  };

  const handleHold = () => {
    if (!user) {
      toast.error("Log in to hold seats.");
      return;
    }
    createHold.mutate(
      {
        eventId: eventId!,
        data: { seat_ids: [...selectedIds], access_token: getStoredAccessToken(eventId!) },
      },
      {
        onSuccess: (data) => setHold(data),
        onError: () => toast.error("Those seats just became unavailable. Pick different ones."),
      },
    );
  };

  const handleRelease = () => {
    if (!hold) return;
    releaseHold.mutate(
      { eventId: eventId!, holdId: hold.id },
      {
        onSuccess: () => {
          setHold(null);
          setSelectedIds(new Set());
        },
      },
    );
  };

  const handleBuy = () => {
    if (!hold) return;
    createOrder.mutate(
      { data: { hold_id: hold.id } },
      {
        onSuccess: (order) => {
          checkoutOrder.mutate(
            { orderId: order.id },
            {
              onSuccess: () => {
                createCheckoutSession.mutate(
                  { orderId: order.id },
                  {
                    onSuccess: (session) => {
                      window.location.href = session.checkout_url;
                    },
                    onError: () => toast.error("Couldn't start checkout. Try again."),
                  },
                );
              },
              onError: () => toast.error("Couldn't start checkout. Try again."),
            },
          );
        },
        onError: () => toast.error("Couldn't start checkout. Try again."),
      },
    );
  };

  if (seats.length === 0 && connectionState !== "open") {
    return (
      <div className="flex min-h-svh items-center justify-center">
        <p className="text-muted-foreground">Connecting to the seat map…</p>
      </div>
    );
  }

  return (
    <div className="flex min-h-svh flex-col">
      <div className="flex items-center gap-3 border-b-2 border-foreground px-4 py-3 sm:px-6">
        <Link
          to={`/events/${eventId}`}
          className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-4" />
          Back
        </Link>
        <h1 className="truncate font-display text-lg font-semibold">{event.data?.name}</h1>
        <span
          className="ml-auto text-xs font-semibold uppercase tracking-wider text-muted-foreground"
          aria-live="polite"
        >
          {connectionState === "open" ? "Live" : "Reconnecting…"}
        </span>
      </div>

      <div className="relative flex-1 bg-muted/30">
        {seats.length === 0 ? (
          <div className="flex h-full items-center justify-center p-8 text-center text-muted-foreground">
            This event uses general admission — there is no seat map to show.
          </div>
        ) : (
          <BuyerSeatCanvas
            seats={seats}
            selectedIds={selectedIds}
            onToggleSeat={toggleSeat}
            onHoverSeat={(seat, x, y) => setHovered(seat ? { seat, x, y } : null)}
            className="h-full w-full"
          />
        )}

        {hovered && (
          <div
            className="pointer-events-none fixed z-10 rounded-sm border-2 border-foreground bg-card px-3 py-2 text-xs shadow-raised"
            style={{ left: hovered.x + 12, top: hovered.y + 12 }}
          >
            <p className="font-semibold">
              {hovered.seat.section_name} &middot; Row {hovered.seat.row_name} &middot; Seat{" "}
              {hovered.seat.label}
            </p>
            <p className="text-muted-foreground">
              {hovered.seat.status === "available"
                ? `${money(hovered.seat.total_price_amount ?? hovered.seat.price_amount, hovered.seat.price_currency)} incl. fee`
                : hovered.seat.status}
            </p>
          </div>
        )}
      </div>

      <div className="sticky bottom-0 flex flex-col gap-3 border-t-2 border-foreground bg-card px-4 py-4 sm:flex-row sm:items-center sm:px-6">
        {hold ? (
          <>
            <div className="flex items-center gap-3">
              <span className="text-xs uppercase tracking-wider text-muted-foreground">
                Held for
              </span>
              <HoldTimer expiresAt={hold.expires_at} onExpire={() => setHold(null)} />
            </div>
            <p className="text-sm text-muted-foreground sm:ml-4">
              {selectedSeats.length} seat{selectedSeats.length === 1 ? "" : "s"} &middot; {total}{" "}
              {currency}
            </p>
            <Button
              variant="outline"
              onClick={handleRelease}
              isLoading={releaseHold.isPending}
              disabled={isBuying}
            >
              Release
            </Button>
            <Button className="sm:ml-auto" onClick={handleBuy} isLoading={isBuying}>
              Proceed to payment
            </Button>
          </>
        ) : (
          <>
            <p className="text-sm">
              <span className="font-display text-lg font-semibold">
                {selectedSeats.length} seat{selectedSeats.length === 1 ? "" : "s"}
              </span>{" "}
              <span className="text-muted-foreground">
                selected {selectedSeats.length > 0 && `· ${total} ${currency}`}
              </span>
            </p>
            <Button
              className="sm:ml-auto"
              disabled={selectedIds.size === 0}
              isLoading={createHold.isPending}
              onClick={handleHold}
            >
              Hold seats
            </Button>
          </>
        )}
      </div>
    </div>
  );
}
