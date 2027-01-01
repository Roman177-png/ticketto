import { useMemo, useState } from "react";
import { CalendarDays, Lock, MapPin, Minus, Plus } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";

import { useCatalogEventsAccessCodeRetrieve, useCatalogEventsRetrieve } from "@/api/generated/catalog/catalog";
import { useEventsGaHoldsCreate } from "@/api/generated/events/events";
import type { PublicTicketType } from "@/api/generated/models";
import { useOrdersCheckout, useOrdersCreate, useOrdersCreateCheckoutSession } from "@/api/generated/orders/orders";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { ResaleListings } from "@/features/catalog/components/resale-listings";
import { categoryLabel } from "@/features/catalog/lib/categories";
import { formatMoney } from "@/lib/money";

export function EventDetailPage() {
  const { eventId } = useParams<{ eventId: string }>();
  const user = useAuthStore((state) => state.user);
  const event = useCatalogEventsRetrieve(eventId!);

  const [quantities, setQuantities] = useState<Record<string, number>>({});
  const [codeInput, setCodeInput] = useState("");
  const [submittedCode, setSubmittedCode] = useState<string | null>(null);

  const accessCodeLookup = useCatalogEventsAccessCodeRetrieve(
    eventId!,
    { code: submittedCode ?? "" },
    { query: { enabled: Boolean(submittedCode) } },
  );

  const createHold = useEventsGaHoldsCreate();
  const createOrder = useOrdersCreate();
  const checkoutOrder = useOrdersCheckout();
  const createCheckoutSession = useOrdersCreateCheckoutSession();
  const isReserving =
    createHold.isPending ||
    createOrder.isPending ||
    checkoutOrder.isPending ||
    createCheckoutSession.isPending;

  const ticketTypes = useMemo(
    () => (event.data?.ticket_types as unknown as PublicTicketType[] | undefined) ?? [],
    [event.data],
  );
  const revealedType = accessCodeLookup.data;
  const allTypes = useMemo(() => {
    if (!revealedType || ticketTypes.some((type) => type.id === revealedType.id)) {
      return ticketTypes;
    }
    return [...ticketTypes, revealedType];
  }, [ticketTypes, revealedType]);
  const hasSeatedType = allTypes.some((type) => type.tickets_remaining === null);

  const handleSubmitCode = () => {
    if (!codeInput.trim()) return;
    setSubmittedCode(codeInput.trim());
  };

  const quantityFor = (typeId: string) => quantities[typeId] ?? 1;
  const setQuantity = (typeId: string, quantity: number) =>
    setQuantities((current) => ({ ...current, [typeId]: Math.max(1, quantity) }));

  const handleReserve = (type: PublicTicketType) => {
    if (!user) {
      toast.error("Log in to reserve tickets.");
      return;
    }
    createHold.mutate(
      {
        eventId: eventId!,
        data: {
          ticket_type_id: type.id,
          quantity: quantityFor(type.id),
          access_code: type.id === revealedType?.id ? (submittedCode ?? "") : "",
        },
      },
      {
        onSuccess: (hold) => {
          createOrder.mutate(
            { data: { ga_hold_id: hold.id } },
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
        },
        onError: () => toast.error("Those tickets are no longer available in that quantity."),
      },
    );
  };

  if (event.isLoading) {
    return (
      <div className="mx-auto max-w-3xl animate-pulse px-4 py-10 sm:px-6">
        <div className="h-40 rounded-md bg-muted" />
        <div className="mt-6 h-8 w-2/3 rounded bg-muted" />
        <div className="mt-4 h-24 rounded bg-muted" />
      </div>
    );
  }

  if (event.isError || !event.data) {
    return (
      <div className="mx-auto flex max-w-3xl flex-col items-center gap-3 px-4 py-20 text-center">
        <h1 className="font-display text-2xl font-semibold">Event not found</h1>
        <p className="text-muted-foreground">
          It may have been cancelled, or the link is wrong.
        </p>
        <Link to="/events" className="text-sm font-medium hover:underline">
          Back to all events
        </Link>
      </div>
    );
  }

  const data = event.data;
  const starts = new Date(data.starts_at);

  return (
    <div className="pb-24">
      <div className="border-b-2 border-foreground bg-secondary">
        <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6 sm:py-14">
          <div className="flex items-center gap-2">
            <Badge variant="outline" className="border-foreground/40">
              {categoryLabel(data.category)}
            </Badge>
            {data.status === "sold_out" && <Badge variant="destructive">Sold out</Badge>}
          </div>
          <h1 className="mt-3 text-balance font-display text-4xl font-bold leading-[1.02] sm:text-5xl">
            {data.name}
          </h1>
          <div className="mt-5 flex flex-wrap gap-x-6 gap-y-2 text-sm text-foreground/80">
            <span className="flex items-center gap-1.5">
              <CalendarDays className="size-4" />
              {starts.toLocaleString(undefined, { dateStyle: "full", timeStyle: "short" })}
            </span>
            <span className="flex items-center gap-1.5">
              <MapPin className="size-4" />
              {data.venue_name}, {data.venue_city}
            </span>
          </div>
        </div>
      </div>

      <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
        {data.description && (
          <p className="max-w-2xl text-foreground/90">{data.description}</p>
        )}

        <div className="mt-10 flex flex-col gap-3">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-xl font-semibold">Tickets</h2>
            {data.status !== "sold_out" && hasSeatedType && (
              <Button asChild>
                <Link to={`/events/${data.id}/seats`}>Select seats</Link>
              </Button>
            )}
          </div>
          {allTypes.length === 0 && (
            <p className="text-muted-foreground">Pricing isn&apos;t available yet.</p>
          )}
          <div className="divide-y divide-dashed divide-border rounded-md border-2 border-foreground">
            {allTypes.map((type) => {
              const isGeneralAdmission = type.tickets_remaining !== null;
              const soldOut = type.tickets_remaining === 0;
              return (
                <div key={type.id} className="flex flex-wrap items-center justify-between gap-4 p-4">
                  <span className="flex items-center gap-2.5 font-medium">
                    <span
                      className="size-3 shrink-0 rounded-full"
                      style={{ backgroundColor: type.color }}
                      aria-hidden="true"
                    />
                    {type.name}
                  </span>
                  <div className="flex items-center gap-4">
                    <span className="flex flex-col items-end">
                      <span className="font-display text-lg font-semibold">
                        {formatMoney(type.total_price_amount, type.price_currency)}
                      </span>
                      <span className="text-xs text-muted-foreground">incl. service fee</span>
                    </span>
                    {isGeneralAdmission &&
                      (soldOut ? (
                        <Badge variant="destructive">Sold out</Badge>
                      ) : (
                        <div className="flex items-center gap-2">
                          <div className="flex items-center rounded-md border border-border">
                            <button
                              type="button"
                              className="p-2 text-muted-foreground hover:text-foreground"
                              onClick={() => setQuantity(type.id, quantityFor(type.id) - 1)}
                              aria-label="Fewer tickets"
                            >
                              <Minus className="size-3.5" />
                            </button>
                            <span className="w-6 text-center text-sm font-semibold">
                              {quantityFor(type.id)}
                            </span>
                            <button
                              type="button"
                              className="p-2 text-muted-foreground hover:text-foreground"
                              onClick={() => setQuantity(type.id, quantityFor(type.id) + 1)}
                              aria-label="More tickets"
                            >
                              <Plus className="size-3.5" />
                            </button>
                          </div>
                          <Button
                            size="sm"
                            onClick={() => handleReserve(type)}
                            isLoading={isReserving}
                          >
                            Reserve
                          </Button>
                        </div>
                      ))}
                  </div>
                </div>
              );
            })}
          </div>

          {!revealedType && (
            <div className="flex items-center gap-2 pt-2 text-sm text-muted-foreground">
              <Lock className="size-4 shrink-0" />
              <Input
                value={codeInput}
                onChange={(event) => setCodeInput(event.target.value)}
                placeholder="Have an access code?"
                className="h-9 max-w-xs"
                onKeyDown={(event) => event.key === "Enter" && handleSubmitCode()}
              />
              <Button variant="outline" size="sm" onClick={handleSubmitCode}>
                Unlock
              </Button>
            </div>
          )}
          {submittedCode && accessCodeLookup.isError && (
            <p className="text-sm text-destructive">That access code didn&apos;t unlock anything.</p>
          )}
        </div>

        <ResaleListings eventId={data.id} />
      </div>
    </div>
  );
}
