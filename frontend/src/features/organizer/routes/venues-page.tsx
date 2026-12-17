import { MapPin } from "lucide-react";
import { Link, useParams } from "react-router-dom";

import { useOrganizationsVenuesList } from "@/api/generated/organizations/organizations";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CreateVenueDialog } from "@/features/organizer/components/create-venue-dialog";

export function VenuesPage() {
  const { organizationId } = useParams<{ organizationId: string }>();
  const venues = useOrganizationsVenuesList(organizationId!);

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl font-semibold">Venues</h1>
          <p className="text-muted-foreground">Open one to edit its seat map.</p>
        </div>
        <CreateVenueDialog organizationId={organizationId!} onCreated={() => void venues.refetch()} />
      </div>

      {venues.data?.length === 0 && (
        <Card className="flex flex-col items-center p-10 text-center">
          <MapPin className="mb-4 size-10 text-muted-foreground" aria-hidden="true" />
          <CardTitle>No venues yet</CardTitle>
          <p className="mt-2 text-muted-foreground">Add one to start drawing a seat map.</p>
        </Card>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {venues.data?.map((venue) => (
          <Link key={venue.id} to={`/organizer/${organizationId}/venues/${venue.id}/layout`}>
            <Card className="h-full transition-shadow hover:shadow-soft">
              <CardHeader>
                <CardTitle>{venue.name}</CardTitle>
              </CardHeader>
              <CardContent className="text-sm text-muted-foreground">
                {venue.city || "No city set"}
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  );
}
