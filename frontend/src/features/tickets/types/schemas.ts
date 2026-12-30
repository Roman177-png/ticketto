import { z } from "zod";

export const transferTicketSchema = z.object({
  to_email: z.string().email("Enter a valid email address"),
});
export type TransferTicketInput = z.infer<typeof transferTicketSchema>;

export const resellTicketSchema = z.object({
  price_amount: z
    .string()
    .min(1, "Enter a price")
    .refine((value) => Number(value) > 0, { message: "Must be greater than zero" }),
});
export type ResellTicketInput = z.infer<typeof resellTicketSchema>;
