# Planning queue cards

Use this guide whenever you plan work onto the prompt queue, or plan it again: a new goal the person sends, a card to split or join, or a plan the person's answer sent back. It helps you suggest a **strategy**, and the strategy then decides who does the work, which cards there are, which practices their steps use, and what the person checks. The queue's own rules on card size, steps and directions still apply.

- **`suggest-a-strategy`** — Before you put a new goal on the queue, or plan one again, suggest one strategy, with one sentence saying why it fits and exactly who does the work. Do this for a queue with no bots as well as one with several. A goal of one small card gets the suggestion in one line and goes straight on. A goal of several cards waits for the person's yes. Cards cut without a strategy follow habit: every goal becomes the same list of stages, and the hardest unknown is found last.

The strategies came from the older kanban planning work. Those notes are kept only on the person's own computer, outside the repository, because they must not be published; ask the person where they are before reading them, and never follow them as rules.

## 1. Name the risks

Read what the goal touches first: the nearest `.context/`, the story map, and the code. Then name which of these six risks the work carries. Most work carries two or three.

- **Value**: the wrong thing gets built. Signs are a vague goal or conflicting asks.
- **Technical**: the wrong technology or architecture gets chosen. Signs are an unfamiliar stack, a new boundary or scale nobody knows.
- **Delivery**: the work is too big or too tangled to finish well.
- **Domain**: the business rules or the words for them are misunderstood.
- **Integration**: another system constrains the design. Signs are a legacy system, an awkward API or backward compatibility.
- **AI-model**: the agent is likely to make things up. Signs are a proprietary or undocumented API, or code nobody has written about.

## 2. Get the context in

List what the goal depends on, such as code, documents, a running application, data, outside systems and people. Mark each one **in hand**, **missing** or **out of date**. A system the goal names but nobody has shown you is missing context, not understood context. Getting context in is work: it has cards of its own, and they come first.

| Source | Use | What you get |
|---|---|---|
| Documents, in any format | `partition`, with the practices that will use them | An index, the passages that matter copied word for word beside each module or epic, and a searchable index |
| Documents you only need to read | `context-setup.convert` | Markdown, in a `markdown` folder beside them |
| A running web application | `context-setup.capture_from_live_app` | A screenshot and the page's structure for each page you name |
| Existing code | `session.set_up_areas`, then the `document` action with the practice you need | The knowledge graph narrowed to the area, and what exists written down without correcting it |
| A question about what was partitioned | `context-index.search`, `context-index.ask` | The source passages, and an answer that cites them |
| What nobody wrote down | `grill` | The person's answers, kept in `.context` |

The `context` agent's instructions run these in order, so a bot that only gets context in follows them.

### Run an existing application only in a sandbox

A **sandbox** is a copy of the application that can be broken without harm: its own worktree, throwaway data, ports of its own, and every outside system stubbed. Make one before capturing, tracing or testing anything that runs, and one for each bot that runs the application.

1. **Find the outside systems** in the code: calls to other companies' services, their libraries, and settings that hold outside addresses.
2. **Stub each one** where the application first calls it, in `tests/stubs/<system>/`, and list it in `tests/stubs/stub-inventory.md` with every value made up for it. With five or more systems, write the three planning documents the capture instructions name first.
3. **Run `context-setup.smoke_test`** until every screen answers.
4. **Get the person's check** that nothing in it reaches a live system. The person provides test accounts and signs in; a bot never enters a password.

### Wrap an existing system in story tests

Use this to pin down what a system does before changing it or replacing it. Story map and domain model the **whole** system, but write them as test code only. Production code does not change.

