import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";

import { useOrganizationsVenuesCreate } from "@/api/generated/organizations/organizations";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { type CreateVenueInput, createVenueSchema } from "@/features/organizer/types/schemas";

interface CreateVenueDialogProps {
  organizationId: string;
  onCreated: (venueId: string) => void;
}

export function CreateVenueDialog({ organizationId, onCreated }: CreateVenueDialogProps) {
  const [open, setOpen] = useState(false);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<CreateVenueInput>({ resolver: zodResolver(createVenueSchema) });
  const createVenue = useOrganizationsVenuesCreate();

  const onSubmit = handleSubmit((data) => {
    createVenue.mutate(
      { organizationId, data },
      {
        onSuccess: (venue) => {
          toast.success(`${venue.name} added`);
          reset();
          setOpen(false);
          onCreated(venue.id);
        },
        onError: () => toast.error("Could not create the venue. Try again."),
      },
    );
  });

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button type="button" variant="outline" size="sm">
          New venue
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>New venue</DialogTitle>
          <DialogDescription>
            A bare venue is enough for now — the seat map comes later.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={onSubmit} className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Label htmlFor="venue-name">Name</Label>
            <Input id="venue-name" {...register("name")} autoFocus />
            {errors.name && <p className="text-sm text-destructive">{errors.name.message}</p>}
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="venue-city">City</Label>
            <Input id="venue-city" {...register("city")} />
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="venue-address">Address</Label>
            <Input id="venue-address" {...register("address")} />
          </div>
          <DialogFooter>
            <Button type="submit" isLoading={createVenue.isPending}>
              Create
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
