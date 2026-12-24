# 13. Visual design system

## Status

Accepted

## Context

The frontend used the default shadcn-style look: a violet/blue primary color, Inter for everything,
rounded-xl cards with a soft shadow, and a centered hero pattern. It worked but read as a generic
SaaS template rather than a product with its own identity, which matters for a portfolio piece.

## Decision

Rebuilt the design tokens (`frontend/src/index.css`, Tailwind v4 `@theme`) around a concert-poster /
print-magazine aesthetic instead of a SaaS dashboard aesthetic:

- **Color:** a warm off-white paper background in light mode, deep graphite in dark mode, near-black
  ink text, and exactly one accent color (a burnt orange, `oklch(0.62 0.19 41)`) used everywhere instead
  of a two-tone purple/blue gradient scheme. No gradients, no glassmorphism.
- **Type:** Fraunces (a high-contrast serif with a variable optical-size axis) for display headings,
  Archivo for UI text. Headings are set large and bold with tight leading; the previous Inter/Space
  Grotesk pairing is gone project-wide.
- **Shape:** radius tokens dropped from ~0.75rem to 0.25rem, borders are 2px on primary interactive
  surfaces (buttons, cards that need emphasis, inputs on focus) instead of 1px with a soft shadow, to
  read as print/ticket stock rather than a floating app panel.
- **Motifs:** a reusable `.ticket-perforation` CSS utility (dashed rule with punched circles) and small
  "ticket stub" treatments (date block, seat/row labels) on the home hero and event cards, instead of
  photography the project has no data for yet (`PublicEventList`/`PublicEventDetail` carry no image
  field — adding one is out of scope here, since this pass changes no API/model).
- **Layout:** the auth screens (`/login`, `/register`) were pulled out of `PublicLayout` into their own
  top-level routes so they can run a full-bleed split layout (dark brand panel + form) instead of a
  centered card inside the public site chrome.

The organizer panel and venue editor keep the same tokens but intentionally stay closer to their
existing "tool" layout (sidebar, dense tables) rather than adopting the poster treatment, since they
are a working surface for organizers, not a storefront.

## Consequences

- Every screen that used `bg-primary`, `font-display`, `rounded-*`, `shadow-soft/raised` or the shared
  `Button`/`Card`/`Input`/`Badge`/`Dialog` primitives picked up the new look without per-page changes;
  only screens with layout assumptions that no longer fit (home hero, event card, auth pages) needed a
  direct rewrite.
- `Button`'s `asChild` path had a latent bug (it always rendered two children — the loading icon slot
  plus `children` — even when not loading), which crashes Radix's `Slot` as soon as `asChild` is used
  with router `Link`s. Fixed as part of this pass since the new hero relies on `Button asChild`.
- No backend or API changes. No new business logic.
