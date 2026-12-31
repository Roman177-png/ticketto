import * as Sentry from "@sentry/react";

// No DSN in demo mode (and in CI) — skip init entirely rather than sending anything.
export function initSentry(): void {
  const dsn = import.meta.env.VITE_SENTRY_DSN;
  if (!dsn) return;

  Sentry.init({
    dsn,
    environment: import.meta.env.VITE_SENTRY_ENVIRONMENT ?? "development",
    tracesSampleRate: 0.1,
  });
}
