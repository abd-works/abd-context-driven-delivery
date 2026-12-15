# Session robot instructions

What the robots of this session's run follow.

## Goal and scope

- Build the guidance panel's first increment, the stories in `.sessions/main/brief-guidance-panel-increment-1.md`, in `C:\dev\abd-cdd-graph-ui` on branch `graph-ui`. Where that brief and a card differ, follow the card, because it holds the person's later decisions.
- One master app in `space/guidance_panel/app` shows every UI as a panel, each in its own folder, with shared code in a folder no UI owns and no iframes (the person, 2026-12-14).
- Follow the `cdd_architecture` and `performance` overlays. Every choice goes one way: view, generated client, MCP tool, one Python operation, `session.json`.

## Visual review after every story card

The person asked on 2026-12-15 for a visual review after every card, so they judge what they can see and not a description of it.

- Walk the card's scenarios in the running app with `e2e-review.walk`, with a screenshot for each Given, When and Then, and fix what misses before the person sees it. For a technical story with no scenarios, take a screen of each thing it changed.
- The lead opens the running app in the browser pane on what the card changed, and gives the walk report beside it. A robot hands its report and the address to the lead.
- Do not wait for the review: report the card, then start the next one at once (the person, 2026-12-15: "don't bottleneck on my reviews!"). The [human review] step stays open for the person alone to tick, and the reviews wait for them in one list. Commit each story by itself and keep the page working at each commit, so the person can try any finished story at any time and one they send back can be changed without undoing the next.
- Keep the work as small as the change (the person, 2026-12-15: "why is this so slow, these are small changes"). Make one browser run for each card, at its end, covering all its scenarios, with one browser kept open and no fixed sleeps. Between edits run only the unit tests of the touched files. Fix what stops a scenario from working; name anything that only looks poor for the `graph-ui-fixes` ticket.
- Put a small fix that stops nobody from working, such as a rare fault, on the board's `graph-ui-fixes` ticket instead of a card of its own (the person, 2026-12-15), so the stories come first.

## Name the story in every accept message

The person asked on 2026-12-15 that each accept message be specific about the story they are testing, because "accept card 2" does not tell them what to try or what counts as right.

- Open the message with each story under review, by its exact name and its path on the story map, such as `Interact With Generated Content Using Guidance Panel › Arrange Panes › Show KG App As Pane`.
- Under each story, list the scenarios to test by name. For each, say what to do (where to click, on which screen and address), what they should see, and which screenshot shows it.
- Say which scenarios of the story are not in this review, and which card finishes them.
- A card with no story of its own, such as a merge, asks the person to test nothing (the person, 2026-12-15: "i'm not testing this, I need the first story before I test"). The lead checks it, reports the result in a line or two, and goes on to the next story.
- End with one question that names the stories, such as "Do you accept Show KG App As Pane and Show Guidance Panel Across The Top?", never only the card's number. Ask anything else, such as starting the next card, only as what follows from the yes.
- A robot writes this list in its report; the lead tries each line in the running app before sending it.
