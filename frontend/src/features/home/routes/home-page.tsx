import { Link } from "react-router-dom";

import { Button } from "@/components/ui/button";

export function HomePage() {
  return (
    <div className="mx-auto flex max-w-6xl flex-col items-center gap-4 px-4 py-24 text-center">
      <h1 className="text-4xl">Reserved seating, done right</h1>
      <p className="max-w-xl text-muted-foreground">
        Ticketo is a ticketing platform for events with numbered seats and general admission zones.
      </p>
      <Button asChild size="lg">
        <Link to="/events">Browse events</Link>
      </Button>
    </div>
  );
}
