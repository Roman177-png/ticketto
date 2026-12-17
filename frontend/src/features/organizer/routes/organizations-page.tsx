import { Building2 } from "lucide-react";
import { useNavigate } from "react-router-dom";

import { useOrganizationsList } from "@/api/generated/organizations/organizations";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CreateOrganizationDialog } from "@/features/organizer/components/create-organization-dialog";

export function OrganizationsPage() {
  const navigate = useNavigate();
  const organizations = useOrganizationsList();

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl font-semibold">Organizations</h1>
          <p className="text-muted-foreground">Pick one to manage its events and team.</p>
        </div>
        <CreateOrganizationDialog onCreated={(id) => void navigate(`/organizer/${id}/events`)} />
      </div>

      {organizations.isLoading && (
        <p className="text-muted-foreground">Loading your organizations…</p>
      )}

      {organizations.data?.length === 0 && (
        <Card className="flex flex-col items-center p-10 text-center">
          <Building2 className="mb-4 size-10 text-muted-foreground" aria-hidden="true" />
          <CardTitle>No organizations yet</CardTitle>
          <p className="mt-2 text-muted-foreground">
            Create one to start listing venues and events.
          </p>
        </Card>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {organizations.data?.map((organization) => (
          <Card
            key={organization.id}
            role="button"
            tabIndex={0}
            onClick={() => void navigate(`/organizer/${organization.id}/events`)}
            onKeyDown={(event) => {
              if (event.key === "Enter") void navigate(`/organizer/${organization.id}/events`);
            }}
            className="cursor-pointer transition-shadow hover:shadow-soft"
          >
            <CardHeader>
              <CardTitle>{organization.name}</CardTitle>
            </CardHeader>
            <CardContent className="text-sm text-muted-foreground">{organization.slug}</CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
