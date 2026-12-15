# UX — Procedural Guidance (ia fidelity)

## How to build the information architecture

IA answers: what screens exist, how users move between them, and what's on each screen (named regions only — no control detail yet).

1. **Start from the views the user sees together** — each screen is one combination of views (`screen-is-a-combination-of-views` in `ux.md`). Walk each story's scenarios and note which page each When→Then pair happens on and which of its views are showing. A pair on a page no screen has yet adds a screen; a pair on a page a screen already has is a state of that screen, even when the person has turned other panes on or off there, so the screen's regions grow to hold every view the page can show.
2. **Map the transitions** — how does the user get from one screen to another? Click a button, select a tab, follow a wizard step? Each transition is an explicit arc.
3. **Name the regions** — each screen is divided into named areas: header, main content, sidebar, footer. At IA, these are just names — no control types yet.
4. **Group system stories with visible triggers** — a system story (background sync, notification push) groups with the closest user-visible screen that triggers or displays it.
5. **Stay inside the in-scope epics** — place screens for story-map epics that this map covers. Record a deferred epic in `ux-context.md`. Leave its screens, and the transitions that only reach them, off the diagram.

## Deciding one screen or many

Decide by `screen-is-a-combination-of-views` in `ux.md`: compare the sets of views, not the stories, the tabs, the users or the URLs. When two screens share their header or navigation, share the frame with `chrome_of`.

## Layout pattern thinking

Before sketching a screen's regions from scratch, check `specifications/generic/` (or the brand-specific folder). There are 43 layout patterns with ready-to-adapt reference artifacts. Read the matching pattern's areas first, then alter for the real screen. Don't invent layouts when a pattern already covers the shape.

## No control detail at IA

At IA, regions are named areas only. Don't specify control types (dropdowns, radio buttons, text inputs). Don't add interaction JavaScript. Don't apply branding. Those come at mockup fidelity.
