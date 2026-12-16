# Granular practices for Context Driven Delivery

**Status:** draft for review, 2026-12-15.

The four Context Driven Delivery practices in [cdd-approach.md](cdd-approach.md) say what we believe. The rules under `cdd_guidance/practices/` say what one artifact must look like. This document fills the level between them: what a person or a robot does, day to day, to live up to a practice. Each one was learned here, usually by getting it wrong first.

Every practice below has the same parts:

- **Do:** the steps.
- **Why:** what goes wrong without it.
- **Learned from:** what happened in this repository.
- **Working when:** how you can tell.
- **Connects to:** the rules it builds on and, where there is one, matching Agile by Design (ABD) material.

## How they fit together

| Higher-level practice | Granular practices |
|---|---|
| **Product Engineering** | 1. Read what exists first · 2. Agree the purpose before the shape · 3. Plan behaviour, not build work · 4. Keep each fact with its owner · 5. Replace the old way completely · 6. Prove the real thing before you fake it |
| **Iterate and Learn** | 7. Cut work to what a person can judge · 8. Look at it before you hand it over · 9. Change only what was asked · 10. Rank work by harm to people · 11. Fix causes, not symptoms · 12. Correct the source, not only the output |
| **Code Is Context** | 13. Connect by identity, never by matching words · 14. Change every copy through one route · 15. Separate lasting facts from today's status · 16. Record the choice and what you rejected |
| **Context Storming** | 17. One word, one meaning · 18. Draw each view for one question · 19. Ask only what the sources cannot answer |
| **Lead Robots As One Team** (proposed) | 20. Divide work by area · 21. Brief with everything needed · 22. Keep work visible and check it is alive · 23. Protect shared work · 24. Spend time on the work, not the wait |

**Lead Robots As One Team** is a proposed fifth practice. None of the four covers several robots working at once, and that is where many of the costliest recent lessons came from.

ABD's own framing explains why this level matters: speed is governed by **coordination cost** and **cognitive load**, not by how fast code is written. Practices 1 to 6 and 13 to 19 lower the cognitive load. Practices 7 to 12 and 20 to 24 lower the cost of coordinating.

---

## Product Engineering

### 1. Read what exists first

**Do:** Before generating anything, read three things about the area: the module (its context, decisions and code), its stories and scenarios, and its tests. Describe the new work as a use of what is there, and name only what is truly new.

**Why:** AI fills a gap in its context with a plausible invention. The invention looks finished, so it gets reviewed for style when it should be rejected for substance.

**Learned from:**
- A story was written around an invented "session window", without reading how sessions and branches already worked (2026-12-11).
- Install stories were named from a conversation, although the code and the story map already named those behaviours (2026-12-06).

**Working when:** the proposal names the existing parts it uses, and its list of new things is short.

**Connects to:** `read-all-source-context-in-full` (Stories, DDD), `do-not-invent-parallel-object-models` (Clean Engineering). Those rules judge the result; this practice sets the order of work.

### 2. Agree the purpose before the shape

**Do:**
1. Ask what the work is meant to achieve, for whom, and what it touches.
2. Say it back in plain English and wait for a yes.
3. Draw a shell with names only.
4. Ask three or four questions about one theme, write in the answers, and have it reviewed before the next theme.

**Why:** A detailed first draft moves the discussion to details before anyone has agreed the direction. Moving a title is easy; moving a title with scenarios, screens and tests under it is not.

**Learned from:** An increment was written whole, with full descriptions, before any question was asked. The next attempt drew a shell and asked design questions that showed no idea of the purpose (both 2026-12-05). The Sketch and Iterate actions now ask scoping questions first.

**Working when:** the person can correct the direction in one sentence, before anything needs rewriting.

**Connects to:** the Sketch and Iterate actions; ABD's *Co-Creation* value.

### 3. Plan behaviour, not build work

**Do:** Put on the story map only what someone can do with the product and what it does in return. Keep refactoring, analysis and setup in a task list beside it. Name the whole behaviour ("Move Ticket") and make its variations scenarios.

**Why:** A map that mixes behaviour with tasks cannot show what the product does or what is missing from it.

**Learned from:** The board's map was rebuilt after stories were named for system steps nobody sees ("Read Board Columns") and for single variations ("Move Ticket To Next Column") (2026-10-31). Refactoring items appeared on a map as sub-epics (2026-12-05).

