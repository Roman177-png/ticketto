import { useOrganizationsEventsCancellationReportRetrieve } from "@/api/generated/organizations/organizations";

interface CancellationRefundReportProps {
  organizationId: string;
  eventId: string;
}

export function CancellationRefundReport({
  organizationId,
  eventId,
}: CancellationRefundReportProps) {
  const report = useOrganizationsEventsCancellationReportRetrieve(organizationId, eventId);

  if (!report.data || report.data.total === 0) return null;

  return (
    <div className="flex flex-wrap items-center gap-6 rounded-md border border-border px-4 py-3">
      <div>
        <p className="font-medium">Refunds</p>
        <p className="text-sm text-muted-foreground">
          Paid orders being refunded after this event's cancellation.
        </p>
      </div>
      <div className="ml-auto flex items-center gap-6 text-sm">
        <div>
          <p className="text-muted-foreground">Refunded</p>
          <p className="font-display text-xl font-semibold">{report.data.refunded}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Pending</p>
          <p className="font-display text-xl font-semibold">{report.data.pending}</p>
        </div>
        <div>
          <p className="text-muted-foreground">Total</p>
          <p className="font-display text-xl font-semibold">{report.data.total}</p>
        </div>
      </div>
    </div>
  );
}
