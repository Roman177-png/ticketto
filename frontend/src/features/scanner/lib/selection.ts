const STORAGE_KEY = "ticketo-scanner-selection";

export interface ScannerSelection {
  organizationId: string;
  eventId: string;
  eventName: string;
}

export function loadSelection(): ScannerSelection | null {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as ScannerSelection;
  } catch {
    return null;
  }
}

export function saveSelection(selection: ScannerSelection): void {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(selection));
}

export function clearSelection(): void {
  localStorage.removeItem(STORAGE_KEY);
}
