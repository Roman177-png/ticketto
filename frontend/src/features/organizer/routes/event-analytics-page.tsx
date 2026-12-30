import { ArrowLeft, Download } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";

import {
  useOrganizationsEventsAnalyticsOverviewRetrieve,
  useOrganizationsEventsRetrieve,
} from "@/api/generated/organizations/organizations";
import { Button } from "@/components/ui/button";
import { downloadOrdersCsv } from "@/features/organizer/api/download-orders-csv";
import { CheckInRateCard } from "@/features/organizer/components/checkin-rate-card";
import { RevenuePerTierChart } from "@/features/organizer/components/revenue-per-tier-chart";
import { SalesOverTimeChart } from "@/features/organizer/components/sales-over-time-chart";
import { SeatOccupancyHeatmap } from "@/features/organizer/components/seat-occupancy-heatmap";

export function EventAnalyticsPage() {
  const { organizationId, eventId } = useParams<{ organizationId: string; eventId: string }>();
  const [isExporting, setIsExporting] = useState(false);
  const event = useOrganizationsEventsRetrieve(organizationId!, eventId!);
  const overview = useOrganizationsEventsAnalyticsOverviewRetrieve(organizationId!, eventId!);

  const handleExport = async () => {
    setIsExporting(true);
    try {
      await downloadOrdersCsv(organizationId!, eventId!);
    } catch {
      toast.error("Couldn't export orders. Try again in a moment.");
    } finally {
      setIsExporting(false);
    }
  };

  if (!event.data || !overview.data) {
    return <p className="text-muted-foreground">Loading analytics…</p>;
  }

  return (
    <div className="flex flex-col gap-6">
      <Link
        to={`/organizer/${organizationId}/events/${eventId}`}
        className="inline-flex w-fit items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" />
        Back to event
      </Link>

      <div className="flex flex-wrap items-center justify-between gap-4">
        <h1 className="font-display text-2xl font-semibold">{event.data.name} · Analytics</h1>
        <Button variant="outline" isLoading={isExporting} onClick={handleExport}>
          {!isExporting && <Download className="size-4" />}
          Export orders (CSV)
        </Button>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="flex flex-col gap-3 rounded-md border border-border p-4 lg:col-span-2">
          <h2 className="font-display text-lg font-semibold">Sales over time</h2>
          <SalesOverTimeChart data={overview.data.sales_over_time} />
        </div>
        <CheckInRateCard rate={overview.data.checkin_rate} />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="flex flex-col gap-3 rounded-md border border-border p-4">
          <h2 className="font-display text-lg font-semibold">Revenue per tier</h2>
          <RevenuePerTierChart data={overview.data.revenue_per_tier} />
        </div>
        <div className="rounded-md border border-border p-4">
          <SeatOccupancyHeatmap organizationId={organizationId!} eventId={eventId!} />
        </div>
      </div>
    </div>
  );
}
