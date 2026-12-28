import { useCallback, useEffect, useRef, useState } from "react";

import { useOrganizationsEventsCheckinManifestRetrieve } from "@/api/generated/organizations/organizations";
import { CameraScanner } from "@/features/scanner/components/camera-scanner";
import { EventPicker } from "@/features/scanner/components/event-picker";
import { ScanResultBanner, type ScanStatus } from "@/features/scanner/components/scan-result-banner";
import { getDeviceId } from "@/features/scanner/lib/device";
import {
  countPendingScans,
  enqueueScan,
  loadManifest,
  saveManifest,
  wasAcceptedLocally,
  type ManifestRecord,
} from "@/features/scanner/lib/db";
import { reasonLabel } from "@/features/scanner/lib/reasons";
import { clearSelection, loadSelection, saveSelection, type ScannerSelection } from "@/features/scanner/lib/selection";
import { drainQueue } from "@/features/scanner/lib/sync";
import { verifyQrPayload } from "@/features/scanner/lib/verify";

interface LastResult {
  key: string;
  status: ScanStatus;
  message: string;
  detail?: string;
}

const IDLE_RESULT: LastResult = { key: "idle", status: "idle", message: "Point the camera at a ticket" };
const RESCAN_WINDOW_MS = 3000;

export function ScannerHomePage() {
  const [selection, setSelection] = useState<ScannerSelection | null>(() => loadSelection());
  const [manifest, setManifest] = useState<ManifestRecord | null>(null);
  const [pendingCount, setPendingCount] = useState(0);
  const [lastResult, setLastResult] = useState<LastResult>(IDLE_RESULT);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const lastScanRef = useRef<{ payload: string; at: number } | null>(null);

  useEffect(() => {
    if (!selection) return;
    loadManifest().then((cached) => {
      if (cached && cached.eventId === selection.eventId) setManifest(cached);
    });
  }, [selection]);

  const manifestQuery = useOrganizationsEventsCheckinManifestRetrieve(
    selection?.organizationId ?? "",
    selection?.eventId ?? "",
    { query: { enabled: Boolean(selection), retry: 1 } },
  );

  useEffect(() => {
    if (!selection || !manifestQuery.data) return;
    const data = manifestQuery.data;
    const record: ManifestRecord = {
      organizationId: selection.organizationId,
      eventId: selection.eventId,
      publicKey: data.public_key,
      tickets: Object.fromEntries(
        data.tickets.map((ticket) => [ticket.id, { version: ticket.version, status: ticket.status }]),
      ),
      fetchedAt: new Date().toISOString(),
    };
    saveManifest(record).then(() => setManifest(record));
  }, [selection, manifestQuery.data]);

  const refreshPendingCount = useCallback(() => {
    countPendingScans().then(setPendingCount);
  }, []);

  useEffect(() => {
    refreshPendingCount();
  }, [refreshPendingCount]);

  const trySync = useCallback(async () => {
    if (!selection) return;
    try {
      await drainQueue(selection.organizationId, selection.eventId);
    } catch {
      // stays queued in IndexedDB; retried on the next trigger
    } finally {
      refreshPendingCount();
    }
  }, [selection, refreshPendingCount]);

  useEffect(() => {
    trySync();
    const interval = setInterval(trySync, 15000);
    window.addEventListener("online", trySync);
    return () => {
      clearInterval(interval);
      window.removeEventListener("online", trySync);
    };
  }, [trySync]);

  const handleDecode = useCallback(
    async (text: string) => {
      if (!selection || !manifest) return;

      const now = Date.now();
      if (lastScanRef.current && lastScanRef.current.payload === text && now - lastScanRef.current.at < RESCAN_WINDOW_MS) {
        return;
      }
      lastScanRef.current = { payload: text, at: now };

      const clientScanId = crypto.randomUUID();
      const scannedAt = new Date().toISOString();
      const verification = verifyQrPayload(text, manifest.publicKey);

      let status: ScanStatus;
      let reason: string;
      let ticketId: string | null = null;

      if (verification.ok) {
        ticketId = verification.claims.ticketId;
        if (verification.claims.eventId !== selection.eventId) {
          status = "invalid";
          reason = "wrong_event";
        } else {
          const known = manifest.tickets[ticketId];
          if (!known) {
            status = "invalid";
            reason = "unknown_ticket";
          } else if (known.version !== verification.claims.version) {
            status = "invalid";
            reason = "stale_version";
          } else if (known.status !== "valid") {
            status = "invalid";
            reason = "revoked";
          } else if (await wasAcceptedLocally(ticketId)) {
            status = "duplicate";
            reason = "duplicate_same_gate";
          } else {
            status = "accepted";
            reason = "";
          }
        }
      } else {
        status = "invalid";
        reason = verification.reason;
      }

      await enqueueScan({
        clientScanId,
        organizationId: selection.organizationId,
        eventId: selection.eventId,
        ticketId,
        qrPayload: text,
        deviceId: getDeviceId(),
        scannedAt,
        synced: false,
        localResult: status,
        localReason: reason,
      });

      setLastResult({
        key: clientScanId,
        status,
        message: status === "accepted" ? "Admit" : status === "duplicate" ? "Already scanned" : "Deny",
        detail: reason ? reasonLabel(reason) : undefined,
      });
      refreshPendingCount();
      trySync();
    },
    [selection, manifest, refreshPendingCount, trySync],
  );

  if (!selection) {
    return (
      <EventPicker
        onSelect={(organizationId, eventId, eventName) => {
          const next = { organizationId, eventId, eventName };
          saveSelection(next);
          setSelection(next);
        }}
      />
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between gap-2 text-sm">
        <span className="font-semibold">{selection.eventName}</span>
        <button
          type="button"
          onClick={() => {
            clearSelection();
            setSelection(null);
            setManifest(null);
          }}
          className="cursor-pointer text-muted-foreground underline underline-offset-2"
        >
          Change event
        </button>
      </div>

      {manifestQuery.isError && (
        <p className="text-xs text-amber-600">
          Couldn&apos;t refresh the ticket list — using the cached copy if there is one.
        </p>
      )}

      {!manifest ? (
        <div className="h-64 animate-pulse rounded-md bg-muted" />
      ) : (
        <>
          <CameraScanner paused={false} onDecode={handleDecode} onCameraError={setCameraError} />
          {cameraError && <p className="text-sm text-destructive">{cameraError}</p>}
          <ScanResultBanner
            scanKey={lastResult.key}
            status={lastResult.status}
            message={lastResult.message}
            detail={lastResult.detail}
          />
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <span>{pendingCount > 0 ? `${pendingCount} scan(s) waiting to sync` : "All scans synced"}</span>
            <button type="button" onClick={trySync} className="cursor-pointer underline underline-offset-2">
              Sync now
            </button>
          </div>
        </>
      )}
    </div>
  );
}
