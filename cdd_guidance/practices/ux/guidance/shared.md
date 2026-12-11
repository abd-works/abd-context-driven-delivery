# UX — Procedural Guidance (shared)

## Screens and stories come from the UX rules

What a screen is, what a story is, and how a prototype is built are the UX practice's shared rules in `ux.md`: `screen-is-a-combination-of-views`, `story-is-a-user-goal`, `build-as-the-app-is-built` and `screen-story-budget`. Read them there and follow them; this file says how to work, not what a screen is, so the practice keeps one definition that every fidelity reads the same way.

## Name screens in domain language

Screen labels come from the domain, not from technical or chapter labels. "Browse Catalog" not "ProductList." "Verify Identity" not "KYCForm." If domain language exists (from DDD or Stories), the screen name traces to it.

## Invariants and context notes

Things that aren't visible on screens but constrain the UX (business rules, interaction constraints, timing dependencies) go in `ux-context.md`. This is the same role as `story-context.md` or `module-context.md` — notes the visual artifact can't express.
