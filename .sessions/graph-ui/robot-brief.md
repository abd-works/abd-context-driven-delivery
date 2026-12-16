# Session robot instructions

What the robots of this session's run follow.

## Goal and scope

- Build the guidance panel's first increment, the stories in `.sessions/main/brief-guidance-panel-increment-1.md`, in `C:\dev\abd-cdd-graph-ui` on branch `graph-ui`. Where that brief and a card differ, follow the card, because it holds the person's later decisions.
- One master app in `space/guidance_panel/app` shows every UI as a panel, each in its own folder, with shared code in a folder no UI owns and no iframes (the person, 2026-12-14).
- Reproduce and check every fault the person reports on the page they use, `localhost:5273` on this repository, not only on the sample. On 2026-12-15 a robot passed the callouts on the sample and said the real story map had no links; the person's screenshot showed a link on the real story map with no callout ("where the F are the callouts").
- Follow the `cdd_architecture` and `performance` overlays. Every choice goes one way: view, generated client, MCP tool, one Python operation, `session.json`.

## Visual review after every story card

The person asked on 2026-12-15 for a visual review after every card, so they judge what they can see and not a description of it.

- Browser walks the story's scenarios in the running app, with a screenshot for each step. For a technical story with no scenarios, it takes a screen of each thing the card changed.
- The lead gives the person the address and what to try as soon as the card's unit tests pass, and says the browser check is still to come. A robot hands its report to the lead.
- Do not wait for the review: report the card, then start the next one at once (the person, 2026-12-15: "don't bottleneck on my reviews!"). The [human review] step stays open for the person alone to tick, and the reviews wait for them in one list. Commit each story by itself and keep the page working at each commit, so the person can try any finished story at any time and one they send back can be changed without undoing the next.
- Keep the work as small as the change (the person, 2026-12-15: "why is this so slow, these are small changes"). A building robot finishes a card when the unit tests of the files it touched pass, commits, reports and starts its next card. It makes no browser run. Fix what stops a scenario from working; name anything that only looks poor for the `graph-ui-fixes` ticket.
- The robot Browser alone checks stories in a browser, from its own cards, one for each finished story (the person, 2026-12-15: "put the browser check on an independent bot, and queue them up"). It changes no product code. The lead puts each fault it finds on a card of the robot that built the story.
- Put a small fix that stops nobody from working, such as a rare fault, on the board's `graph-ui-fixes` ticket instead of a card of its own (the person, 2026-12-15), so the stories come first.

## Name the story in every accept message

The person asked on 2026-12-15 that each accept message be specific about the story they are testing, because "accept card 2" does not tell them what to try or what counts as right.

- Open the message with each story under review, by its exact name and its path on the story map, such as `Interact With Generated Content Using Guidance Panel › Arrange Panes › Show KG App As Pane`.
- Under each story, list the scenarios to test by name. For each, say what to do (where to click, on which screen and address), what they should see, and which screenshot shows it.
- Say which scenarios of the story are not in this review, and which card finishes them.
- A card with no story of its own, such as a merge, asks the person to test nothing (the person, 2026-12-15: "i'm not testing this, I need the first story before I test"). The lead checks it, reports the result in a line or two, and goes on to the next story.
- End with one question that names the stories, such as "Do you accept Show KG App As Pane and Show Guidance Panel Across The Top?", never only the card's number. Ask anything else, such as starting the next card, only as what follows from the yes.
- A robot writes this list in its report; the lead sends it without waiting for the browser check, and says so.

## What to review before each card

The global instructions say to review the stories, the UX and the Clean Engineering models before you work. For the guidance panel they are:

- **Stories:** `.context/story-map.md`, the epic Interact With Generated Content Using Guidance Panel, with its scenarios in `story_tests/interact-with-generated-content-using-guidance-panel/`; `.context/thin-slice.md` says which increment each story is in.
- **UX:** the mockups in `harness/.context/ux/guidance-page/`: `GuidancePanelView.dc.html` for the panel, `PaneView.dc.html` for a pane's title bar, `KnowledgeGraphView.dc.html`, `FileExplorerView.dc.html`, `ContentViewerView.dc.html` and `RightPanelView.dc.html`; and `GuidancePage.dc.html` beside that folder for the whole page.
- **Models:** `space/guidance_panel/.context/guidance-panel-model.md` and `files-app-model.md`, `harness/panes/.context/panes-model.md`, `harness/graph/.context/graph-model.md`.

## Corrections stay on their card

When the person sends work back, or finds something missing or wrong in it, fix it on the card that built it: file their words there with `item.add_interruption` and do it next. Make no new card for it, and fold one the queue band made on its own back into that card. The person, 2026-12-15: "DONT make a new card for every fix you failed to do! add to the existing item and fix it". A card for each fix hides that the first one was not finished.

## Fixes go together, on one card, with one robot

When the person sends several fixes, put them all on one card and give it to one robot, because fixes to one page change the same code and two robots overwrite or wait for each other. Make every fix with a unit test that failed before it, commit each, and go straight to the next. Walk the browser once, when all of them are in, since the browser is the slow part. A second robot works beside it only on something that changes other code and needs no browser, such as slow Python calls (the person, 2026-12-15).

## Stories to test in every report

End every report of finished or fixed work with "Stories to test": each story by its name on the story map, what to do on the page to test it, and whether it is live on the page yet or waits for an install or restart. The person, 2026-12-15: "please list the stories to test ALWAYS do this".
