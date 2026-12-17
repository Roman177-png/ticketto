import type { ToStatusEnum } from "@/api/generated/models";

export const ALLOWED_TRANSITIONS: Record<string, ToStatusEnum[]> = {
  draft: ["published", "cancelled"],
  published: ["on_sale", "cancelled"],
  on_sale: ["sold_out", "finished", "cancelled"],
  sold_out: ["on_sale", "finished", "cancelled"],
  finished: [],
  cancelled: [],
};

export const STATUS_LABELS: Record<string, string> = {
  draft: "Draft",
  published: "Published",
  on_sale: "On sale",
  sold_out: "Sold out",
  finished: "Finished",
  cancelled: "Cancelled",
};

export const STATUS_BADGE_VARIANT: Record<
  string,
  "default" | "secondary" | "success" | "destructive" | "outline"
> = {
  draft: "outline",
  published: "secondary",
  on_sale: "success",
  sold_out: "default",
  finished: "secondary",
  cancelled: "destructive",
};
