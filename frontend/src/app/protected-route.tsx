import { Navigate, Outlet, useLocation } from "react-router-dom";

import { useAuthStore } from "@/features/auth/stores/auth-store";

export function ProtectedRoute() {
  const status = useAuthStore((state) => state.status);
  const location = useLocation();

  if (status === "idle") {
    return (
      <div className="flex min-h-svh items-center justify-center bg-background">
        <span className="animate-pulse font-display text-2xl font-bold text-foreground">
          Ticketo<span className="text-primary">.</span>
        </span>
      </div>
    );
  }

  if (status === "anonymous") {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  return <Outlet />;
}
