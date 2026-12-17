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

export const createPriceTierSchema = z.object({
  name: z.string().min(1, "Name is required").max(120),
  price_amount: z.string().refine((value) => !Number.isNaN(Number(value)) && Number(value) >= 0, {
    message: "Price cannot be negative",
  }),
  price_currency: z
    .string()
    .length(3, "Use a 3-letter currency code")
    .transform((value) => value.toUpperCase()),
  color: z.string().regex(/^#[0-9a-fA-F]{6}$/, "Use a hex color like #4f46e5"),
});
export type CreatePriceTierInput = z.infer<typeof createPriceTierSchema>;

export const inviteMemberSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  role: z.enum(["owner", "manager", "scanner"]),
});
export type InviteMemberInput = z.infer<typeof inviteMemberSchema>;
