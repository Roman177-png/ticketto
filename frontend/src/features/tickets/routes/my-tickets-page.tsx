import { TicketX } from "lucide-react";
import { Link } from "react-router-dom";

import { useTicketsList } from "@/api/generated/tickets/tickets";
import { TicketCard } from "@/features/tickets/components/ticket-card";

export function MyTicketsPage() {
  const tickets = useTicketsList({
    query: {
      refetchInterval: (query) =>
        query.state.data?.some((ticket) => !ticket.pdf_ready) ? 2000 : false,
    },
  });

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-6 px-4 py-10">
      <div>
        <p className="mb-2 text-xs font-semibold uppercase tracking-[0.2em] text-primary">
          Admit one
        </p>
        <h1 className="font-display text-4xl font-bold">My tickets</h1>
        <p className="mt-1 text-muted-foreground">Every ticket you&apos;ve bought, ready to scan.</p>
      </div>

      {tickets.isLoading && (
        <div className="flex flex-col gap-4">
          {[0, 1].map((key) => (
            <div key={key} className="h-48 animate-pulse rounded-md border-2 border-border bg-muted" />
          ))}
        </div>
      )}

      {tickets.isError && (
        <div className="flex flex-col items-center gap-3 py-16 text-center">
          <h2 className="font-display text-xl font-semibold">Couldn&apos;t load your tickets</h2>
          <p className="text-muted-foreground">Check your connection and try again.</p>
        </div>
      )}

      {tickets.data && tickets.data.length === 0 && (
        <div className="flex flex-col items-center gap-3 rounded-md border-2 border-dashed border-border py-20 text-center">
          <TicketX className="size-10 text-muted-foreground" aria-hidden="true" />
          <h2 className="font-display text-xl font-semibold">No tickets yet</h2>
          <p className="max-w-xs text-muted-foreground">
            Once you buy a ticket it will show up here, ready to download and scan.
          </p>
          <Link to="/events" className="text-sm font-semibold text-primary hover:underline">
            Browse events
          </Link>
        </div>
      )}

      {tickets.data && tickets.data.length > 0 && (
        <div className="flex flex-col gap-4">
          {tickets.data.map((ticket) => (
            <TicketCard key={ticket.id} ticket={ticket} />
          ))}
        </div>
      )}
    </div>
  );
}
