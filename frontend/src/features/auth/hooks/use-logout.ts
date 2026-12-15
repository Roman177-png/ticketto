import { useMutation } from "@tanstack/react-query";

import { authLogoutCreate } from "@/api/generated/auth/auth";
import { useAuthStore } from "@/features/auth/stores/auth-store";

async function logout(): Promise<void> {
  try {
    await authLogoutCreate();
  } finally {
    useAuthStore.getState().clearSession();
  }
}

export function useLogout() {
  return useMutation({ mutationFn: logout });
}
