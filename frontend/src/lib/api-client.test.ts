import { HttpResponse, http } from "msw";
import { beforeEach, describe, expect, it } from "vitest";

import { axiosInstance } from "@/lib/api-client";
import { useAuthStore } from "@/features/auth/stores/auth-store";
import { server } from "@/mocks/server";

const PROTECTED_URL = "http://localhost:8000/api/protected/";
const REFRESH_URL = "http://localhost:8000/api/auth/refresh/";

describe("axios refresh interceptor", () => {
  beforeEach(() => {
    useAuthStore.getState().clearSession();
  });

  it("refreshes the access token and retries the original request on a 401", async () => {
    let protectedCalls = 0;
    server.use(
      http.get(PROTECTED_URL, () => {
        protectedCalls += 1;
        if (protectedCalls === 1) {
          return HttpResponse.json({ detail: "expired" }, { status: 401 });
        }
        return HttpResponse.json({ ok: true });
      }),
      http.post(REFRESH_URL, () => HttpResponse.json({ access: "new-token" })),
    );

    const response = await axiosInstance.get(PROTECTED_URL);

    expect(response.data).toEqual({ ok: true });
    expect(protectedCalls).toBe(2);
    expect(useAuthStore.getState().accessToken).toBe("new-token");
  });

  it("queues concurrent requests behind a single refresh call", async () => {
    let refreshCalls = 0;
    server.use(
      http.get(PROTECTED_URL, ({ request }) => {
        const auth = request.headers.get("authorization");
        if (auth !== "Bearer new-token") {
          return HttpResponse.json({ detail: "expired" }, { status: 401 });
        }
        return HttpResponse.json({ ok: true });
      }),
      http.post(REFRESH_URL, () => {
        refreshCalls += 1;
        return HttpResponse.json({ access: "new-token" });
      }),
    );

    const responses = await Promise.all([
      axiosInstance.get(PROTECTED_URL),
      axiosInstance.get(PROTECTED_URL),
      axiosInstance.get(PROTECTED_URL),
    ]);

    expect(refreshCalls).toBe(1);
    for (const response of responses) {
      expect(response.data).toEqual({ ok: true });
    }
  });

  it("clears the session and rejects when the refresh call itself fails", async () => {
    useAuthStore.getState().setAccessToken("stale-token");
    server.use(
      http.get(PROTECTED_URL, () => HttpResponse.json({ detail: "expired" }, { status: 401 })),
      http.post(REFRESH_URL, () => HttpResponse.json({ detail: "invalid" }, { status: 401 })),
    );

    await expect(axiosInstance.get(PROTECTED_URL)).rejects.toBeTruthy();
    expect(useAuthStore.getState().status).toBe("anonymous");
    expect(useAuthStore.getState().accessToken).toBeNull();
  });

  it("does not attempt to refresh on non-401 errors", async () => {
    server.use(
      http.get(PROTECTED_URL, () => HttpResponse.json({ detail: "nope" }, { status: 500 })),
    );

    await expect(axiosInstance.get(PROTECTED_URL)).rejects.toBeTruthy();
  });
});
