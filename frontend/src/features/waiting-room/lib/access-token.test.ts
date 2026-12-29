import { beforeEach, describe, expect, it } from "vitest";

import { getStoredAccessToken, storeAccessToken } from "@/features/waiting-room/lib/access-token";

describe("waiting room access token storage", () => {
  beforeEach(() => {
    sessionStorage.clear();
  });

  it("returns an empty string when nothing was stored", () => {
    expect(getStoredAccessToken("event-1")).toBe("");
  });

  it("round-trips a token scoped to its event id", () => {
    storeAccessToken("event-1", "token-a");
    storeAccessToken("event-2", "token-b");

    expect(getStoredAccessToken("event-1")).toBe("token-a");
    expect(getStoredAccessToken("event-2")).toBe("token-b");
  });
});
