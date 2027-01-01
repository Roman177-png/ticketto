import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { Controller, useForm, useWatch } from "react-hook-form";
import { toast } from "sonner";

import { useOrganizationsEventsTicketTypesCreate } from "@/api/generated/organizations/organizations";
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
import {
  type CreateTicketTypeInput,
  createTicketTypeSchema,
} from "@/features/organizer/types/schemas";

interface CreateTicketTypeDialogProps {
  organizationId: string;
  eventId: string;
}

export function CreateTicketTypeDialog({ organizationId, eventId }: CreateTicketTypeDialogProps) {
  const [open, setOpen] = useState(false);
  const {
    register,
    handleSubmit,
    reset,
    control,
    formState: { errors },
  } = useForm<CreateTicketTypeInput>({
    resolver: zodResolver(createTicketTypeSchema),
    defaultValues: { price_currency: "PLN", color: "#c2540f", visibility: "public" },
  });
  const createTicketType = useOrganizationsEventsTicketTypesCreate();
  const visibility = useWatch({ control, name: "visibility" });

  const onSubmit = handleSubmit((data) => {
    createTicketType.mutate(
      {
        organizationId,
        eventId,
        data: {
          name: data.name,
          price_amount: Number(data.price_amount).toFixed(2),
          price_currency: data.price_currency,
          color: data.color,
          capacity: data.capacity ? Number(data.capacity) : null,
          sales_start_at: data.sales_start_at
            ? new Date(data.sales_start_at).toISOString()
            : null,
          sales_end_at: data.sales_end_at ? new Date(data.sales_end_at).toISOString() : null,
          per_order_limit: data.per_order_limit ? Number(data.per_order_limit) : null,
          per_buyer_limit: data.per_buyer_limit ? Number(data.per_buyer_limit) : null,
          visibility: data.visibility,
          access_code: data.access_code ?? "",
          access_code_max_uses: data.access_code_max_uses
            ? Number(data.access_code_max_uses)
            : null,
        },
      },
      {
        onSuccess: () => {
          toast.success("Ticket type added");
          reset();
          setOpen(false);
        },
        onError: () => toast.error("Could not add the ticket type."),
      },
    );
  });

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="sm">Add ticket type</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>New ticket type</DialogTitle>
          <DialogDescription>
            Leave capacity empty for a seated type — its limit comes from the seats you assign
            it in the seat map. Set a capacity to make it general admission instead.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={onSubmit} className="flex max-h-[70vh] flex-col gap-4 overflow-y-auto">
          <div className="flex flex-col gap-2">
            <Label htmlFor="tier-name">Name</Label>
            <Input id="tier-name" {...register("name")} autoFocus />
            {errors.name && <p className="text-sm text-destructive">{errors.name.message}</p>}
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="flex flex-col gap-2">
              <Label htmlFor="tier-price">Price</Label>
              <Input
                id="tier-price"
                type="number"
                min={0}
                step="0.01"
                {...register("price_amount")}
              />
              {errors.price_amount && (
                <p className="text-sm text-destructive">{errors.price_amount.message}</p>
              )}
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="tier-currency">Currency</Label>
              <Input id="tier-currency" maxLength={3} {...register("price_currency")} />
              {errors.price_currency && (
                <p className="text-sm text-destructive">{errors.price_currency.message}</p>
              )}
            </div>
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="tier-color">Color</Label>
            <Input id="tier-color" type="color" className="h-10 w-20 p-1" {...register("color")} />
            {errors.color && <p className="text-sm text-destructive">{errors.color.message}</p>}
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="tier-capacity">General admission capacity</Label>
            <Input
              id="tier-capacity"
              type="number"
              min={1}
              placeholder="Seated — leave empty"
              {...register("capacity")}
            />
            {errors.capacity && (
              <p className="text-sm text-destructive">{errors.capacity.message}</p>
            )}
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="flex flex-col gap-2">
              <Label htmlFor="tier-sales-start">Sales start</Label>
              <Input id="tier-sales-start" type="datetime-local" {...register("sales_start_at")} />
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="tier-sales-end">Sales end</Label>
              <Input id="tier-sales-end" type="datetime-local" {...register("sales_end_at")} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="flex flex-col gap-2">
              <Label htmlFor="tier-order-limit">Limit / order</Label>
              <Input
                id="tier-order-limit"
                type="number"
                min={1}
                placeholder="No limit"
                {...register("per_order_limit")}
              />
              {errors.per_order_limit && (
                <p className="text-sm text-destructive">{errors.per_order_limit.message}</p>
              )}
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="tier-buyer-limit">Limit / buyer</Label>
              <Input
                id="tier-buyer-limit"
                type="number"
                min={1}
                placeholder="No limit"
                {...register("per_buyer_limit")}
              />
              {errors.per_buyer_limit && (
                <p className="text-sm text-destructive">{errors.per_buyer_limit.message}</p>
              )}
            </div>
          </div>
          <div className="flex flex-col gap-2">
            <Label>Visibility</Label>
            <Controller
              control={control}
              name="visibility"
              render={({ field }) => (
                <Select value={field.value} onValueChange={field.onChange}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="public">Public</SelectItem>
                    <SelectItem value="hidden">Hidden — needs an access code</SelectItem>
                  </SelectContent>
                </Select>
              )}
            />
          </div>
          {visibility === "hidden" && (
            <div className="grid grid-cols-2 gap-4">
              <div className="flex flex-col gap-2">
                <Label htmlFor="tier-access-code">Access code</Label>
                <Input id="tier-access-code" {...register("access_code")} />
                {errors.access_code && (
                  <p className="text-sm text-destructive">{errors.access_code.message}</p>
                )}
              </div>
              <div className="flex flex-col gap-2">
                <Label htmlFor="tier-access-code-uses">Max uses</Label>
                <Input
                  id="tier-access-code-uses"
                  type="number"
                  min={1}
                  placeholder="No limit"
                  {...register("access_code_max_uses")}
                />
              </div>
            </div>
          )}
          <DialogFooter>
            <Button type="submit" isLoading={createTicketType.isPending}>
              Create
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
