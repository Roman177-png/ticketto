import { Link, Outlet } from "react-router-dom";

import { ThemeToggle } from "@/components/theme-toggle";
import { useAuthStore } from "@/features/auth/stores/auth-store";

export function PublicLayout() {
  const user = useAuthStore((state) => state.user);

  return (
    <div className="flex min-h-svh flex-col">
      <header className="border-b border-border">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4">
          <Link to="/" className="font-display text-lg font-bold">
            Ticketo
          </Link>
          <nav className="flex items-center gap-4">
            <ThemeToggle />
            {user ? (
              <Link to="/organizer" className="text-sm font-medium hover:underline">
                Organizer panel
              </Link>
            ) : (
              <Link to="/login" className="text-sm font-medium hover:underline">
                Log in
              </Link>
            )}
          </nav>
        </div>
      </header>
      <main className="flex-1">
        <Outlet />
      </main>
    </div>
  );
}
