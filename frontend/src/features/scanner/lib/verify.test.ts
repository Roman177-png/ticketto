import nacl from "tweetnacl";
import { describe, expect, it } from "vitest";

import { verifyQrPayload } from "@/features/scanner/lib/verify";

const TICKET_ID = "11111111-1111-4111-8111-111111111111";
const EVENT_ID = "22222222-2222-4222-8222-222222222222";

function uuidToBytes(uuid: string): Uint8Array {
  const hex = uuid.replace(/-/g, "");
  const bytes = new Uint8Array(16);
  for (let i = 0; i < 16; i += 1) bytes[i] = Number.parseInt(hex.slice(i * 2, i * 2 + 2), 16);
  return bytes;
}

function writeUint32BE(value: number): Uint8Array {
  const bytes = new Uint8Array(4);
  bytes[0] = (value >>> 24) & 0xff;
  bytes[1] = (value >>> 16) & 0xff;
  bytes[2] = (value >>> 8) & 0xff;
  bytes[3] = value & 0xff;
  return bytes;
}

function bytesToBase64(bytes: Uint8Array): string {
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary);
}

function bytesToBase64Url(bytes: Uint8Array): string {
  return bytesToBase64(bytes).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function buildPayload(keyPair: nacl.SignKeyPair, version: number): string {
  const message = new Uint8Array(36);
  message.set(uuidToBytes(TICKET_ID), 0);
  message.set(uuidToBytes(EVENT_ID), 16);
  message.set(writeUint32BE(version), 32);
  const signature = nacl.sign.detached(message, keyPair.secretKey);
  const blob = new Uint8Array(message.length + signature.length);
  blob.set(message, 0);
  blob.set(signature, message.length);
  return bytesToBase64Url(blob);
}

describe("verifyQrPayload", () => {
  const keyPair = nacl.sign.keyPair();
  const publicKeyBase64 = bytesToBase64(keyPair.publicKey);

  it("verifies a correctly signed payload and decodes its claims", () => {
    const payload = buildPayload(keyPair, 1);

    const result = verifyQrPayload(payload, publicKeyBase64);

    expect(result.ok).toBe(true);
    if (result.ok) {
      expect(result.claims).toEqual({ ticketId: TICKET_ID, eventId: EVENT_ID, version: 1 });
    }
  });

  it("rejects a payload signed with a different key", () => {
    const payload = buildPayload(keyPair, 1);
    const otherPublicKey = bytesToBase64(nacl.sign.keyPair().publicKey);

    const result = verifyQrPayload(payload, otherPublicKey);

    expect(result).toEqual({ ok: false, reason: "bad_signature" });
  });

  it("rejects a tampered payload", () => {
    const payload = buildPayload(keyPair, 1);
    const tampered = payload.slice(0, -4) + (payload.at(-4) === "A" ? "B" : "A") + payload.slice(-3);

    const result = verifyQrPayload(tampered, publicKeyBase64);

    expect(result.ok).toBe(false);
  });

  it("rejects a payload that isn't valid base64url", () => {
    const result = verifyQrPayload("not valid base64url!!", publicKeyBase64);

    expect(result).toEqual({ ok: false, reason: "malformed" });
  });

  it("rejects a payload of the wrong length", () => {
    const result = verifyQrPayload(bytesToBase64Url(new Uint8Array(10)), publicKeyBase64);

    expect(result).toEqual({ ok: false, reason: "malformed" });
  });
});