1. **One interface for each domain class**, in business words, such as `Catalog.available_plans()`. It lives in `domain/<bounded-context>/<aggregate>/`, beside its wrappers.
2. **One wrapper for each way into the system**, named `<class>.<tier>`: `catalog.e2e` drives the screens, `catalog.http` calls the API. Only a wrapper may touch a screen, an address or a stub.
3. **One set of story tests.** They call the interfaces and nothing else, and a setting picks the wrapper. Never copy a story for a second wrapper.
4. **Run the real thing.** The layer being tested runs in the sandbox, and the systems it calls are faked. A fake does two jobs: it **stubs**, controlling what comes back, and it **mocks**, proving the right call went out, or that no call did. The wrapper checks the calls; the story checks the business result.
5. **Seed each Given** with `repository.seed(...)` from a named example. Never replay earlier stories to reach a starting point.
6. **Compare every stub with the real contract**: each method, argument and reply, against the code that calls it and real saved replies. A wrong stub makes a wrong test pass.

Work one story at a time: do it by hand in the sandbox, try its errors, empty states and refusals, correct the map or the model where they disagree with the system, then write the test. When a test fails, correct the wrapper, the stub or the scenario, never the old system. When the system does something no domain operation covers, the model is missing something, so add it there.

Mark a story done for each wrapper separately. Passing through the screens says nothing about the API.

### Replace it from behind the interface, one operation at a time

This is the **strangler** pattern. All calls to the old or proprietary system go through one interface of yours. New code then takes over one operation at a time behind it, and the old path is removed once nothing uses it. The whole system is never switched at once.

The tests are what make it safe, so they come first:

1. **Test at the API**, in most cases. It is faster than the screens, it fails for fewer unrelated reasons, and it shows the exact request and reply.
2. **Test through the screens** when the system has no API you can reach, when the behaviour lives in the screens, or when the screens are what is being replaced.
3. **Run the same tests on both sides**: the real system and the stub, or the old code and the new. An operation moves only when its tests pass on both.
4. **Keep the old path** until the new one has run in production without a difference, so going back is one setting.

### What to watch for

- **Name every page.** `context-setup.scout_app` visits only the pages in `entry_paths`, and with none it captures the home page alone. Take the list from the application's routes in the code.
- **Pages behind a sign-in** come back as the sign-in page, because the capture opens a fresh browser. Let the sandbox start signed in as a test user, or have the person save those screens.
- **Desktop applications** are only checked for running. No screens are captured, so ask the person for screenshots.
- **Read each page's `aria.yaml` and screenshot.** The search index of a capture holds only the list of pages, not what is on them.
- **The capture is not committed.** `sandbox/` is ignored by git, so a bot in another worktree does not have it. Give it the capture's whole path, and write what was learned in `.context`.
- **Embedding sends text to an outside service**, OpenAI unless the project uses another. Get the person's yes before partitioning anything confidential. If they say no, follow `partition` through its first steps and leave out the last one, embedding, then search the segment files as text.

## 3. Pick a strategy

Call `queue-planning.strategies` to list the strategies with when each one fits, then `queue-planning.strategy` to read the one that matches. Join two strategies only when the work needs both, and name each. When none fits, say so and describe your own, so the person can choose to keep it.

## 4. Suggest it to the person

Do this for any new work, even one small story or fix, and before you change any file. Five lines, in this order:
1. the strategy by its name, such as "New thin slice", why it fits, the increment it delivers, by name, and the runner-up when it was close;
2. who does the work: either "I work it myself", or each bot by name with what it owns;
3. the cards in order, each with what done looks like;
4. where the person checks;
5. what context is missing, and how you will get it, or that it is all in hand.

The person's choice wins over yours. When cards are planned again, say what changed and why.

## 5. Set up the bots

Follow the strategy's Bots part. Create only the bots that can start now, which includes a bot whose first card asks the person for something missing. A part that a later bot will do stays one card of your own, with no bot, until its turn: a bot made early sits idle, and its cards are cut before anyone knows what the first ones teach. Name the later bots in the bot instructions below, so the person sees what is coming.

These rules hold for every strategy:

