# Context Driven Delivery practices in depth

**Status:** draft for review, 2026-12-15.

[cdd-approach.md](cdd-approach.md) names four high-level practices. This document goes one level deeper: the practices already built into our guidance and tools, whether or not we have ever named them.

Each is written as a preference, **this over that**. The second half is what teams using AI usually do, and it is sometimes fine. The first half is what our tools are built to make easy.

The lessons we learned while building the tools are kept separately, in [cdd-granular-practices.md](cdd-granular-practices.md).

## The practices at a glance

| Higher-level practice | Practice in depth | Where you meet it |
|---|---|---|
| **Product Engineering** | 1. Several lenses over one big specification | Stories, DDD, UX, Clean Engineering, BDD |
| | 2. Deepening in slices over designing it all up front | Stages, fidelities, increments |
| | 3. Concrete examples over abstract requirements | Scenarios, examples tables |
| | 4. Business language over technical structure | Bounded contexts, aggregates, modules |
| | 5. Running proof over plausible output | Story tests, TDD, hardening |
| **Iterate and Learn** | 6. Interactive discussion over one-shot specifications | `sketch`, `grill`, `iterate` |
| | 7. Separate judgement over self-approval | `validate`, `satisfy`, review |
| | 8. Repairing the method over patching the output | `repair`, `verify_fix` |
| | 9. Strategy chosen by risk over one standard process | The ten delivery strategies |
| | 10. One proven pattern over early scale | First story, spine, review pace |
| **Code Is Context** | 11. One model in many formats over separate documents | `render`, format alignment |
| | 12. Context beside the code over a document library | `.context/`, decision records, handoffs |
| | 13. Shared patterns over fresh invention | Stack patterns, templates, layouts |
| **Context Storming** | 14. Original passages over AI summaries | `partition`, context index |
| | 15. Observed behaviour over assumed behaviour | `document`, live-app capture |
| | 16. A connected map over scattered documents | Knowledge graph, explorer, story canvas |
| | 17. Focused context over all the context | Session areas |

---

## Product Engineering

### 1. Several lenses over one big specification

**What it is:** Look at the same work through separate lenses, each answering one question, and keep them connected.

| Lens | Question it answers |
|---|---|
| Stories | Who does what, and what do they see happen? |
| Domain-driven design | What does the business mean, and which rules must hold? |
| User experience | Where do people do it, and how do they move through it? |
| Clean engineering | Which parts is it built from, and who depends on whom? |
| Behavior-driven development | How does each part behave, in the words of the domain? |

**How we do it:**
- Choose the smallest set of lenses that answers the open questions.
- Work the chosen lenses at the same depth, in one call: `/sketch stories-story-map ddd-bounded-context ux-ia`.
- Use every action on every lens. Once you can sketch, generate and validate stories, you can do the same for a domain model.

**Why it matters with AI:** One large specification mixes these questions, so gaps hide in the prose. Separate lenses check each other: a step with no domain operation behind it, or a screen no story uses, stands out.

**Found in:** `cdd_guidance/practices/`, `catalog/workflow.md`. ABD's bootcamp calls this *Context Perspectives*: different windows that answer different questions, with little overlap.

### 2. Deepening in slices over designing it all up front

**What it is:** Start wide and shallow, then take one thin slice at a time down to working code. Each pass starts from what the last one settled.

| Stage | Covers | Depth | Settles |
|---|---|---|---|
| Discovery | Whole solution | Wide, shallow | Outcomes, scope, boundaries |
| Specification | One sprint's slice | Narrower, deeper | Behaviour, design, logic |
| Implementation | One story | Narrowest, deep | Tests, code, interface |
| Hardening | Whole release | Wide, deep | Exploration, regression, readiness |

**How we do it:**
- Find the **walking skeleton**, the smallest path that works from end to end and delivers value. Validate it before adding more.
- Split increments by actor, data, workflow, channel or business rule, so each one shows something working.
- Stay at the depth you are in. Each role says which questions it cannot answer yet, and which later role owns them.

**Why it matters with AI:** AI will happily write a detailed design for an idea nobody has agreed. Holding detail back keeps each pass small enough to review and easy to change.

**Found in:** `harness/guidance/stages.py`, the story map guidance, `cdd_guidance/agents/`. ABD's bootcamp calls this *Context Scope*: limit the context, and what is generated, to what a person can review.

### 3. Concrete examples over abstract requirements

**What it is:** Agree behaviour through real cases with real values, written as Given, When and Then.

**How we do it:**
- Write the main flow first, then its variations.
- Ask nine questions of every story: missing input, bad or extreme input, duplicates, a repeated action, two people at once, an interruption, a failed dependency, something changed since last seen, and someone not allowed.
- Give every domain concept in a scenario an example, and say what case that example is there to show.
- When the sources do not say what should happen, ask the person. Never guess.

