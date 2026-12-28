import { apiClient } from "@/lib/api-client";

export async function downloadTicketPdf(ticketId: string): Promise<void> {
  const blob = await apiClient<Blob>(
    { url: `/api/tickets/${ticketId}/pdf/`, method: "GET" },
    { responseType: "blob" },
  );
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `ticket-${ticketId}.pdf`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