1. **One builder until the pattern is proven.** The first building card takes one story or one boundary all the way through. More bots start only after the person accepts it, because several bots copying an unproven pattern repeat its mistakes several times.
2. **Split by code area or by part of the map, never by job.** One bot takes an epic from its scenarios to its code. Do not make a "scenarios bot", a "code bot" and a "test bot" for one story: each hand-over loses what the last bot learned.
3. **One writer for each file.** The story map, the UX map and the design canvas are single files, so one bot writes each. Scenarios files, module models and code can be shared out, because each has its own file.
4. **Many may read, few may write.** Research, tracing code and reviewing can run side by side freely. Writing runs side by side only where the files do not overlap.
5. **A reviewer that did not do the work.** With two or more bots writing, add one tactical review bot. Start it fresh for each review, with the card's goal and commits and not the builder's explanation, because a reviewer told how it works checks the explanation instead of the code. It reports; it does not fix.
6. **Four bots at once.** That is the queue's limit: three writing and one reviewing, or four when they only read. When a strategy names more pieces than that, the next one starts as a bot finishes.
7. **Say exactly who does the work.** Each strategy names the lead or a number of bots for each part, never a choice between them, so the person knows what they are agreeing to.
8. **The person's reading time sets the pace.** When two finished cards wait for the person, start no new bot. More output nobody has read is not progress.
9. **Change the size when corrections show it.** More than about one output in ten corrected: smaller cards, a check after each step, fewer bots. Fewer than one in twenty: larger cards and fewer checks.

### Write it into the session's bot instructions

A bot reads only its instructions, so write the agreed strategy into `.sessions/<session>/robot-brief.md`. Link to the strategy's file, never copy it, and change the "Now" line each time the work moves on:

```markdown
## Strategy

**Goal:** let a customer pay by invoice
**Strategy:** [New thin slice](<the file's whole path>), because it is nine stories across checkout, billing and email. Read it before your first card.
**Increment:** Pay By Invoice
**Now:** proving the first story. Only Bolt writes code until the person accepts it.

| Bot | Owns | Starts |
|---|---|---|
| Bolt | Checkout epic, `src/checkout` | now |
| Scout | Billing epic, `src/billing` | after the first story is accepted |
| Pixel | Reviews every finished card; changes nothing | with Scout |

**Different from the strategy:** the email epic waits, because the template is not agreed.
```

### Word a review card like this

```markdown
Review card [<id>], "<title>". Its goal: <goal>. Its commits: <hashes>.
Read the scenarios and the code yourself. You have not been told how the builder explains it, on purpose.
Check: does it do what the scenarios say; what input breaks it; does it keep the strategy's Rules; was any test weakened.
Change nothing. Report each problem with its file and line and how bad it is, or say plainly that you found none.
```

## 6. Cut the cards

Follow the strategy's Cards part. These rules hold for every strategy:

- **Name the increment first**, when the strategy's Increment line asks for one. A strategy that starts with mockups names it when its stories start. Create the thin slice on the story map (`story-map.new_increment`) and add its stories to it (`increment.add_story`) before any card builds one, and name the increment in each card that delivers its stories. Without it nobody can see which stories the slice holds or when it is finished.
- **Risk first.** Order the cards of new work so the hardest unknown is tried first and fails early. Where failures or slowness share the queue with it, the Work Priority rule (`work-priority.md` among the installed rules) says what comes before new work and what waits in the Backlog.
- **First card proves the whole path.** It takes one story, or one boundary, through every layer it needs. Only then batch the rest.
- **Queue only what is close.** Put the cards up to the strategy's first proof on the queue. Leave each later part as one card until its turn, because what the first cards teach changes how the later ones should be cut.
- **One card, one piece of feedback.** A card is about an hour of work that ends in one thing the person looks at.
- **Say what is true when the card is done**, such as "one invoice paid end to end". "Reduce the risk" tells nobody when to stop.
- **Name the strategy on every card**, on a line of its text, `Strategy: <name>`, such as `Strategy: bug-fix`. The queue reads that line: `queue.new_item` and `bot.new` answer the strategy's Cards and Rules whenever this chat has not read it with `queue-planning.strategy(name, chat)` since its last card was cut, and tell a card naming none to name one; the hand-out gives the robot the strategy's file. A strategy named once at the start and then worked from memory is not followed: on 2026-12-17 a lead wrote `Strategy: bug-fix` on ten cards it cut one for each symptom, which that strategy's Cards forbid.
- **Read it again before you cut**, each time you come back to cutting cards after other work, so the strategy's Cards decide how they are cut, not habit.
- **Stop at a second card a strategy warns about.** A strategy can ask what to do before a second card of it in one area, as bug-fix asks you to group the defects into themes and find each cause first. When you give a robot, or yourself, a second open card of it, the queue's answer lists the open ones: do what the strategy asks before cutting another, and fold the symptom cards into the card for their cause.
- **Hand each robot its other cards.** The hand-out names a robot's other open cards with the one it starts, and the robot reads them for a cause they share before the first, so a cause behind several cards is fixed once.