**Why it matters with AI:** "Handle errors properly" gives AI room to invent. "Two guests book the last room" does not.

**Found in:** the Stories practice, scenarios fidelity. This is **specification by example**, which ABD also teaches.

### 4. Business language over technical structure

**What it is:** Shape the solution around how the business works and the words it uses, not around a database, a framework or a screen.

**How we do it:**
- Draw boundaries where the language changes. If one word means two things, you have found a boundary or a missing concept.
- Group the concepts that must change together into an **aggregate**, with one **root** as the only way in.
- Put each rule on the object that holds the facts it needs.
- Build **deep modules**: a small public interface with a lot hidden behind it.
- Merge before you add. Each concept removed is a layer of code, tests and screens nobody has to write.

**Why it matters with AI:** AI copies the structure it is shown. Show it clear business boundaries and it can change one area without reading the whole system.

**Found in:** the DDD and Clean Engineering practices.

### 5. Running proof over plausible output

**What it is:** Make the specification run, and treat work as done when it has been seen to work.

**How we do it:**
- Turn each scenario into a story test with the same steps, in the same order and words.
- Keep the domain real in tests. Replace only outside systems, with stand-ins that match the real contract.
- On new ground, run it for real first, then write the tests. On known ground, write the failing test first.
- On a screen, check each step's screenshot against what the step says.
- Give speed a number and a data size in the scenario itself, so it is tested like any other behaviour.
- Before release, harden the product as a whole: testers explore for what the tests miss, then every changed screen is compared with the last release.

**Why it matters with AI:** AI output looks finished whether or not it works. A specification that runs is the one check it cannot talk its way past.

**Found in:** story tests, the TDD and Performance supplements, the exploratory testing agents. ABD's bootcamp calls this *Executable Context*.

---

## Iterate and Learn

### 6. Interactive discussion over one-shot specifications

**What it is:** Work the specification out in conversation, with a rough draft in front of you both, instead of sending one long prompt and reviewing what comes back.

**How we do it:**
1. **Scope:** AI asks what the work is for and what it touches, says it back in plain English and waits for a yes.
2. **Shell:** it draws a rough outline using names only.
3. **Theme:** you choose the topic to start with.
4. **Grill:** it asks three or four questions, each with a recommendation and the reason. Outcomes come first, mechanics later.
5. **Draw:** it puts your answers into the draft, and you correct it.
6. **Choose:** go deeper, take another theme, or turn the draft into formal artifacts.

| Use | When |
|---|---|
| `/sketch` | The shape is still open. The draft is a scratch file. |
| `/grill` | There is already a plan, and you want it questioned hard. |
| `/iterate` | The shape is clear. The same conversation writes straight into the real artifact, and each theme is validated before the next. |
| `/generate` | The thinking is done, and you want the complete artifact. |

**Why it matters with AI:** The person's answers are all that separates a draft from a guess. A wrong assumption found in an outline is a one-line change. The same assumption found after generation is in everything.

**Found in:** `cdd_guidance/actions/sketch/`, `grill_context/` and `iterate/`, and the Scope and Sketch sections of each fidelity. ABD's bootcamp calls this *Co-Creation*.

### 7. Separate judgement over self-approval

**What it is:** Keep making, describing, judging and fixing as separate jobs, so nothing is approved by whoever produced it.

**How we do it:**

| Action | Role it takes |
|---|---|
| `document` | Neutral observer: describes what is there and corrects nothing |
| `generate` | Maker: produces the artifact |
| `validate` | Critical judge: reports pass or fail and edits nothing |
| `satisfy` | Fixer: repairs each violation, then validates again until clean |

- Two kinds of check run together. Tools check what can be measured, and AI judges what needs reading.
- Every rule carries its reason, so it can be applied sensibly to a case nobody foresaw.
- A reviewer starts fresh, with the goal and the changes but not the builder's explanation.
- The person has the final say.

**Why it matters with AI:** Asked to check its own work in the same breath, AI tends to defend it.

**Found in:** `cdd_guidance/actions/validate/`, `satisfy/` and `document/`, and the planning guide's reviewer rule.

### 8. Repairing the method over patching the output

**What it is:** When AI gets something wrong, also fix the guidance, example, template or check that allowed it.

**How we do it:**
- `satisfy` fixes the artifact. `repair` asks why the method produced it.
- Make the mistake happen again, form several explanations that could be proved wrong, and test them.
- Propose the change to the method before making it.
- Use `verify_fix` to show that the same mistake no longer gets through.
- Add a new rule only when the existing guidance and examples cannot prevent the mistake.

**Why it matters with AI:** AI does not remember yesterday's correction. The method does, for everyone who uses it.

