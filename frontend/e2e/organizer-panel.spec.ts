import { expect, test } from "@playwright/test";

import { login } from "./helpers.ts";

test("organizer can open their events list and an event's analytics", async ({ page }) => {
  await login(page, "demo-owner@example.com");

  await page.goto("/organizer", { waitUntil: "domcontentloaded" });
  await page.getByRole("button", { name: /Demo Org/ }).click();
  await page.waitForURL(/\/organizer\/.+\/events/, { waitUntil: "domcontentloaded" });

  await expect(page.getByRole("link", { name: "Demo Night" })).toBeVisible();

  await page.getByRole("link", { name: "Demo Night" }).click();
  await page.getByRole("link", { name: "Analytics" }).click();

  await expect(page.getByRole("heading", { name: /Demo Night · Analytics/ })).toBeVisible();
});
