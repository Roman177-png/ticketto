import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";

import { useOrganizationsEventsPriceTiersCreate } from "@/api/generated/organizations/organizations";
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
  type CreatePriceTierInput,
  createPriceTierSchema,
} from "@/features/organizer/types/schemas";

interface CreatePriceTierDialogProps {
  organizationId: string;
  eventId: string;
}

export function CreatePriceTierDialog({ organizationId, eventId }: CreatePriceTierDialogProps) {
  const [open, setOpen] = useState(false);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<CreatePriceTierInput>({
    resolver: zodResolver(createPriceTierSchema),
    defaultValues: { price_currency: "USD", color: "#c2540f" },
  });
  const createPriceTier = useOrganizationsEventsPriceTiersCreate();

  const onSubmit = handleSubmit((data) => {
    createPriceTier.mutate(
      {
        organizationId,
        eventId,
        data: {
          name: data.name,
          price_amount: Number(data.price_amount).toFixed(2),
          price_currency: data.price_currency,
          color: data.color,
        },
      },
      {
        onSuccess: () => {
          toast.success("Price tier added");
          reset();
          setOpen(false);
        },
        onError: () => toast.error("Could not add the price tier."),
      },
    );
  });

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="sm">Add price tier</Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>New price tier</DialogTitle>
          <DialogDescription>
            Assigning it to seats or zones happens once the seat map editor ships.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={onSubmit} className="flex flex-col gap-4">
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
          <DialogFooter>
            <Button type="submit" isLoading={createPriceTier.isPending}>
              Create
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
