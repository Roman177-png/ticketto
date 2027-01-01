import { QRCodeSVG } from "qrcode.react";
import { Download, MapPin } from "lucide-react";
import { motion } from "framer-motion";
import { useState } from "react";
import { toast } from "sonner";

import type { Ticket } from "@/api/generated/models";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { downloadTicketPdf } from "@/features/tickets/api/download-ticket-pdf";
import { ResellTicketDialog } from "@/features/tickets/components/resell-ticket-dialog";
import { TransferTicketDialog } from "@/features/tickets/components/transfer-ticket-dialog";

function tintFor(id: string): number {
  let hash = 0;
  for (let i = 0; i < id.length; i += 1) hash = (hash * 31 + id.charCodeAt(i)) % 360;
  return hash;
}

export function TicketCard({ ticket }: { ticket: Ticket }) {
  const [isDownloading, setIsDownloading] = useState(false);
  const starts = new Date(ticket.starts_at);
  const tint = tintFor(ticket.event_id);
  const isRevoked = ticket.status !== "valid";

  const handleDownload = async () => {
    setIsDownloading(true);
    try {
      await downloadTicketPdf(ticket.id);
    } catch {
      toast.error("Couldn't download the ticket. Try again in a moment.");
    } finally {
      setIsDownloading(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ y: -2 }}
      transition={{ duration: 0.2 }}
      className="overflow-hidden rounded-md border-2 border-foreground bg-card shadow-soft"
    >
      <div
        className="relative flex items-start justify-between gap-3 p-5"
        style={{
          backgroundColor: `color-mix(in oklch, var(--primary) ${12 + (tint % 20)}%, var(--muted))`,
        }}
      >
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-foreground/70">
            {starts.toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" })}
            {" · "}
            {starts.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" })}
          </p>
          <h3 className="mt-1 font-display text-xl font-bold leading-tight">{ticket.event_name}</h3>
          <span className="mt-2 flex items-center gap-1.5 text-sm text-foreground/80">
            <MapPin className="size-4 shrink-0" />
            {ticket.venue_name}
          </span>
        </div>
        {isRevoked && <Badge variant="destructive">Revoked</Badge>}
      </div>

      <div className="flex flex-wrap items-center gap-x-6 gap-y-2 px-5 py-4 text-sm">
        {ticket.row_name !== null && ticket.seat_label !== null ? (
          <>
            <span>
              <span className="text-muted-foreground">Row </span>
              <span className="font-semibold">{ticket.row_name}</span>
            </span>
            <span>
              <span className="text-muted-foreground">Seat </span>
              <span className="font-semibold">{ticket.seat_label}</span>
            </span>
          </>
        ) : (
          <span className="font-semibold">General admission</span>
        )}
        <span>
          <span className="text-muted-foreground">Tier </span>
          <span className="font-semibold">{ticket.ticket_type_name}</span>
        </span>
      </div>

      <div className="ticket-perforation flex items-center justify-between gap-4 p-5">
        <div className="flex items-center gap-3">
          <div className="rounded-sm border border-border bg-white p-1.5">
            <QRCodeSVG value={ticket.qr_payload} size={72} />
          </div>
          <p className="max-w-[12rem] text-xs text-muted-foreground">
            Show this code at the entrance for scanning.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {!isRevoked && (
            <>
              <TransferTicketDialog ticketId={ticket.id} />
              <ResellTicketDialog ticketId={ticket.id} />
            </>
          )}
          <Button
            variant="outline"
            size="sm"
            isLoading={isDownloading}
            disabled={!ticket.pdf_ready}
            onClick={handleDownload}
          >
            {!isDownloading && <Download className="size-4" />}
            {ticket.pdf_ready ? "PDF" : "Preparing…"}
          </Button>
        </div>
      </div>
    </motion.div>
  );
}
