import { z } from "zod";

export const createOrganizationSchema = z.object({
  name: z.string().min(2, "Name must be at least 2 characters").max(200),
});
export type CreateOrganizationInput = z.infer<typeof createOrganizationSchema>;

export const createVenueSchema = z.object({
  name: z.string().min(2, "Name must be at least 2 characters").max(200),
  city: z.string().max(120).optional(),
  address: z.string().max(255).optional(),
});
export type CreateVenueInput = z.infer<typeof createVenueSchema>;

export const createEventSchema = z
  .object({
    venue_id: z.string().uuid("Pick a venue"),
    name: z.string().min(2, "Name must be at least 2 characters").max(200),
    starts_at: z.string().min(1, "Start date is required"),
    ends_at: z.string().min(1, "End date is required"),
    max_tickets_per_person: z
      .string()
      .refine((value) => value === "" || (Number.isInteger(Number(value)) && Number(value) >= 1), {
        message: "Must be a positive whole number",
      })
      .optional(),
  })
  .refine((data) => new Date(data.ends_at) > new Date(data.starts_at), {
    message: "End must be after start",
    path: ["ends_at"],
  });
export type CreateEventInput = z.infer<typeof createEventSchema>;

const optionalPositiveInt = z
  .string()
  .refine((value) => value === "" || (Number.isInteger(Number(value)) && Number(value) >= 1), {
    message: "Must be a positive whole number",
  })
  .optional();

export const createTicketTypeSchema = z.object({
  name: z.string().min(1, "Name is required").max(120),
  price_amount: z.string().refine((value) => !Number.isNaN(Number(value)) && Number(value) >= 0, {
    message: "Price cannot be negative",
  }),
  price_currency: z
    .string()
    .length(3, "Use a 3-letter currency code")
    .transform((value) => value.toUpperCase()),
  color: z.string().regex(/^#[0-9a-fA-F]{6}$/, "Use a hex color like #4f46e5"),
  capacity: optionalPositiveInt,
  sales_start_at: z.string().optional(),
  sales_end_at: z.string().optional(),
  per_order_limit: optionalPositiveInt,
  per_buyer_limit: optionalPositiveInt,
  visibility: z.enum(["public", "hidden"]),
  access_code: z.string().max(40).optional(),
  access_code_max_uses: optionalPositiveInt,
});
export type CreateTicketTypeInput = z.infer<typeof createTicketTypeSchema>;

export const inviteMemberSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  role: z.enum(["owner", "manager", "scanner"]),
});
export type InviteMemberInput = z.infer<typeof inviteMemberSchema>;
