import { useAuthStore } from "@/features/auth/stores/auth-store";

export function DashboardPage() {
  const user = useAuthStore((state) => state.user);

  return (
    <div className="flex flex-col gap-2">
      <h1 className="text-2xl">Welcome, {user?.first_name || user?.email}</h1>
      <p className="text-muted-foreground">
        Your events will show up here once the organizer panel ships.
      </p>
    </div>
  );
}
