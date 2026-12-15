import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderHook, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { beforeEach, describe, expect, it } from "vitest";

import { useLogout } from "@/features/auth/hooks/use-logout";
import { useAuthStore } from "@/features/auth/stores/auth-store";

function wrapper({ children }: { children: ReactNode }) {
  const queryClient = new QueryClient({ defaultOptions: { mutations: { retry: false } } });
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
}

describe("useLogout", () => {
  beforeEach(() => {
    useAuthStore.getState().setSession("some-token", {
      id: "1",
      email: "jane@example.com",
      first_name: "Jane",
      last_name: "Doe",
      is_email_verified: true,
    });
  });

  it("clears the session after a successful logout call", async () => {
    const { result } = renderHook(() => useLogout(), { wrapper });

    result.current.mutate();

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(useAuthStore.getState().status).toBe("anonymous");
    expect(useAuthStore.getState().accessToken).toBeNull();
  });
});
