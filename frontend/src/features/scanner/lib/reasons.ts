const REASON_LABELS: Record<string, string> = {
  revoked: "Ticket revoked",
  stale_version: "Ticket reissued — this code is old",
  wrong_event: "Wrong event",
  unknown_ticket: "Unknown ticket",
  bad_signature: "Invalid QR code",
  malformed: "Unreadable QR code",
  duplicate_same_gate: "Already scanned here",
  duplicate_other_gate: "Already scanned at another gate",
};

export function reasonLabel(reason: string): string {
  return REASON_LABELS[reason] ?? reason;
}
