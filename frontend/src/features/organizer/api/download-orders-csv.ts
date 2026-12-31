import { apiClient } from "@/lib/api-client";

export async function downloadOrdersCsv(
  organizationId: string,
  eventId: string,
): Promise<void> {
  const blob = await apiClient<Blob>(
    {
      url: `/api/organizations/${organizationId}/events/${eventId}/analytics/orders-export/`,
      method: "GET",
    },
    { responseType: "blob" },
  );
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `orders-${eventId}.csv`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
