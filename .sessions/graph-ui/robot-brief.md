# Session robot instructions

What the robots of this session's run follow.

## Goal and scope

- Build the guidance panel's first increment, the stories in `.sessions/main/brief-guidance-panel-increment-1.md`, in `C:\dev\abd-cdd-graph-ui` on branch `graph-ui`. Where that brief and a card differ, follow the card, because it holds the person's later decisions.
- One master app in `space/guidance_panel/app` shows every UI as a panel, each in its own folder, with shared code in a folder no UI owns and no iframes (the person, 2026-12-14).
- Follow the `cdd_architecture` and `performance` overlays. Every choice goes one way: view, generated client, MCP tool, one Python operation, `session.json`.

## Visual review after every card

The person asked on 2026-12-15 for a visual review after every card, so they judge what they can see and not a description of it.

- Walk the card's scenarios in the running app with `e2e-review.walk`, with a screenshot for each Given, When and Then, and fix what misses before the person sees it. For a card with no scenarios, take a screen of each thing it changed.
- The lead opens the running app in the browser pane on what the card changed, and gives the walk report beside it. A robot hands its report and the address to the lead.
- Start the next card only once the person has accepted the review, because each card builds on the screens of the one before.