**Working when:** someone outside the team can read the map aloud as a description of the product.

**Connects to:** `behaviours-not-build-tasks` and `verb-noun-format` (Stories).

### 4. Keep each fact with its owner

**Do:** Before adding a field, find the object that already holds that fact and ask it. When a caller has to gather several values to make a call, move the operation to the object that holds them. Shape each screen to match the objects it shows.

**Why:** A copied fact is right on the day it is copied. After that, each copy changes separately and every reader must know which one to trust.

**Learned from:** The `Ticket` class grew to about 57 members by copying what its session, progress and board already knew. The model was then redrawn from that code, so the drawing recorded the problem as if it were the design (2026-11-05).

**Working when:** changing one fact means changing one place.

**Connects to:** `do-not-invent-parallel-object-models`; the views rules in `cdd_architecture`.

### 5. Replace the old way completely

**Do:** When a new approach works, delete the old one in the same change, along with its callers, its tests and its name. If something still needs the old one, change that too.

**Why:** A fallback keeps two meanings alive. Robots read whatever is in the repository, so old code left in place teaches them the old way.

**Learned from:** Path identities were first built as "find by path, else by the old mark while files still carry marks". The person rejected it: a refactor must remove fallbacks (2026-12-07).

**Working when:** searching for the old name finds nothing.

**Connects to:** `no-legacy-api-after-refactor` (the coding rules).

### 6. Prove the real thing before you fake it

**Do:** The first time work crosses a boundary, such as a new process, service or screen:
1. Run it for real, from end to end, including how it fails.
2. Have the person see it work.
3. Capture that run in a test.
4. Only then write fast tests with stand-ins.

In a known area, write the failing test first.

**Why:** A stand-in repeats what its author assumed. If nobody has seen the real boundary work, the tests prove the assumption and pass.

**Learned from:** The server lanes were coded first and tested second, and every test passed on its first run. That proved nothing, and the work was redone against the real servers (2026-11-16).

**Working when:** for every stand-in, you can point to the real run it copies.

**Connects to:** `flow-chosen-before-code` and `stubbed-boundary-has-heavy-coverage` (TDD).

---

## Iterate and Learn

### 7. Cut work to what a person can judge

**Do:** Size each increment so one person can look at it, understand it and say yes or no in one sitting. Show a change to existing behaviour as a small map of its own: what is there now, and what will replace it. Put small fixes together in one increment.

**Why:** AI produces more than people can review. Work nobody can take in gets waved through, and the review stops protecting anything.

**Learned from:** One change was drawn as 11 lanes about 77,000 pixels wide, which nobody could read (2026-12-05). Giving each small ticket its own increment buried the important ones (2026-11-23).

**Working when:** reviews end in a decision, not in "I'll look at it later".

**Connects to:** ABD's *Focus* value, small increments taken to completion, and its Kanban training on limiting work in progress.

### 8. Look at it before you hand it over

**Do:** Open the real output: the running screen, the published board, the rendered drawing. Walk each Given, When and Then that you are asking someone to check. Fix what you find, then ask for the review.

**Why:** "The command succeeded" and "the result is right" are different claims. Each gap a reviewer finds that anyone would have seen costs their time and their trust.

**Learned from:** Reviews were sent for a canvas that had never been republished (2026-12-10). A drawing was replaced by one with every story in a single line and empty epics, because nobody opened it first (2026-11-23).

**Working when:** reviewers spend their time on judgement, not on finding obvious faults.

**Connects to:** `state-is-the-screen-not-the-steps` (UX). ABD's AI transformation principle *Champion humanity and learning* asks people to validate, improve and override, which needs something worth judging.

### 9. Change only what was asked

**Do:** Name the part you will change and leave the rest as it was. Copy the look of the nearest existing part before inventing one. When the same thing is corrected twice, stop guessing: show the result running before you call it done.

**Why:** An unrequested change costs twice: the person has to notice it, then ask for it to be undone.

**Learned from:** Asked to reword an empty queue, the robot also removed its key labels. Asked to make the queue look like a stack, it changed the closed view, which nobody had mentioned. One small pointer took several corrections, and ended as a copy of the buttons already on the other side (2026-11-16 and 17).

**Working when:** the list of changes matches the request, line for line.

### 10. Rank work by harm to people

