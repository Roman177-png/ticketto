import { zodResolver } from "@hookform/resolvers/zod";
import { useQueryClient } from "@tanstack/react-query";
import axios from "axios";
import { Send } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";

import { getTicketsListQueryKey, useTicketsTransfer } from "@/api/generated/tickets/tickets";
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
import { type TransferTicketInput, transferTicketSchema } from "@/features/tickets/types/schemas";

export function TransferTicketDialog({ ticketId }: { ticketId: string }) {
  const [open, setOpen] = useState(false);
  const queryClient = useQueryClient();
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<TransferTicketInput>({ resolver: zodResolver(transferTicketSchema) });
  const transfer = useTicketsTransfer();

  const onSubmit = handleSubmit((data) => {
    transfer.mutate(
      { ticketId, data },
      {
        onSuccess: (result) => {
          toast.success(`Ticket transferred to ${result.transferred_to}`);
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
          toast.error(detail ?? "Couldn't transfer the ticket.");
        },
      },
    );
  });

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="outline" size="sm">
          <Send className="size-4" />
          Transfer
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Transfer this ticket</DialogTitle>
          <DialogDescription>
            The recipient needs a Ticketo account. Your copy stops working the moment it's sent.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={onSubmit} className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Label htmlFor="transfer-email">Recipient's email</Label>
            <Input id="transfer-email" type="email" {...register("to_email")} autoFocus />
            {errors.to_email && (
              <p className="text-sm text-destructive">{errors.to_email.message}</p>
            )}
          </div>
          <DialogFooter>
            <Button type="submit" isLoading={transfer.isPending}>
              Transfer ticket
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