**Found in:** `cdd_guidance/actions/improvement/repair.md`, `validate/createRule.md`. ABD's AI curriculum describes the same loop: rules describe good work, scanners enforce them and correction logs improve them.

### 9. Strategy chosen by risk over one standard process

**What it is:** Decide what could most easily go wrong, and let that choose the order of work, who does it and where people check.

**How we do it:**
- Name the risks: **value, technical, delivery, domain, integration**, or **AI inventing things**.
- Check what context is in hand, missing or out of date. Getting it comes first.
- Pick one of ten strategies and say why it fits.
- Say what would make you change strategy.

| If the biggest doubt is | Start with |
|---|---|
| Is this the right product? | Rounds of clickable mockups; stories once the design settles |
| Will the architecture hold? | One simple flow through every layer |
| Does this undocumented API do what we think? | Real calls to it, then a tested wrapper |
| What does the old system really do? | A safe copy, wrapped in tests |
| Can we prove compliance? | Every rule traced to its exact source text |
| One question blocks the plan | A time-limited spike, then throw the code away |

**Why it matters with AI:** AI makes building fast, so building the wrong thing is now the larger risk. A standard process finds the hardest unknown last.

**Found in:** `cdd_guidance/practices/kanban/planning.md` and its `strategies/`.

### 10. One proven pattern over early scale

**What it is:** Take one story all the way through and have a person accept it before several robots copy the approach.

**How we do it:**
- One builder until the pattern is proven.
- Then split by part of the product, never by job. The same robot takes its part from scenarios to code.
- Let many read, but few write. Each file has one writer.
- Let the person's reading time set the pace. When two finished pieces are waiting for review, start nothing new.
- Adjust to the corrections: smaller pieces when more than one in ten needs correcting, larger when fewer than one in twenty does.

**Why it matters with AI:** Robots copy a flawed pattern as quickly as a good one. Output nobody has read is not progress.

**Found in:** the planning guide, section 5. It applies ABD's teaching on limiting work in progress to robots.

---

## Code Is Context

### 11. One model in many formats over separate documents

**What it is:** Keep one model of the work, and show it in whichever form suits the reader: text, drawing, whiteboard, clickable screen or code.

**How we do it:**
- `render` converts an artifact from one format to another and keeps what a person added by hand.
- Render a model to code to get a scaffold with the right names, then write the behaviour inside it.
- Let people comment on a board. The change is made in the file behind it, and the board is drawn again.
- Format alignment finds where two formats disagree and brings them back in step.
- Each format says what it leaves out, so nobody takes a gap for a decision.

**Why it matters with AI:** Business people, designers and engineers each get a form they can work with, and AI has one answer to read instead of five.

**Found in:** `cdd_guidance/actions/render/`, `cdd_guidance/align/`. Files can still drift apart when they are edited by hand, which is why alignment exists.

### 12. Context beside the code over a document library

**What it is:** Keep what people and AI need to know in the repository, next to the thing it describes, and change both together.

**How we do it:**
- Give each module a short card: why you would use it, how, what you must respect and what it depends on.
- Describe the outside of a module, never its insides. If a reader needs the insides, the interface is too thin.
- Write a decision record only when a choice is hard to reverse, would surprise a reader and had real alternatives.
- End a piece of work with a handoff: what was achieved, what is left, what was learned and where to start.
- Keep lasting facts in `.context/` and the state of current work in `.sessions/`.

**Why it matters with AI:** AI starts each conversation knowing nothing about you. What sits beside the code gets read, versioned and reviewed. What sits in a separate library goes out of date unnoticed.

**Found in:** the Clean Engineering modules fidelity, `space/session/CDR-FORMAT.md` and `HANDOFF-FORMAT.md`.

### 13. Shared patterns over fresh invention

**What it is:** Decide once how each kind of thing is built, then have people and AI follow it everywhere.

**How we do it:**
- Choose a stack pattern, such as LERN or MERN, and lay it over the practices. It adds that stack's guidance and checks.
- Settle one way to build each kind of part: its technology, how it is extended and how it is tested.
- Start from the template, and from a ready-made screen layout when one fits.
- Copy an example's notation and tone, never its structure. Structure comes from your own sources.
- Let tools write what can be worked out from the model, such as the typed code that connects one language to another.

**Why it matters with AI:** With the pattern fixed, going from model to code is mostly translation, which AI does well. Without one, each request produces another style.

**Found in:** `cdd_guidance/patterns/`, the DDD tactics fidelity, the UX layout specifications.

---

## Context Storming

### 14. Original passages over AI summaries

**What it is:** Break source material into passages copied word for word, organised by the questions you are asking, with nothing lost.

