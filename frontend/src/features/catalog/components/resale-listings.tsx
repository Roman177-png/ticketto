import { toast } from "sonner";

import {
  useResaleListingsList,
  useResaleListingsPurchase,
} from "@/api/generated/resale/resale";
import { Button } from "@/components/ui/button";
import { formatMoney } from "@/lib/money";

export function ResaleListings({ eventId }: { eventId: string }) {
  const listings = useResaleListingsList({ event_id: eventId });
  const purchase = useResaleListingsPurchase();

  if (!listings.data || listings.data.length === 0) return null;

  const handleBuy = (listingId: string) => {
    purchase.mutate(
      { listingId },
      {
        onSuccess: (order) => {
          toast.success(`Order created for ${formatMoney(order.total_amount, order.currency)}.`);
          listings.refetch();
        },
        onError: () => toast.error("That listing is no longer available."),
      },
    );
  };

  return (
    <div className="mt-10 flex flex-col gap-3">
      <h2 className="font-display text-xl font-semibold">Resale</h2>
      <p className="text-sm text-muted-foreground">
        Tickets resold by other buyers, capped at the price they originally paid.
      </p>
      <div className="divide-y divide-dashed divide-border rounded-md border-2 border-foreground">
        {listings.data.map((listing) => (
          <div key={listing.id} className="flex items-center justify-between gap-4 p-4">
            <span className="font-medium">
              Row {listing.row_name} · Seat {listing.seat_label}
            </span>
            <div className="flex items-center gap-3">
              <span className="font-display text-lg font-semibold">
                {formatMoney(listing.price_amount, listing.price_currency)}
              </span>
              <Button
                size="sm"
                isLoading={purchase.isPending}
                onClick={() => handleBuy(listing.id)}
              >
                Buy
              </Button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
