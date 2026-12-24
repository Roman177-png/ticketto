import { useRouteError } from "react-router-dom";

import { Button } from "@/components/ui/button";

export function RouteError() {
  const error = useRouteError();
  console.error("Route error", error);

  return (
    <div className="flex min-h-svh flex-col items-center justify-center gap-4 px-4 text-center">
      <p className="font-display text-7xl font-bold text-primary">404</p>
      <h1 className="font-display text-2xl font-semibold">This page could not be loaded</h1>
      <p className="text-muted-foreground">Try going back, or reload the page.</p>
      <Button onClick={() => window.location.assign("/")}>Go home</Button>
    </div>
  );
}
