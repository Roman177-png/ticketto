import * as DialogPrimitive from "@radix-ui/react-dialog";
import {
  CalendarDays,
  CreditCard,
  History,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  Users,
} from "lucide-react";
import { useState } from "react";
import { Link, Outlet, useNavigate, useParams } from "react-router-dom";

import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { useLogout } from "@/features/auth/hooks/use-logout";
import { useAuthStore } from "@/features/auth/stores/auth-store";

function OrganizerNav({
  organizationId,
  onNavigate,
}: {
  organizationId: string | undefined;
  onNavigate?: () => void;
}) {
  return (
    <nav className="flex flex-1 flex-col gap-1 text-sm">
      <Link
        to="/organizer"
        className="rounded-md px-3 py-2 hover:bg-muted"
        onClick={onNavigate}
      >
        Organizations
      </Link>
      {organizationId && (
        <>
          <Link
            to={`/organizer/${organizationId}/events`}
            className="flex items-center gap-2 rounded-md px-3 py-2 hover:bg-muted"
            onClick={onNavigate}
          >
            <CalendarDays className="size-4" />
            Events
          </Link>
          <Link
            to={`/organizer/${organizationId}/venues`}
            className="flex items-center gap-2 rounded-md px-3 py-2 hover:bg-muted"
            onClick={onNavigate}
          >
            <MapPin className="size-4" />
            Venues
          </Link>
          <Link
            to={`/organizer/${organizationId}/members`}
            className="flex items-center gap-2 rounded-md px-3 py-2 hover:bg-muted"
            onClick={onNavigate}
          >
            <Users className="size-4" />
            Team
          </Link>
          <Link
            to={`/organizer/${organizationId}/audit-log`}
            className="flex items-center gap-2 rounded-md px-3 py-2 hover:bg-muted"
            onClick={onNavigate}
          >
            <History className="size-4" />
            Audit log
          </Link>
          <Link
            to={`/organizer/${organizationId}/settings`}
            className="flex items-center gap-2 rounded-md px-3 py-2 hover:bg-muted"
            onClick={onNavigate}
          >
            <CreditCard className="size-4" />
            Payments
          </Link>
        </>
      )}
    </nav>
  );
}

export function OrganizerLayout() {
  const navigate = useNavigate();
  const { organizationId } = useParams<{ organizationId: string }>();
  const user = useAuthStore((state) => state.user);
  const logout = useLogout();
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  const handleLogout = () => {
    logout.mutate(undefined, {
      onSettled: () => void navigate("/login"),
    });
  };

  return (
    <div className="flex min-h-svh">
      <aside className="hidden w-60 flex-col border-r border-border bg-card p-4 md:flex">
        <Link to="/organizer" className="mb-6 flex items-center gap-2 font-display font-bold">
          <LayoutDashboard className="size-5 text-primary" />
          Ticketo
        </Link>
        <OrganizerNav organizationId={organizationId} />
        <div className="flex items-center justify-between border-t border-border pt-4">
          <span className="truncate text-sm text-muted-foreground">{user?.email}</span>
          <Button variant="ghost" size="icon" onClick={handleLogout} aria-label="Log out">
            <LogOut className="size-4" />
          </Button>
        </div>
      </aside>

      <DialogPrimitive.Root open={mobileNavOpen} onOpenChange={setMobileNavOpen}>
        <DialogPrimitive.Portal>
          <DialogPrimitive.Overlay className="fixed inset-0 z-50 bg-foreground/40 md:hidden" />
          <DialogPrimitive.Content
            className="fixed inset-y-0 left-0 z-50 flex w-72 max-w-[85vw] flex-col border-r border-border bg-card p-4 shadow-raised md:hidden"
          >
            <DialogPrimitive.Title className="mb-6 flex items-center gap-2 font-display font-bold">
              <LayoutDashboard className="size-5 text-primary" />
              Ticketo
            </DialogPrimitive.Title>
            <DialogPrimitive.Description className="sr-only">
              Organizer navigation
            </DialogPrimitive.Description>
            <OrganizerNav
              organizationId={organizationId}
              onNavigate={() => setMobileNavOpen(false)}
            />
            <div className="flex items-center justify-between border-t border-border pt-4">
              <span className="truncate text-sm text-muted-foreground">{user?.email}</span>
              <Button variant="ghost" size="icon" onClick={handleLogout} aria-label="Log out">
                <LogOut className="size-4" />
              </Button>
            </div>
          </DialogPrimitive.Content>
        </DialogPrimitive.Portal>
      </DialogPrimitive.Root>

      <div className="flex flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-border p-4">
          <Button
            variant="ghost"
            size="icon"
            className="md:hidden"
            onClick={() => setMobileNavOpen(true)}
            aria-label="Open menu"
          >
            <Menu className="size-5" />
          </Button>
          <span className="hidden md:block" />
          <ThemeToggle />
        </header>
        <main className="flex-1 p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