**Do:** Choose the next piece of work in this order:
1. Lost or silently wrong work, and anything blocking others.
2. Things broken in common use.
3. Waits of 10 seconds or more in common use.
4. New work, riskiest part first.
5. Everything else, kept in one backlog list.

Before fixing an unusual case, count how often it really occurs.

**Why:** Robots never tire of small improvements. Without a ranking they fill the queue with them and hide what matters.

**Learned from:** Work was rejected, and code built, for a case that turned out to be 1 of 688 tested scenarios (2026-12-15).

**Working when:** you can say in one line why this piece of work comes next.

**Connects to:** the Work Priority rule; ABD's *Prioritization Techniques*, where the Expedite class is kept for work with high and immediate impact.

### 11. Fix causes, not symptoms

**Do:**
1. Gather every known failure in the area.
2. Group them by what goes wrong, not by where it shows.
3. Follow two failures from a group back to where they start.
4. Predict one more failure that cause would produce, and try it.
5. Make one fix, where the cause is.

For slowness, take the cause from a measurement, never from a guess.

**Why:** Fixing failures one at a time leaves the cause in place and makes the code harder to follow with each fix.

**Learned from:** The person named the pattern "whack-a-mole", and the bug-fix strategy now begins with grouping. An image was redrawn twice before anyone checked whether it was showing at all (2026-11-16).

**Working when:** one fix ends several failures, including one you predicted.

**Connects to:** the `bug-fix` strategy; `optimisation-cites-profile` (Performance); ABD's *5 Whys*. The prediction in step 4 adds a check the 5 Whys does not have.

### 12. Correct the source, not only the output

**Do:** When the person corrects something:
1. Fix the output.
2. Log the mistake and the correction beside the work.
3. Find the guidance that produced it, and change that.
4. State the new rule once, with its reason and when it applies. Delete the version it replaces, everywhere.

**Why:** Correcting only the output guarantees the same mistake from the next robot. Keeping both versions of a rule means each robot picks one.

**Learned from:** The rule for when to run slow tests was corrected five times between 3 and 9 December, and several versions stayed in different files at once. One correction went into a file that ships to every project, when it concerned only robots here (2026-12-10).

**Working when:** the same correction is never needed twice.

**Connects to:** the Learning From Corrections rule; ABD's AI curriculum, where rules describe good work, scanners enforce them and correction logs improve them.

---

## Code Is Context

### 13. Connect by identity, never by matching words

**Do:** Give each story, scenario, class and screen one lasting identity, such as its path. Write links between them explicitly, and follow only those links. Put a test in its story's folder, so its place says what it tests.

**Why:** A match on names works until someone rewords a name. Then the connection breaks and nothing reports it.

**Learned from:** A module check matched classes by name and counted a class as public because another module had one with the same name (Clean Engineering decision 0003). Removing all word matching became a release requirement (2026-12-06).

**Working when:** renaming something breaks no connection.

**Connects to:** the Graph Identity rule.

### 14. Change every copy through one route

**Do:** When content exists in several forms, such as a document, a drawing and code, change it through the tool that updates them all. When you fix a fault, fix it in every form that can show it. Ask of each form only what it is meant to hold.

**Why:** A change made in one form leaves the others wrong, and the next reader cannot tell which to believe.

**Learned from:** Rule violations were fixed in the document but left in the drawing and the code (2026-11-04). The opposite mistake came later: plans to add steps and scenarios to drawings that were never meant to hold them (2026-12-14).

**Working when:** any form can be read without checking it against another.

**Connects to:** `node-tools-first` in each implementation fidelity.

### 15. Separate lasting facts from today's status

**Do:** Keep facts that should stay true in `.context/`, and the state of current work in `.sessions/`. Put a rule where the people or robots it governs will read it. When a note and the code disagree about what was built, believe the code, then correct the note.

**Why:** A plan read as a requirement gets built. A status note read as fact hides work that has already been done.

**Learned from:** Two tickets were marked "not started" from their descriptions, when about 100 commits already held their code. They were nearly released untested (2026-12-05).

**Working when:** a newcomer can tell what is true from what is only planned.

**Connects to:** the Locating Context rule; *Context as code, verified by tests* in [principles.md](principles.md).

### 16. Record the choice and what you rejected

**Do:** When a decision would puzzle the next reader, write a short record beside the module: what was decided, why, and which options were rejected and for what reason. When a later decision replaces it, mark the old one as replaced and link the two.

