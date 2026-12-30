import { zodResolver } from "@hookform/resolvers/zod";
import { useQueryClient } from "@tanstack/react-query";
import axios from "axios";
import { Tag } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";

import { useResaleListingsCreate } from "@/api/generated/resale/resale";
import { getTicketsListQueryKey } from "@/api/generated/tickets/tickets";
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
import { type ResellTicketInput, resellTicketSchema } from "@/features/tickets/types/schemas";

export function ResellTicketDialog({ ticketId }: { ticketId: string }) {
  const [open, setOpen] = useState(false);
  const queryClient = useQueryClient();
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<ResellTicketInput>({ resolver: zodResolver(resellTicketSchema) });
  const createListing = useResaleListingsCreate();

  const onSubmit = handleSubmit((data) => {
    createListing.mutate(
      { data: { ticket_id: ticketId, price_amount: data.price_amount } },
      {
        onSuccess: () => {
          toast.success("Listed for resale.");
          queryClient.invalidateQueries({ queryKey: getTicketsListQueryKey() });
          reset();
          setOpen(false);
        },
        onError: (error) => {
          const detail =
            axios.isAxiosError(error) &&
            typeof error.response?.data === "object" &&
            error.response?.data &&
            "detail" in error.response.data
              ? String((error.response.data as { detail: unknown }).detail)
              : null;
          toast.error(detail ?? "Couldn't list this ticket for resale.");
        },
      },
    );
  });

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="outline" size="sm">
          <Tag className="size-4" />
          Resell
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>List this ticket for resale</DialogTitle>
          <DialogDescription>
            Price can't exceed what you originally paid. We take a 5% fee when it sells.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={onSubmit} className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Label htmlFor="resale-price">Asking price</Label>
            <Input
              id="resale-price"
              type="number"
              step="0.01"
              min="0.01"
              {...register("price_amount")}
              autoFocus
            />
            {errors.price_amount && (
              <p className="text-sm text-destructive">{errors.price_amount.message}</p>
            )}
          </div>
          <DialogFooter>
            <Button type="submit" isLoading={createListing.isPending}>
              List for resale
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