**How we do it:**
1. Convert documents to text AI can read.
2. Index them through a lens: by epic for Stories, by module for Clean Engineering. Do not copy the source's own chapters.
3. Copy the matching passages exactly.
4. Check that every named item in the source was kept.
5. Make the passages searchable, so answers can cite them.

Run it again with another lens and it adds to the same index.

**Why it matters with AI:** A summary has already decided what matters, and nobody can see what it dropped. With the original words, a requirement can be traced to the sentence it came from.

**Found in:** `cdd_guidance/actions/partition/`, `cdd_guidance/context_setup/`, the Context agent.

### 15. Observed behaviour over assumed behaviour

**What it is:** For a system that already exists, learn what it does by running it and reading it before you design any change.

**How we do it:**
- Make a safe copy with throwaway data and every outside system replaced by a stand-in.
- Capture its screens and flows, and read its code.
- Use `document` to record what is there, with problems noted and not fixed.
- Keep "what it does" apart from "what it should do".
- Before replacing it, wrap it in story tests. Move one operation at a time, and only when the same tests pass on the old system and the new. This is the **strangler** pattern.

**Why it matters with AI:** AI describes how such systems usually work. Yours differs in exactly the places that matter.

**Found in:** `cdd_guidance/actions/document/`, the brownfield and legacy migration strategies.

### 16. A connected map over scattered documents

**What it is:** Bring every lens into one picture where you can see how things connect, follow a link from any point, and spot what is missing.

**How we do it:**
- The **knowledge graph** reads stories, domain, screens, code and tests from their own files and links them.
- Follow one thread all the way: epic, story, scenario, step, the screen that shows it, the operation it calls and the test that proves it.
- Browse the graph in the explorer, and filter it by practice, type or area.
- See rule violations on the exact item that breaks the rule.
- Play the stories on their real screens in the **story canvas**, so people react to the product and not to a document about it.
- See where each piece of work stands on the board.

**Why it matters with AI:** Nobody can read everything AI writes, but people are quick to notice a shape that looks wrong. An epic ten times the size of its neighbours, or a screen no story reaches, is clear in a picture and invisible in text.

**Found in:** `harness/graph/`, `space/kanban/`, `cdd_guidance/practices/ux/model/claude_design/`. One page that shows all the views side by side is designed on our story map but not built yet. ABD's bootcamp calls this *Transparency*: visualise the flow to catch hallucinations early.

**Name:** "visualising the context graph" describes the tool. Other names for the practice: **See the whole solution**, **Follow the thread**, **Make the context visible**.

### 17. Focused context over all the context

**What it is:** Give each piece of work the part of the map it needs, and no more.

**How we do it:**
- Set three areas before starting: what the work **changes**, what that **affects**, and what it **depends on**.
- Find them from the links in the graph, not from memory, and have the person confirm them.
- Generate and validate only inside those areas.
- Widen them openly when the work reaches further than expected.

**Why it matters with AI:** AI does better work with a smaller, relevant context. The person also gets a check on the change itself, not a list of every old problem in the system.

**Found in:** `session.set_up_areas`, the scope rules in `generate` and `validate`.

---

## How they work together

A typical new feature uses most of them, in roughly this order:

1. Choose a strategy from the risks (9).
2. Gather original passages and observed behaviour (14, 15).
3. Find the areas the work touches (17).
4. Discuss the shape through a few lenses (1, 4, 6).
5. Pick the first thin slice and agree its examples (2, 3).
6. Build it on a shared pattern and prove it running (5, 13).
7. Have it judged separately and look at it on the map (7, 16).
8. Repeat for the next slice, adding robots once the first is accepted (10).
9. Repair the method wherever it let you down (8).

Practices 11 and 12 run throughout: the formats stay in step, and the context stays beside the code.

## Where the tools fall short of the approach

- **Validating value has no tool.** [cdd-approach.md](cdd-approach.md) ends with a Validate stage for economics, impact and feasibility. I found no practice, action or strategy for it. The `validate` action checks artifacts against rules, which is a different thing with the same name.
- **Outcomes are asked about but not kept.** The story map asks what outcome the work serves, but nothing records a measurable outcome and links it to the stories that should achieve it.
- **Two guides are out of date.** `catalog/workflow.md` describes three stages and leaves out Hardening. The Sketch action points to a `sketch_render` action that is not in the repository.

## Sources

**Our guidance and tools:** the files named under each practice, read on 2026-12-15.

**ABD content, found with `ask-abd`:** AI augmented bootcamp, part 1 (*Co-Creation*, *Transparency*) and part 3 (*Context Scope*, *Context Perspectives*, *Executable Context*); *ABD AI Curriculum*, slide 10; the Specification by Example and Lean-Agile training.

**My judgement:** the names, the "this over that" wording, the grouping and the "Why it matters with AI" lines. The guidance gives reasons for many of these practices, but I have shortened and combined them.
