import { CheckCircle2, Clock, TicketX } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { useOrdersRetrieve } from "@/api/generated/orders/orders";
import { Button } from "@/components/ui/button";

const TERMINAL_STATUSES = new Set(["paid", "expired", "cancelled", "refunded"]);

export function OrderSuccessPage() {
  const { orderId } = useParams<{ orderId: string }>();
  const order = useOrdersRetrieve(orderId!, {
    query: {
      refetchInterval: (query) =>
        query.state.data && TERMINAL_STATUSES.has(query.state.data.status) ? false : 1500,
    },
  });

  const status = order.data?.status;

  return (
    <div className="mx-auto flex min-h-svh max-w-md flex-col items-center justify-center gap-4 px-4 py-10 text-center">
      {status === "paid" ? (
        <>
          <CheckCircle2 className="size-12 text-primary" aria-hidden="true" />
          <h1 className="font-display text-3xl font-bold">Payment confirmed</h1>
          <p className="text-muted-foreground">
            Your tickets are ready. We&apos;ve sent a copy to your inbox too.
          </p>
          <Button asChild>
            <Link to="/tickets">View my tickets</Link>
          </Button>
        </>
      ) : status === "expired" || status === "cancelled" ? (
        <>
          <TicketX className="size-12 text-destructive" aria-hidden="true" />
          <h1 className="font-display text-3xl font-bold">Payment didn&apos;t go through</h1>
          <p className="text-muted-foreground">
            The hold on your seats expired before the payment was confirmed. Pick your seats again.
          </p>
          <Button asChild variant="outline">
            <Link to="/events">Browse events</Link>
          </Button>
        </>
      ) : (
        <>
          <Clock className="size-12 animate-pulse text-muted-foreground" aria-hidden="true" />
          <h1 className="font-display text-3xl font-bold">Confirming payment&hellip;</h1>
          <p className="text-muted-foreground">
            This usually takes a few seconds. Don&apos;t close this page.
          </p>
        </>
      )}
    </div>
  );
}
