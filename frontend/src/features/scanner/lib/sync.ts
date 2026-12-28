import { organizationsEventsCheckinSyncCreate } from "@/api/generated/organizations/organizations";
import { listPendingScans, markSynced } from "@/features/scanner/lib/db";

export async function drainQueue(organizationId: string, eventId: string): Promise<number> {
  const pending = await listPendingScans();
  const relevant = pending.filter(
    (scan) => scan.organizationId === organizationId && scan.eventId === eventId,
  );
  if (relevant.length === 0) return 0;

  const outcomes = await organizationsEventsCheckinSyncCreate(organizationId, eventId, {
    device_id: relevant[0].deviceId,
    scans: relevant.map((scan) => ({
      client_scan_id: scan.clientScanId,
      qr_payload: scan.qrPayload,
      scanned_at: scan.scannedAt,
    })),
  });

  for (const outcome of outcomes) {
    await markSynced(outcome.client_scan_id, outcome.result, outcome.reason);
  }
  return outcomes.length;
}
