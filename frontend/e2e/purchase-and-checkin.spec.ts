import { expect, request, test } from "@playwright/test";

import { BACKEND_URL, DEMO_PASSWORD, login } from "./helpers.ts";

// The fake payment gateway (used whenever Stripe keys aren't configured, including this
// demo stack) redirects straight back to our own success page instead of a hosted
// checkout page — so completing the purchase here means doing what Stripe's webhook
// would do in production: POST the "checkout.session.completed" event ourselves.
test("buyer can purchase a seat with the fake gateway and the ticket is ready to scan", async ({
  page,
}) => {
  test.setTimeout(90000);
  await login(page, "demo-buyer@example.com");

  await page.goto("/events", { waitUntil: "domcontentloaded" });
  await page.getByPlaceholder("Search events…").fill("Demo Night");
  await page.getByPlaceholder("Search events…").press("Enter");
  await page.getByRole("link", { name: /Demo Night/ }).click();
  await page.getByRole("link", { name: "Select seats" }).click();

  // The seat map connects over a websocket; give it room to settle before
  // relying on its first snapshot.
  await expect(page.getByText("Live")).toBeVisible({ timeout: 20000 });
  const seat = page.locator('[data-seat-status="available"]').first();
  await expect(seat).toBeVisible({ timeout: 20000 });
  // React StrictMode double-renders the canvas in dev, briefly overlapping two copies
  // of the same seat at the same point; force bypasses that dev-only interception.
  await seat.click({ force: true });
  await page.getByRole("button", { name: "Hold seats" }).click();

  const buyButton = page.getByRole("button", { name: "Proceed to payment" });
  await expect(buyButton).toBeVisible();
  await buyButton.click();

  await page.waitForURL(/\/orders\/.+\/success\?session_id=/, { waitUntil: "domcontentloaded" });
  const url = new URL(page.url());
  // Stripe would substitute its own "{CHECKOUT_SESSION_ID}" placeholder before redirecting;
  // the fake gateway doesn't, so it just appends the real id as a second occurrence.
  const sessionIds = url.searchParams.getAll("session_id");
  const sessionId = sessionIds[sessionIds.length - 1];
  const orderId = url.pathname.split("/")[2];
  expect(sessionId).toBeTruthy();

  const api = await request.newContext({ baseURL: BACKEND_URL });
  const webhookResponse = await api.post("/api/payments/webhooks/stripe/", {
    data: {
      id: `evt_e2e_${crypto.randomUUID()}`,
      type: "checkout.session.completed",
      session_id: sessionId,
    },
  });
  expect(webhookResponse.ok()).toBe(true);

  await expect(page.getByText("Payment confirmed")).toBeVisible({ timeout: 10000 });

  const buyerLogin = await api.post("/api/auth/login/", {
    data: { email: "demo-buyer@example.com", password: DEMO_PASSWORD },
  });
  const { access: buyerToken } = (await buyerLogin.json()) as { access: string };

  // Ticket issuance runs off an outbox drained by celery-beat (every 10s in this
  // stack), not inline with the webhook request, so give it a few polls.
  let ticket: { id: string; event_id: string; qr_payload: string } | undefined;
  for (let attempt = 0; attempt < 10 && !ticket; attempt += 1) {
    const tickets = await api.get("/api/tickets/", {
      headers: { Authorization: `Bearer ${buyerToken}` },
    });
    const ticketList = (await tickets.json()) as Array<{
      id: string;
      event_id: string;
      qr_payload: string;
    }>;
    // Newest first, so this is the ticket the webhook above just issued.
    ticket = ticketList[0];
    if (!ticket) await new Promise((resolve) => setTimeout(resolve, 2000));
  }
  expect(ticket).toBeDefined();
  expect(orderId).toBeTruthy();

  const scannerLogin = await api.post("/api/auth/login/", {
    data: { email: "demo-scanner@example.com", password: DEMO_PASSWORD },
  });
  const { access: scannerToken } = (await scannerLogin.json()) as { access: string };

  const organizations = await api.get("/api/organizations/", {
    headers: { Authorization: `Bearer ${scannerToken}` },
  });
  const [organization] = (await organizations.json()) as Array<{ id: string }>;

  const scanResponse = await api.post(
    `/api/organizations/${organization.id}/events/${ticket!.event_id}/checkin/sync/`,
    {
      headers: { Authorization: `Bearer ${scannerToken}` },
      data: {
        device_id: "e2e-test-device",
        scans: [
          {
            client_scan_id: crypto.randomUUID(),
            qr_payload: ticket!.qr_payload,
            scanned_at: new Date().toISOString(),
          },
        ],
      },
    },
  );
  expect(scanResponse.ok()).toBe(true);
  const [outcome] = (await scanResponse.json()) as Array<{ result: string }>;
  expect(outcome.result).toBe("accepted");

  await api.dispose();
});
