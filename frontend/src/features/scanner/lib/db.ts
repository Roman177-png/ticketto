import { type IDBPDatabase, openDB } from "idb";

export interface ManifestRecord {
  organizationId: string;
  eventId: string;
  publicKey: string;
  tickets: Record<string, { version: number; status: string }>;
  fetchedAt: string;
}

export interface QueuedScan {
  clientScanId: string;
  organizationId: string;
  eventId: string;
  ticketId: string | null;
  qrPayload: string;
  deviceId: string;
  scannedAt: string;
  synced: boolean;
  // The verdict reached offline, from the signature and the cached manifest alone.
  localResult: "accepted" | "duplicate" | "invalid";
  localReason: string;
  // The server's verdict once synced — authoritative, can disagree with the local one
  // (e.g. another gate's scan of the same ticket arrives first).
  result?: string;
  reason?: string;
}

const DB_NAME = "ticketo-scanner";
const DB_VERSION = 1;

let dbPromise: Promise<IDBPDatabase> | null = null;

function db(): Promise<IDBPDatabase> {
  dbPromise ??= openDB(DB_NAME, DB_VERSION, {
    upgrade(database) {
      database.createObjectStore("manifest");
      database.createObjectStore("queue", { keyPath: "clientScanId" });
    },
  });
  return dbPromise;
}

export async function saveManifest(manifest: ManifestRecord): Promise<void> {
  (await db()).put("manifest", manifest, "current");
}

export async function loadManifest(): Promise<ManifestRecord | undefined> {
  return (await db()).get("manifest", "current");
}

export async function enqueueScan(scan: QueuedScan): Promise<void> {
  (await db()).put("queue", scan);
}

export async function listPendingScans(): Promise<QueuedScan[]> {
  const all: QueuedScan[] = await (await db()).getAll("queue");
  return all.filter((scan) => !scan.synced);
}

export async function countPendingScans(): Promise<number> {
  return (await listPendingScans()).length;
}

export async function markSynced(clientScanId: string, result: string, reason: string): Promise<void> {
  const database = await db();
  const scan: QueuedScan | undefined = await database.get("queue", clientScanId);
  if (!scan) return;
  await database.put("queue", { ...scan, synced: true, result, reason });
}

export async function wasAcceptedLocally(ticketId: string): Promise<boolean> {
  const all: QueuedScan[] = await (await db()).getAll("queue");
  return all.some(
    (scan) =>
      scan.ticketId === ticketId &&
      (scan.result === "accepted" || (scan.result === undefined && scan.localResult === "accepted")),
  );
}

export async function listRecentScans(limit: number): Promise<QueuedScan[]> {
  const all: QueuedScan[] = await (await db()).getAll("queue");
  return all.sort((a, b) => b.scannedAt.localeCompare(a.scannedAt)).slice(0, limit);
}
