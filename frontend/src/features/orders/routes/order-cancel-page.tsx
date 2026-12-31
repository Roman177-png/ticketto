import { XCircle } from "lucide-react";
import { Link } from "react-router-dom";

import { Button } from "@/components/ui/button";

export function OrderCancelPage() {
  return (
    <div className="mx-auto flex min-h-svh max-w-md flex-col items-center justify-center gap-4 px-4 py-10 text-center">
      <XCircle className="size-12 text-muted-foreground" aria-hidden="true" />
      <h1 className="font-display text-3xl font-bold">Payment cancelled</h1>
      <p className="text-muted-foreground">
        No charge was made. Your seats may still be held for a short while if you want to try again.
      </p>
      <Button asChild variant="outline">
        <Link to="/events">Browse events</Link>
      </Button>
    </div>
  );
}
