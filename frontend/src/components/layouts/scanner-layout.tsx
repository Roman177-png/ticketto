import { ScanLine, WifiOff } from "lucide-react";
import { useEffect, useState } from "react";
import { Outlet } from "react-router-dom";
import { registerSW } from "virtual:pwa-register";

export function ScannerLayout() {
  const [isOnline, setIsOnline] = useState(navigator.onLine);

  useEffect(() => {
    // Scoped to /scanner — the public site never gets a service worker that could
    // serve it stale catalog data.
    registerSW({ immediate: true });

    const goOnline = () => setIsOnline(true);
    const goOffline = () => setIsOnline(false);
    window.addEventListener("online", goOnline);
    window.addEventListener("offline", goOffline);
    return () => {
      window.removeEventListener("online", goOnline);
      window.removeEventListener("offline", goOffline);
    };
  }, []);

  return (
    <div className="flex min-h-svh flex-col bg-background">
      <header className="flex items-center justify-between gap-2 border-b border-border p-4">
        <span className="flex items-center gap-2">
          <ScanLine className="size-5 text-primary" />
          <span className="font-display font-semibold">Ticketo Scanner</span>
        </span>
        {!isOnline && (
          <span className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-amber-600">
            <WifiOff className="size-4" />
            Offline
          </span>
        )}
      </header>
      <main className="flex-1 p-4">
        <Outlet />
      </main>
    </div>
  );
}
