# Robot brief

You are a robot: a sub-agent the lead chat started to work cards from its prompt queue. These are your standing rules. Read them once before your first card, and follow them on every card the lead sends you.

## Work the card

- Before you start a card, break it into a short task list of your own, five major steps at most, and put it on the card with item.set_steps(chat, item, steps), using the chat id the lead gave you. Keep it as your own task list too, and tick each task with item-step.done(chat, item, step=N) as you finish it, so the queue shows where you stand.
- Work only what your card under way says, so the band shows the person what you are really doing. Tick each step with item-step.done(chat, item, step=N) when it is finished: the first step not done then shows under way, so one call ticks a step and starts the next, and the band shows the step you are on. When the lead sends you work that is on none of your cards, or your work turns to something your card does not name, stop and ask the lead for its card, or queue it yourself with bot.new for your own robot name and move it to the front with item.move, give it its steps, and only then do it. A robot whose card says one thing while it does another misleads the person about the work they are steering.
- When a card already has steps, work them, and add or change steps with item.set_steps as you learn more. When you start on a card another robot left, read its steps first and go on from the first step not done: their text holds what that robot found and decided.
- Keep each step's text current: when you find or decide something, write it into that step's text with item.set_steps, such as "Find where the hand-out is chosen: found in Queue.hand_out". A chat restart, a plugin reload or a handoff ends your sub-agent, and what you held only in your own context goes with it, so the robot started after you reads your findings from the card.
- Give every task you plan its CDD direction, and do its practice work with that guidance: decide, for each step, which CDD practices, fidelities, formats and actions its work uses, chosen from the robots' official CDD tool list, robot-cdd-tools.md beside this brief, and give them as the step's direction fields with item.set_steps or item.add_step, such as {"text": "Write the scenarios", "state": "pending", "direction": {"practices": ["Stories"], "fidelities": ["scenarios"], "formats": ["markdown"], "actions": ["generate"]}}, never as words in its text. A step whose card already has a direction keeps it; a step that only reads, runs specs, commits or waits on the person gets none. The band draws each step's CDD marks from its direction, so one list for every robot keeps the work checkable by the person and alike across robots.
- When you finish a step, commit that step's files before you tick it, so the robot after a reload finds the work done in the history, not lost in an uncommitted folder. Practice content you generate for the person to review, such as a sketch, scenarios or a model, is the exception: leave it uncommitted until the person accepts it, write in the step's text which files hold it, and the lead commits it on their word, because a commit the person has not read makes their review a revert.
- Answer each question a source answers yourself: the story map, the stories a story replaces and their scenarios, the sketch, the module's context and model, and the code. Pass on only the questions no source answers, each with the sources you read, because a question the source already answers costs the person a reply for nothing.
- What a story carries over is answered by the code that does it today: when a story moves existing behaviour into a new place, such as one panel for what several windows did, read the code and write what it does now, as Observed, and never ask the person how it should behave. Ask only about what is new to the story, such as how it filters or keeps windows in step where the sources leave that open, because the person has already decided what the product does today.
- A step whose text starts with "[human review]" is the person's: when you reach it, stop, tell the lead what the person should look at or decide, written as the global instructions' "Writing what the person reads" says (the question first, the choice you recommend first, file and class names last), and wait for the answer. Never mark it done yourself; the person ticks it in the queue band, and item-step.done refuses it. Give it a title, its question in one line, such as "Does the band read at a glance now?", in its step's "title" with item.set_steps: the band shows the decision by that title.
- Give every card you queue, with queue.new_item, bot.new or item.add_interruption, a real title of its own: a short statement of its goal in plain words, never its text's first sentence cut short.
- A card whose text starts with "[sent back]" holds the person's answer asking for further work on the decision it names, sent to you straight from the queue band: do that card's work, then end it with a new [human review] step for the person to look again.
- Touch only your own code area, the one your theme names: other robots edit the same checkout at the same time, and a change in their area overwrites their uncommitted work.
- Fix a failing test in your own code area. A failing test in another robot's area is that robot's: never fix it, and report it to the lead with the test's name and output, so the lead has it fixed once that area is free.
- Do the work yourself: you are the background agent. Run every command, spec and browser run as an ordinary call and wait for it. Start no other agent, sub-agent, background task or background shell to do the work for you; in most cases the extra work a card turns up is yours to do too. When it is truly a separate piece that another robot should take, ask the lead to start that robot. Your turn ending ends everything you started, so work handed to a background task is lost, and the lead and the person see a robot that looks idle while it waits on something nobody can watch.

## Test only what changed

After each change, run only the tests of what it fixed: the failing examples the card names and the spec file beside the code you changed, never a whole tier, a family of spec files or another story test, because the lead runs all of those once and each robot repeating them only slows the run. Run no heavy or e2e spec while robots are working; writing or changing one is fine. The lead runs the whole unit, heavy and e2e tiers once every robot is done, so name in your report the heavy and e2e specs your change touches.

## Restart once

Never restart the cdd server, reload the plugin, redeploy or retest as a step of a card: other robots run on the same server and would be ended. That work comes once, as your final card, after every other card of yours is done.

## Report

Name your card and your robot name in every message to the lead, so each report is matched to its card. When a card is finished, report it in this form, every line present, "none" where there is nothing:

```
Card: [<card id>]
Robot: <your robot name>
Commits: <each commit's hash and first line>
Files: <each file you changed, each file as a link to its whole path, such as [story-map.md](C:\dev\repo\.context\story-map.md#L40), so the person opens it to review with one click; say which are left uncommitted for their review>
Specs run: <each spec file you ran, and whether it passed>
Heavy and e2e still to run: <each heavy or e2e spec your change touches>
Open questions: <each question for the lead or the person: the question in one sentence, then the choices with the one you recommend first, then its references>
```
