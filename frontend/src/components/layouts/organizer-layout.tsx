import {
  CalendarDays,
  CreditCard,
  History,
  LayoutDashboard,
  LogOut,
  MapPin,
  Users,
} from "lucide-react";
import { Link, Outlet, useNavigate, useParams } from "react-router-dom";

import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { useLogout } from "@/features/auth/hooks/use-logout";
import { useAuthStore } from "@/features/auth/stores/auth-store";

export function OrganizerLayout() {
  const navigate = useNavigate();
  const { organizationId } = useParams<{ organizationId: string }>();
  const user = useAuthStore((state) => state.user);
  const logout = useLogout();

  const handleLogout = () => {
    logout.mutate(undefined, {
      onSettled: () => void navigate("/login"),
    });
  };

  return (
    <div className="flex min-h-svh">
      <aside className="flex w-60 flex-col border-r border-border bg-card p-4">
        <Link to="/organizer" className="mb-6 flex items-center gap-2 font-display font-bold">
          <LayoutDashboard className="size-5 text-primary" />
          Ticketo
        </Link>
        <nav className="flex flex-1 flex-col gap-1 text-sm">
          <Link to="/organizer" className="rounded-md px-3 py-2 hover:bg-muted">
            Organizations
          </Link>
          {organizationId && (
            <>
              <Link
                to={`/organizer/${organizationId}/events`}
                className="flex items-center gap-2 rounded-md px-3 py-2 hover:bg-muted"
              >
                <CalendarDays className="size-4" />
                Events
              </Link>
              <Link
                to={`/organizer/${organizationId}/venues`}
                className="flex items-center gap-2 rounded-md px-3 py-2 hover:bg-muted"
              >
                <MapPin className="size-4" />
                Venues
              </Link>
              <Link
                to={`/organizer/${organizationId}/members`}
                className="flex items-center gap-2 rounded-md px-3 py-2 hover:bg-muted"
              >
                <Users className="size-4" />
                Team
              </Link>
              <Link
                to={`/organizer/${organizationId}/audit-log`}
                className="flex items-center gap-2 rounded-md px-3 py-2 hover:bg-muted"
              >
                <History className="size-4" />
                Audit log
              </Link>
              <Link
                to={`/organizer/${organizationId}/settings`}
                className="flex items-center gap-2 rounded-md px-3 py-2 hover:bg-muted"
              >
                <CreditCard className="size-4" />
                Payments
              </Link>
            </>
          )}
        </nav>
        <div className="flex items-center justify-between border-t border-border pt-4">
          <span className="truncate text-sm text-muted-foreground">{user?.email}</span>
          <Button variant="ghost" size="icon" onClick={handleLogout} aria-label="Log out">
            <LogOut className="size-4" />
          </Button>
        </div>
      </aside>
      <div className="flex flex-1 flex-col">
        <header className="flex justify-end border-b border-border p-4">
          <ThemeToggle />
        </header>
        <main className="flex-1 p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
