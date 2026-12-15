import { useEffect } from "react";

import { authMeRetrieve, authRefreshCreate } from "@/api/generated/auth/auth";
import { useAuthStore } from "@/features/auth/stores/auth-store";

export function useBootstrapAuth(): void {
  useEffect(() => {
    let cancelled = false;

    async function bootstrap(): Promise<void> {
      try {
        const { access } = await authRefreshCreate();
        if (cancelled) return;
        const user = await authMeRetrieve();
        if (cancelled) return;
        useAuthStore.getState().setSession(access, user);
      } catch {
        if (!cancelled) {
          useAuthStore.getState().clearSession();
        }
      }
    }

    void bootstrap();
    return () => {
      cancelled = true;
    };
  }, []);
}
