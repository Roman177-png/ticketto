import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { Controller, useForm } from "react-hook-form";
import { toast } from "sonner";

import {
  useOrganizationsEventsCreate,
  useOrganizationsVenuesList,
} from "@/api/generated/organizations/organizations";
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { CreateVenueDialog } from "@/features/organizer/components/create-venue-dialog";
import { type CreateEventInput, createEventSchema } from "@/features/organizer/types/schemas";

interface CreateEventDialogProps {
  organizationId: string;
}

export function CreateEventDialog({ organizationId }: CreateEventDialogProps) {
  const [open, setOpen] = useState(false);
  const venues = useOrganizationsVenuesList(organizationId);
  const {
    register,
    handleSubmit,
    reset,
    control,
    setValue,
    formState: { errors },
  } = useForm<CreateEventInput>({ resolver: zodResolver(createEventSchema) });
  const createEvent = useOrganizationsEventsCreate();

  const onSubmit = handleSubmit((data) => {
    createEvent.mutate(
      {
        organizationId,
        data: {
          venue_id: data.venue_id,
          name: data.name,
          starts_at: new Date(data.starts_at).toISOString(),
          ends_at: new Date(data.ends_at).toISOString(),
          max_tickets_per_person: data.max_tickets_per_person
            ? Number(data.max_tickets_per_person)
            : null,
        },
      },
      {
        onSuccess: (event) => {
          toast.success(`${event.name} created as a draft`);
          reset();
          setOpen(false);
        },
        onError: () => toast.error("Could not create the event. Check the dates and try again."),
      },
    );
  });

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button>New event</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>New event</DialogTitle>
          <DialogDescription>It starts as a draft — publish it when it's ready.</DialogDescription>
        </DialogHeader>
        <form onSubmit={onSubmit} className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Label htmlFor="event-name">Name</Label>
            <Input id="event-name" {...register("name")} autoFocus />
            {errors.name && <p className="text-sm text-destructive">{errors.name.message}</p>}
          </div>

          <div className="flex flex-col gap-2">
            <Label>Venue</Label>
            <div className="flex items-center gap-2">
              <Controller
                control={control}
                name="venue_id"
                render={({ field }) => (
                  <Select value={field.value} onValueChange={field.onChange}>
                    <SelectTrigger>
                      <SelectValue placeholder="Pick a venue" />
                    </SelectTrigger>
                    <SelectContent>
                      {venues.data?.map((venue) => (
                        <SelectItem key={venue.id} value={venue.id}>
                          {venue.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              />
              <CreateVenueDialog
                organizationId={organizationId}
                onCreated={(id) => {
                  void venues.refetch();
                  setValue("venue_id", id);
                }}
              />
            </div>
            {errors.venue_id && (
              <p className="text-sm text-destructive">{errors.venue_id.message}</p>
            )}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="flex flex-col gap-2">
              <Label htmlFor="event-starts">Starts</Label>
              <Input id="event-starts" type="datetime-local" {...register("starts_at")} />
              {errors.starts_at && (
                <p className="text-sm text-destructive">{errors.starts_at.message}</p>
              )}
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="event-ends">Ends</Label>
              <Input id="event-ends" type="datetime-local" {...register("ends_at")} />
              {errors.ends_at && (
                <p className="text-sm text-destructive">{errors.ends_at.message}</p>
              )}
            </div>
          </div>

          <div className="flex flex-col gap-2">
            <Label htmlFor="event-max-tickets">Max tickets per person (optional)</Label>
            <Input
              id="event-max-tickets"
              type="number"
              min={1}
              {...register("max_tickets_per_person")}
            />
          </div>

          <DialogFooter>
            <Button type="submit" isLoading={createEvent.isPending}>
              Create
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
