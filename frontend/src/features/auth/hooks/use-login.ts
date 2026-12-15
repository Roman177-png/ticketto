import { useMutation } from "@tanstack/react-query";

import { authLoginCreate, authMeRetrieve } from "@/api/generated/auth/auth";
import type { Login } from "@/api/generated/models";
import { useAuthStore } from "@/features/auth/stores/auth-store";

async function login(credentials: Login): Promise<void> {
  const { access } = await authLoginCreate(credentials);
  useAuthStore.getState().setAccessToken(access);
  const user = await authMeRetrieve();
  useAuthStore.getState().setSession(access, user);
}

export function useLogin() {
  return useMutation({ mutationFn: login });
}
