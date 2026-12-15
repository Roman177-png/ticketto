import { ScanLine } from "lucide-react";
import { Outlet } from "react-router-dom";

export function ScannerLayout() {
  return (
    <div className="flex min-h-svh flex-col bg-background">
      <header className="flex items-center gap-2 border-b border-border p-4">
        <ScanLine className="size-5 text-primary" />
        <span className="font-display font-semibold">Ticketo Scanner</span>
      </header>
      <main className="flex-1 p-4">
        <Outlet />
      </main>
    </div>
  );
}
