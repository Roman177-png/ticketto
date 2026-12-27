import { Link, Outlet } from "react-router-dom";

import { ThemeToggle } from "@/components/theme-toggle";
import { useAuthStore } from "@/features/auth/stores/auth-store";

export function PublicLayout() {
  const user = useAuthStore((state) => state.user);

  return (
    <div className="flex min-h-svh flex-col">
      <header className="border-b-2 border-foreground">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-5 sm:px-6">
          <Link to="/" className="font-display text-2xl font-bold tracking-tight">
            Ticketo<span className="text-primary">.</span>
          </Link>
          <nav className="flex items-center gap-5">
            <Link
              to="/events"
              className="hidden text-xs font-semibold uppercase tracking-wider hover:text-primary sm:inline"
            >
              Events
            </Link>
            {user ? (
              <>
                <Link
                  to="/tickets"
                  className="hidden text-xs font-semibold uppercase tracking-wider hover:text-primary sm:inline"
                >
                  My tickets
                </Link>
                <Link
                  to="/organizer"
                  className="text-xs font-semibold uppercase tracking-wider hover:text-primary"
                >
                  Organizer panel
                </Link>
              </>
            ) : (
              <Link
                to="/login"
                className="text-xs font-semibold uppercase tracking-wider hover:text-primary"
              >
                Log in
              </Link>
            )}
            <ThemeToggle />
          </nav>
        </div>
      </header>
      <main className="flex-1">
        <Outlet />
      </main>
      <footer className="border-t border-border">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-8 text-xs text-muted-foreground sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <span className="font-display text-base text-foreground">Ticketo</span>
          <span>Reserved seating, done right.</span>
        </div>
      </footer>
    </div>
  );
}
