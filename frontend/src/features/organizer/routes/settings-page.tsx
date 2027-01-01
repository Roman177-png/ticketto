import { CheckCircle2, CreditCard } from "lucide-react";
import { useParams, useSearchParams } from "react-router-dom";
import { toast } from "sonner";

import {
  useOrganizationsConnectBalanceRetrieve,
  useOrganizationsConnectOnboardingCreate,
  useOrganizationsConnectSyncCreate,
  useOrganizationsRetrieve,
} from "@/api/generated/organizations/organizations";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { formatMoney } from "@/lib/money";

export function SettingsPage() {
  const { organizationId } = useParams<{ organizationId: string }>();
  const [searchParams] = useSearchParams();
  const justReturned = searchParams.get("connected") === "1";

  const organization = useOrganizationsRetrieve(organizationId!);
  const startOnboarding = useOrganizationsConnectOnboardingCreate();
  const syncStatus = useOrganizationsConnectSyncCreate();
  const balance = useOrganizationsConnectBalanceRetrieve(organizationId!, {
    query: { enabled: !!organization.data?.stripe_connected },
  });

  const handleConnect = () => {
    startOnboarding.mutate(
      { organizationId: organizationId! },
      {
        onSuccess: (data) => {
          window.location.href = data.onboarding_url;
        },
        onError: () => toast.error("Couldn't start onboarding. Try again."),
      },
    );
  };

  const handleSync = () => {
    syncStatus.mutate(
      { organizationId: organizationId! },
      {
        onSuccess: () => toast.success("Payment status refreshed"),
        onError: () => toast.error("Couldn't refresh payment status."),
      },
    );
  };

  const org = organization.data;

  return (
    <div className="flex flex-col gap-8">
      <div>
        <h1 className="font-display text-2xl font-semibold">Payments</h1>
        <p className="text-muted-foreground">
          Connect a Stripe account so this organization can accept card, BLIK and Przelewy24
          payments and receive payouts directly.
        </p>
      </div>

      {justReturned && (
        <div className="flex items-center gap-2 rounded-md border-2 border-foreground bg-card p-4 text-sm">
          <CheckCircle2 className="size-4 shrink-0 text-success" />
          You&apos;re back from Stripe. Refresh the status below once onboarding is complete.
        </div>
      )}

      <div className="flex flex-col gap-4 rounded-md border-2 border-foreground bg-card p-6">
        <div className="flex items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <CreditCard className="size-5 text-primary" />
            <span className="font-display text-lg font-semibold">Stripe account</span>
          </div>
          {org && (
            <Badge variant={org.charges_enabled ? "success" : "outline"}>
              {org.charges_enabled
                ? "Accepting payments"
                : org.stripe_connected
                  ? "Pending verification"
                  : "Not connected"}
            </Badge>
          )}
        </div>

        {!org?.stripe_connected && (
          <>
            <p className="text-sm text-muted-foreground">
              Events can&apos;t go on sale until this organization has a connected Stripe account
              that can accept charges.
            </p>
            <Button
              onClick={handleConnect}
              isLoading={startOnboarding.isPending}
              className="w-fit"
            >
              Connect Stripe
            </Button>
          </>
        )}

        {org?.stripe_connected && !org.charges_enabled && (
          <>
            <p className="text-sm text-muted-foreground">
              Stripe is still verifying this account. Finish onboarding, then refresh the status.
            </p>
            <div className="flex gap-2">
              <Button onClick={handleConnect} variant="outline" isLoading={startOnboarding.isPending}>
                Continue onboarding
              </Button>
              <Button onClick={handleSync} isLoading={syncStatus.isPending}>
                Refresh status
              </Button>
            </div>
          </>
        )}

        {org?.charges_enabled && (
          <div className="flex flex-col gap-1 text-sm">
            <p className="text-muted-foreground">
              Payouts {org.payouts_enabled ? "enabled" : "not yet enabled"}.
            </p>
            {balance.data && (
              <p>
                Available balance:{" "}
                <span className="font-semibold">
                  {formatMoney(balance.data.available_amount, balance.data.currency)}
                </span>{" "}
                &middot; Pending:{" "}
                <span className="font-semibold">
                  {formatMoney(balance.data.pending_amount, balance.data.currency)}
                </span>
              </p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