## 7. Give each step its practices

Follow the strategy's Practices part, and give each step its practice and fidelity from the robots' tool list (`robot-cdd-tools.md`):

| Stage | Fidelities usually used |
|---|---|
| Discovery | `stories-story-map` (with its thin slice), `ddd-bounded-context`, `ux-ia`, `clean-engineering-modules`, `bdd-behavior` |
| Specification | `stories-scenarios`, `ddd-model`, `ux-mockup`, `clean-engineering-model`, `bdd-realization` |
| Implementation | `stories-acceptance-tests`, `bdd-development` or both, `clean-engineering-code`, `ux-front-end-code`, `ddd-tactics`, with TDD always |
| Hardening | `stories-hardening`, `bdd-hardening` |

The table lists what each stage can use, not an order to work through. When the doubt is about the experience, `ux-ia` and `ux-mockup` go through several rounds before any story map or scenario is written.

Use only the practices the work needs. A defect needs no story map, and a spike needs no model.

Choose how to test by what the test starts from, with one or both of:

- **From a story's scenarios:** `stories-acceptance-tests`, after `stories-scenarios`.
- **From a module and its classes directly, or in a module that already has BDD tests:** BDD, with `bdd-behavior`, then `bdd-realization`, then `bdd-development`.

With both, the story test proves what the person or the agent sees, and the BDD test proves the class's own rules and edges, so neither repeats the other.

## 8. Say when the tests run

The project's test timing rule decides this (`test-timing.md` among the installed rules), and the strategy's Tests part says what it means for its cards. Put it in the steps, so no bot has to guess:

| When | What runs | Who |
|---|---|---|
| Writing code | The one unit test being made to pass | Whoever writes it |
| A change is finished | Only the unit specs and story tests of what it changed, in under a minute, then commit and push | Whoever wrote it |
| A card is done | Nothing more. Its report names the heavy and end-to-end specs it touched, and the lead adds them to that bot's list | The bot reports, the lead lists |
| A bot has finished **all** its cards | The lead asks the person first. On their yes, the heavy and end-to-end specs on that bot's list, for the code it changed and nothing else. A break goes back to that bot, and only what broke runs again. On a no, they stay listed as still to run | The person decides, the lead runs |
| Every card is done | The whole unit tier, once | The lead |
| The person asks for a full run | Whole tiers | The lead |

- **Never after each card:** a heavy or end-to-end spec, a whole tier, or anything else that takes over a minute, such as an install, a server restart or a timing script. Each one holds every bot back while it runs. Gather them until the bot has no cards left.
- **Put the question on the queue.** The last step of each bot's last card is a `[human review]` step: "Run the heavy and end-to-end tests for what this bot changed now? They are <names>, about <minutes>." When the lead works the cards itself, it is the last step of its own last card.
- **A card whose result is a real run runs that one thing.** A sandbox that starts, one real call to a vendor's API, or one boundary's story tests passing on the old system cannot be proven any other way. Run it for that boundary or call alone, once the card's work is finished, and never the others beside it. Only a strategy's Tests part can name such a run.

## 9. Decide what the person checks

A check is a `[human review]` step, and its title is the question the person answers. Follow the strategy's Checks part, and set the rest by the risks:

- **Tight checks** (after each step, or each scenario or test) for AI-model, integration or compliance risk, for the first building card of any strategy, and wherever the person has corrected this work before.
- **Loose checks** (once per card) once the first cards came back clean.

Always have the person check the meaning of new domain words and scenarios, any behaviour that changes what users already see, and any check a strategy marks **Must pass**.