**Why:** Code shows what was chosen, never what was tried. Without the rejected options, the next robot proposes them again.

**Learned from:** The repository holds 55 decision records. One explains why graph builds run apart from the server and rejects the simpler fix by name, so nobody needs to try it again. DDD decision 0002 is marked as replaced by 0004.

**Working when:** "why not just…" is answered by a link.

**Connects to:** ABD's decision record template, which also records context, options and consequences.

---

## Context Storming

### 17. One word, one meaning

**Do:** Use the word the business uses, and use it unchanged in conversation, stories, code, tools and screens. Name a thing after what it is to the person, not the mechanism behind it. Ask before adding a new word.

**Why:** Each extra word for one idea makes every reader translate. AI does not ask which word is right; it builds both.

**Learned from:** Chat bar stories spoke of "tickets" when the person there works in "sessions" (2026-11-04). A ticket action was named after the board it appeared on, so the word changed halfway through a single call.

**Working when:** the same search term finds the story, the code and the screen.

**Connects to:** `ubiquitous-language-everywhere` (DDD); ABD's *Transparency* value, which joins outcomes, maps and code through one shared language.

### 18. Draw each view for one question

**Do:** Decide which question a map, diagram or screen answers, and for whom. Leave out what does not help answer it. Remove any grouping that holds only one thing. Show one screen once, however many places open it.

**Why:** People use a picture to decide something. Each extra box makes the decision harder to see.

**Learned from:** The integrated map had a top-level epic with a single child, wrappers that added nothing, and the same screen drawn again and again (2026-11-06).

**Working when:** you can write the question above the drawing, and the drawing answers it.

**Connects to:** the Context Storming line "the right level of abstraction to support the right level of decision making".

### 19. Ask only what the sources cannot answer

**Do:** Look up how things work today; ask the person only about what should change. Put a decision in this order: the question or verdict in one sentence, what could go wrong and for whom, the choices with your recommendation first, and references last. Once it is answered, record it, act on it and never ask again.

**Why:** People's attention is the scarcest thing in AI delivery. A question the code could have answered spends it on nothing.

**Learned from:** A robot asked about behaviour the code already had, and left out the new behaviour that did need an answer (2026-12-10). Decisions that opened with commit numbers and class names could not be answered without reading the code (2026-12-14).

**Working when:** each question can be answered in a minute by someone who has not opened the code.

---

## Lead Robots As One Team (proposed)

### 20. Divide work by area

**Do:** Give each robot a part of the code that no other robot changes. Give dependent work to one robot, in order. When two areas overlap, use fewer robots. Give decisions to a person, never to a robot.

**Why:** Two robots in one file overwrite each other, and the time spent untangling it is more than the second robot saved.

**Learned from:** Robots sharing a checkout overwrote each other's unfinished changes, and the answer was fewer robots with separate areas (2026-12-09). A robot was started for work that had to wait for another robot's result (2026-11-30).

**Working when:** no robot waits for another, and no file has two owners.

### 21. Brief with everything needed

**Do:** Write each brief for a reader who knows nothing else: the goal, full file paths, the architecture that must be followed, problems already fixed that must not return, and what done looks like. Show a good and a bad example where words could be misread. Have a robot hand over before its memory fills, with its findings written down.

**Why:** A robot cannot miss what it was never told. It fills the gap and carries on with confidence.

**Learned from:** Robots could not find files because only the first of three tasks gave the full path (2026-11-17). Others brought back faults that had already been fixed, because their brief did not mention them (2026-11-07).

**Working when:** the robot's first action is the work, not a search for what was meant.

**Connects to:** ABD's Copilot training: examples work better than explanations, and several specialised agents better than one large one.

### 22. Keep work visible and check it is alive

**Do:** Start every robot from the shared queue, so its work can be seen. Commit and push each finished step. Before saying you are waiting for a robot, check that it is running. If it has stopped, read its unfinished changes and continue from there.

**Why:** A robot that has stopped sends no message. Silence looks exactly like progress.

**Learned from:** A lead waited 30 minutes for a robot that had ended when the chat restarted, and the person was the one who noticed (2026-12-07). Seven robots started outside the queue could not be seen or tracked (2026-12-01).

**Working when:** anyone can see who is doing what, and the latest finished step is already pushed.

