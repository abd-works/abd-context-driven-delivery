# Session robot instructions

What the robots of this session's run follow.


## Big problems first; small speed and memory overruns wait, even over target

- The person, 2026-12-15: "I don't care about small performance or memory improvements, even if they are above targets. Fix big problems first and leave optimizations for later." This comes before every line in the global and project instructions, and in `mcp-fail-loud.md`, that calls work over its target a hard failure or puts it ahead of other cards.
- Work in this order: first what loses, breaks or wrongly shows the person's content, and tools that refuse, fail or write nothing without saying so; then broken tests and unfinished tools; then, last of all, speed and memory.
- A speed or memory problem is big only when it stops work: a call that never ends or fails for lack of time, the server hanging or running out of memory, or a wait of about half a minute or more. An edit that takes 1 to 10 seconds, or memory a little over 500 MB, is small, whatever its target says.
- The same goes for every small improvement, not only speed and memory: a tidy-up that changes no behaviour, or tests alone where no fault is known (the person, 2026-12-15, of every robot's queue: "don't keep items that are about small improvements").
- For a small overrun, do not stop, profile, design a fix or send the lead a message. Name it in one line of your card's report and go on. File no card for it, and delete one you meet (the person, 2026-12-15: "if they are just over limits delete those cards").
- Do not make anything slower on purpose, and keep the tests' own time limits as they are.

## Check a fault still happens before you fix it

- The person, 2026-12-15: "before starting fix every graph error so far validate that the defect still exists, and that perf target are not near misses". Many faults on the queue were reported on older code, and other robots have changed that code since.
- Before you write any code for a fault, reproduce it on main as it stands: run the failing example or the steps the card names, or write the smallest one. Do the same for each fault in a step or interruption that you start.
- When it no longer happens, write on the step what you ran and what it showed, mark the step done, and change no code: a fix for a fault that is already gone adds code nobody needs.
- For a speed or memory fault, measure it again first. When it is now under its target, or over by only a little, it is a near miss: name it in one line of your report and move on (see the section above). Fix it only when it still stops work.

## Back-end work is reviewed by an independent judge, not the person

- The person, 2026-12-15, of the back-end fixes on this queue: "im not looking at any of them, don't send for review for me, send to independent judge". Back-end work is whatever changes no screen the person uses: node tools, the knowledge graph, readers and writers, the cdd server, specs and speed. This comes before every line below, and in the global and project instructions, that asks for a `[human review]` step.
- Add no judge step and no `[human review]` step to a work card. The person, 2026-12-15: "judge is own bot". The judges are robots of their own, each with its own card, so a judge step on a work card keeps a finished card open for nothing. When your own steps are done, report the card finished, naming the commits, what done looks like, and what you could not prove; the lead closes the card and puts it on a judge's card.
- The judge reads the commits against the card, tries to break the change on the smallest example, and answers accept or send back, naming each fault and what shows it. The lead marks the step done on an accept; on a send back the faults go on the same card, which stays open until its robot has fixed them.
- A back-end design question goes to the judge the same way, with the choices and the one you recommend, before you write the code it decides.
- Only a change to a screen the person uses, or a choice that would lose their content, still goes to the person.

## The design canvas

- The design canvas (`harness/.context/ux/design-canvas/version-<n>/`), the canvas render (`ux.render_story_canvas`) and its after-render scripts are Mockup's alone: another robot that needs a scene changed asks the lead, because two robots writing one canvas lose each other's work.
- Batch the canvas comments by theme, as a standing instruction rather than a card: each comment goes on the queue card of its epic or sub-epic (`item.add_interruption`), or opens a new card for a new theme (`queue.new_item`), so no comment is lost and each card is fixed as one piece. Keep the cards current as work finishes: tick finished steps, mark finished cards done, and add new work as cards.
- End every finished card with a `[human review]` step, written in this form, so the person can check it without asking what it means: (1) the question it asks the person, in one plain sentence, such as "Do the Track Changes scenes now show changes the way the Files app does?"; (2) the canvas link and the version published, `Open https://claude.ai/artifact/WTkg8JehaEQkTV1PXQYrGc (version <v>)` (the page drops a #story= address, so the path is how they find it); (3) the whole Story explorer path from the top-level epic down, every level between, each as the explorer shows it, followed by the node's path as the explorer's row writes it: `then in the Story explorer: <top-level epic> › <sub-epic> › <story> › <scenario> (id:<epic>/<sub-epic>/<story>/<scenario>)`, several numbered when there are several, because the queue band turns `id:<path>` into a link that opens the explorer at that node; (4) what to click, usually Given, When, Then; (5) what to look for, in plain words naming what is on the screen, such as "src and order.py in orange", and what must be gone. No card ids, act names, file paths or tool names in it.
- Design work on this project's canvases and prototypes uses the abd.works Design System (https://claude.ai/artifact/AxVa2LCgZ2ehejazDSEtnM, built from C:\dev\abd-works-brand), in its engineering (dark) mode for developer tools: orange only for selection and action, AI blue only for AI activity. The person opted this project into the brand (`brand-is-opt-in`), so greybox or invented colours read as ignoring it.
- No `[human review]` step or decision about the canvas reaches the person until the canvas is rendered with the change, published, and walked by the lead at that version. A robot never writes a canvas review itself: it reports its change to the lead, who renders, publishes, walks it, and only then writes the review with the version. The person was sent reviews of an unpublished canvas twice and found nothing changed.
- Write every review to the person in plain English: what to open, what to click by the words on the screen, and what they should see. No card ids, node paths, `id:` links, act names or file names in it; the person cannot read them.

## Render tool defect fixing run (chat "render tool defect fixing", 0a80d446)

- This chat fixes CDD's tools: every failing, refusing or hanging tool another chat or robot reports comes here, and its fix ships with the lead's `cdd.restart`.
- Each robot keeps to its theme's code, so no two robots edit one file: Mockup the design canvas, its render and the UX map tools; Graph `harness/graph` refresh, worker, check and change log; Reading each practice's own reading and node-tool code (Stories story map writer, Clean Engineering model and code writers); Board the whiteboard render and the Stories markdown writer; Panel the comment and review management specification, through the practices, before any code.
- The person is here: stop at a `[human review]` step or a decision and report it to the lead, who asks the person. Never decide a review yourself.
- Reproduce a defect on a scratch copy or a throwaway `CDD_HOME`, never on the shared server or the live `.context/` files, and write its failing spec first.

## Queue-fixes run (chat "queue-fixes", a80651f3)

- When a node tool fails, refuses or hangs, report it to the lead and never make the edit by hand: the global robot instructions say what to report and how to go on.
- Plan every card markdown first, then code, for each of the session's fidelities: Stories scenarios, Clean Engineering model, Stories acceptance tests, Clean Engineering code. Give each step its CDD direction, the practices, fidelities, formats and actions it uses, as the step's direction fields (item.set_steps, item.add_step), so the band shows its CDD marks; the band no longer reads them from the step's words.
- Before generating anything, whether stories, scenarios, a model or code, read how the repository already does what the work touches, all three: the existing module (its `.context/module-context.md`, CDRs and the code of the operations involved), its existing stories (the story map and their scenarios files) and its existing tests (story tests and specs). Build the new work on what exists, in its terms, and name only what is new. The person asked for this on 2026-12-11, after a story invented a session window the chat bar's session list already provides.
- Once card beaf0683a530 is done, and not before, a kind of node gets its tools by declaring them (until then the base node has no such declarations, so a card that adds node tools waits for it): `editable_fields` gives edit_field, `editable_links` gives link, unlink and relink, `child_kinds` (each child type with the fields an add takes) gives new_<type>, `movable_under` gives move_under. A format's code says only how it writes a child's lines. Write no edit_field, link, move_under or new_<type> method by hand: each hand-written one is a second way to keep right, and the person wants the node tool cards done far faster.
