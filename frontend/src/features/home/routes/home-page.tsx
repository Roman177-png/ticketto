import { motion, useReducedMotion } from "framer-motion";
import { Link } from "react-router-dom";

import { Button } from "@/components/ui/button";

export function HomePage() {
  const prefersReducedMotion = useReducedMotion();
  const fadeUp = prefersReducedMotion
    ? {}
    : {
        initial: { opacity: 0, y: 16 },
        animate: { opacity: 1, y: 0 },
      };

  return (
    <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-24">
      <div className="grid gap-12 lg:grid-cols-[1.3fr_1fr] lg:items-end">
        <motion.div {...fadeUp} transition={{ duration: 0.5 }}>
          <p className="mb-4 text-xs font-semibold uppercase tracking-[0.2em] text-primary">
            Reserved seating, sold right
          </p>
          <h1 className="text-balance font-display text-5xl font-bold leading-[0.95] sm:text-6xl lg:text-7xl">
            Every seat
            <br />
            has a number.
            <br />
            <span className="text-primary">Every ticket</span> is real.
          </h1>
          <p className="mt-6 max-w-md text-base text-muted-foreground">
            Ticketo runs the seat map, the hold timer and the checkout for events that sell
            numbered seats and general admission alike &mdash; no overselling, no guesswork.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-4">
            <Button asChild size="lg">
              <Link to="/events">Browse events</Link>
            </Button>
            <Button asChild size="lg" variant="outline">
              <Link to="/register">Create an account</Link>
            </Button>
          </div>
        </motion.div>

        <motion.div
          {...fadeUp}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="relative mx-auto w-full max-w-xs rotate-2 rounded-md border-2 border-foreground bg-card p-5 shadow-raised"
        >
          <div className="flex items-start justify-between">
            <div>
              <p className="font-display text-lg font-semibold">Night Market Sessions</p>
              <p className="text-xs text-muted-foreground">Sat, 19:00 &middot; Hall A</p>
            </div>
            <span className="font-display text-2xl font-bold text-primary">#042</span>
          </div>
          <div className="ticket-perforation my-5" />
          <div className="flex items-center justify-between text-xs">
            <span className="uppercase tracking-wider text-muted-foreground">Seat</span>
            <span className="font-display text-lg font-semibold">Row C &middot; 14</span>
          </div>
          <div className="mt-1 flex items-center justify-between text-xs">
            <span className="uppercase tracking-wider text-muted-foreground">Admit</span>
            <span className="font-semibold">One</span>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
