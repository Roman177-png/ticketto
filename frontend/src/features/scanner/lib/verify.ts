import nacl from "tweetnacl";

// Mirrors the backend's packing in apps/tickets/signing.py: ticket_id (16 bytes) +
// event_id (16 bytes) + version (4 bytes, big-endian) = 36 bytes, followed by a
// 64-byte Ed25519 signature over those 36 bytes.
const MESSAGE_SIZE = 36;
const SIGNATURE_SIZE = 64;

export interface TicketClaims {
  ticketId: string;
  eventId: string;
  version: number;
}

export type VerifyResult =
  | { ok: true; claims: TicketClaims }
  | { ok: false; reason: "malformed" | "bad_signature" };

function base64ToBytes(base64: string): Uint8Array {
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) bytes[i] = binary.charCodeAt(i);
  return bytes;
}

function base64UrlToBytes(payload: string): Uint8Array {
  const padded = payload + "=".repeat((4 - (payload.length % 4)) % 4);
  return base64ToBytes(padded.replace(/-/g, "+").replace(/_/g, "/"));
}

function bytesToUuid(bytes: Uint8Array): string {
  const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

function readUint32BE(bytes: Uint8Array, offset: number): number {
  return (
    ((bytes[offset] << 24) | (bytes[offset + 1] << 16) | (bytes[offset + 2] << 8) | bytes[offset + 3]) >>>
    0
  );
}

export function verifyQrPayload(payload: string, publicKeyBase64: string): VerifyResult {
  let blob: Uint8Array;
  try {
    blob = base64UrlToBytes(payload);
  } catch {
    return { ok: false, reason: "malformed" };
  }
  if (blob.length !== MESSAGE_SIZE + SIGNATURE_SIZE) {
    return { ok: false, reason: "malformed" };
  }

  const message = blob.subarray(0, MESSAGE_SIZE);
  const signature = blob.subarray(MESSAGE_SIZE);
  const publicKey = base64ToBytes(publicKeyBase64);

  if (!nacl.sign.detached.verify(message, signature, publicKey)) {
    return { ok: false, reason: "bad_signature" };
  }

  return {
    ok: true,
    claims: {
      ticketId: bytesToUuid(message.subarray(0, 16)),
      eventId: bytesToUuid(message.subarray(16, 32)),
      version: readUint32BE(message, 32),
    },
  };
}
