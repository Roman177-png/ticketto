import { Link } from "react-router-dom";
import type { ReactNode } from "react";

export function AuthLayout({
  eyebrow,
  title,
  subtitle,
  children,
  footer,
}: {
  eyebrow: string;
  title: string;
  subtitle: string;
  children: ReactNode;
  footer: ReactNode;
}) {
  return (
    <div className="grid min-h-svh lg:grid-cols-2">
      <div className="hidden flex-col justify-between bg-foreground p-10 text-background lg:flex">
        <Link to="/" className="font-display text-2xl font-bold">
          Ticketo<span className="text-primary">.</span>
        </Link>
        <div>
          <p className="font-display text-4xl font-bold leading-tight xl:text-5xl">
            Reserved seats.
            <br />
            Real tickets.
            <br />
            <span className="text-primary">No surprises.</span>
          </p>
        </div>
        <p className="text-xs uppercase tracking-wider text-background/60">
          Ticketo &middot; admit one
        </p>
      </div>

      <div className="flex flex-col justify-center px-6 py-16 sm:px-12 lg:px-16">
        <div className="mx-auto w-full max-w-sm">
          <p className="mb-2 text-xs font-semibold uppercase tracking-[0.2em] text-primary">
            {eyebrow}
          </p>
          <h1 className="font-display text-3xl font-bold">{title}</h1>
          <p className="mt-2 text-sm text-muted-foreground">{subtitle}</p>
          <div className="mt-8">{children}</div>
          <p className="mt-6 text-center text-sm text-muted-foreground">{footer}</p>
        </div>
      </div>
    </div>
  );
}
