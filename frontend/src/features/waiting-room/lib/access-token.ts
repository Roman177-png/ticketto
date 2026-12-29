const KEY_PREFIX = "ticketo-waiting-room-token:";

export function getStoredAccessToken(eventId: string): string {
  return sessionStorage.getItem(KEY_PREFIX + eventId) ?? "";
}

export function storeAccessToken(eventId: string, token: string): void {
  sessionStorage.setItem(KEY_PREFIX + eventId, token);
}
