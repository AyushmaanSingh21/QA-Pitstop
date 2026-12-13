# Product

<!-- impeccable:product-schema 1 -->

## Platform

web (also shipped inside a sandboxed Electron shell for Windows)

## Users

Developers checking a website running on their own machine before they deploy it. They want real defects with evidence, and they want to watch a crew do the work rather than read a log.

## Product Purpose

PitStop QA is a local-first QA workshop. You bring a localhost site into the bay, approve a test plan, and watch pixel-art mechanics run real Playwright checks. Each failure is independently replayed before it becomes a finding. The run ends with evidence, a report, a portable reproduction and a retest.

## Positioning

The garage is the interface. Every animation on the floor comes from a recorded event. Findings are confirmed in a fresh browser context before they are reported, and the app never certifies a site as bug-free.

## Capabilities and Constraints

- Crew: Crew Chief (stored role ID `foreman`), plus Wrench (functional), Polish (visual and accessibility), Scout (journeys) and Locksmith (security, wearing the pack's Shield portrait). Turbo, Inspector, Circuit and Replay are planned and must be labelled planned.
- Two playgrounds, Classic Garage and Grand Prix Pit Lane, run the same inspections.
- The recorded sample is labelled as a sample. Live runs require authorization per job.
- Hosted planning is optional and off by default. Deterministic mode makes no model requests.

## Brand Commitments

- Munder Difflin's desktop UI is the reference for the level of finish: a calm paper shell around a framed pixel world, a crew roster with presence, modal-card onboarding and a docked worker inspector. Borrow those relationships, not its assets.
- Use the supplied asset pack (`public/assets/assets`). Painted rooms sit over Tiled walk grids, helmeted mechanics walk the floor, and human portraits appear in avatars and cards.
- Palette direction chosen by the owner: white with racing-red accents (changed from warm cream and amber on 13 December 2026).

## Evidence on Hand

Seeded storefront, booking, task-board, account, dashboard, chat and cart fixtures, with benchmark results in PROGRESS.md. There are no customer testimonials or usage figures; do not invent them.

## Product Principles

1. Animation follows evidence; it never leads it.
2. Uncertainty is shown as blocked or inconclusive, never as a pass.
3. The floor stays usable while you investigate.
4. Local by default; anything sent to a hosted model is disclosed.
