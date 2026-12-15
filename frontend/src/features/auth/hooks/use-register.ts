import { useAuthRegisterCreate } from "@/api/generated/auth/auth";

export function useRegister() {
  return useAuthRegisterCreate();
}