### 23. Protect shared work

**Do:** Commit only your own files, by name. Before pushing, bring in the latest changes, run the tests that apply, and read the list of files you are about to send. Never use a command that resets, hides or cleans files that others may be working on. Save anything git does not keep before removing a folder.

**Why:** Robots work fast enough to spread a mistake before anyone sees it, and uncommitted work that is wiped cannot be brought back.

**Learned from:** One commit took in about 100 files that another chat had prepared (2026-12-07). One push removed another robot's whole commit from main (2026-12-15).

**Working when:** every file in a commit belongs to the change its message describes.

### 24. Spend time on the work, not the wait

**Do:** After each change, run only the checks for what changed, in seconds, on the smallest example that shows it. Gather slow checks and run them once, at the end, when the person agrees. Share test data and setup. Always say what has not been run yet.

**Why:** Slow checks repeated by several robots take most of the day, and a check that takes too long stops being run at all.

**Learned from:** Two robots spent about 70% of half an hour on their own timing scripts (2026-12-14).

**Working when:** the proof of a small change takes less time than the change did.

**Connects to:** the Test Timing rule; `slow-test-split-by-tier` (TDD).

---

## Suggested changes to the higher-level practices

| Where | Suggested change | Why |
|---|---|---|
| **cdd-approach.md** | Add a fifth practice, **Lead Robots As One Team** | Practices 20 to 24 have no home in the current four |
| **Iterate and Learn** | Add: "Correct the guidance that caused a mistake, not only the result, and rank work by the harm it prevents" | It says "improve the system" but not how, or what to improve first |
| **Code Is Context** | Add: "Connect things by identity, and prove each description against the running system" | Code is only good context when its links hold and its claims are tested |
| **Context Storming** | Add: "Ask people only what the sources cannot answer" | It explains how to gather context but not how to protect people's attention |
| **Product Engineering** | Add: "Read what exists before adding to it" | It is the first step of the work and is not mentioned |

## Guidance that disagrees today

Practice 12 says to keep one current version of each rule. These files do not, so a robot's behaviour depends on which one it reads:

1. **What to do with a failure you find.** `AGENTS.md` says each real failure goes on the prompt queue. The global robot brief says never to make a card for one: fix it within the card in hand (2026-12-15). Further down, the same brief says to report it to the lead, who queues it.
2. **How serious a slow tool is.** The MCP Fail Loud rule was changed on 2026-12-15 to count a call as failed at 10 seconds. The copy installed for Claude in this checkout still says anything over its target is a hard failure, to be fixed ahead of every other card. Reinstalling would bring it up to date. The main session's robot brief sets a third limit, about half a minute.
3. **Steps that no longer exist.** [principles.md](principles.md) tells people to run `/log_mistake` and `/log_correction`, and links to an `actions/eval` folder and an `acceptance-test-strategy.md` that are not in the repository.

## Where to start

If you take up only five, take these. Each prevents a kind of mistake that came up in several parts of the repository:

1. **Read what exists first** (1)
2. **Look at it before you hand it over** (8)
3. **Correct the source, not only the output** (12)
4. **Connect by identity, never by matching words** (13)
5. **Divide work by area** (20)

## Sources

**This repository:** the corrections logs, the decision records, [cdd-approach.md](cdd-approach.md), [principles.md](principles.md), the rules in `cdd_guidance/rules/`, the practice guidance, the `bug-fix` strategy, the robot briefs in `.cdd/`, and lessons saved from earlier sessions. Dates refer to entries in those.

**ABD content, found with `ask-abd`:**
- AI augmented bootcamp, part 1: *Context-Driven Delivery* (focus, simplicity, co-creation, transparency, mastery)
- *ABD AI Curriculum*, slide 10: *Why Rules? The Quality Engine*
- *Prioritization Techniques*, slide 55: the Expedite class
- *Kanban Flow Training*, slide 167: *5 Whys*
- *Lean-Agile Training*, slide 135: limiting work in progress
- Copilot training: *Improving Your Agent's Behaviour*
- The architecture blueprint's decision record template

**ABD content read from the Assets folder, not yet in the search index:** *AI transformation principles*, in `12 Context Driven Delivery`.

**Judgement, not evidence:** the grouping under the higher-level practices, the proposed fifth practice, the "Working when" lines and the five to start with are recommendations. No measurements were taken to support them.
