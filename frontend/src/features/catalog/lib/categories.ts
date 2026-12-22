export const CATEGORY_LABELS: Record<string, string> = {
  concert: "Concert",
  theater: "Theater",
  sports: "Sports",
  conference: "Conference",
  festival: "Festival",
  other: "Other",
};

export function categoryLabel(category: string): string {
  return CATEGORY_LABELS[category] ?? category;
}
