# Brownfield current state

**When it fits:** an existing system with little written down, where what it does today is the specification. You will keep it and change it. If it is being replaced, use [legacy migration](legacy-migration.md).

**Increment:** one called "Built" for what the system does today. Each change goes in a new increment after it.

## Context
Nothing is mapped until this is done. [The planning guide](../planning.md#2-get-the-context-in) says how each tool works and what to watch for.

1. **List what there is:** the code, the documents, the running application, its data, the outside systems it calls, and the people who know it. Mark each as in hand, missing or out of date, and ask the person for what is missing.
2. **Make a sandbox:** a copy of the system in a worktree of its own, with throwaway data and ports of its own. Never trace, capture or test against the live system.
3. **Stub the outside systems** the application calls, and record each in `tests/stubs/stub-inventory.md`. The tests that lock behaviour later use the same stubs.
4. **Documents:** `partition`, with Stories, DDD and Clean Engineering, and UX when there are screens. It converts them, copies the passages that matter word for word, checks no named item was dropped, and makes them searchable.
5. **The running application:** `context-setup.smoke_test` until every screen answers, then `context-setup.scout_app` with every page named, then `context-setup.complete_capture` for each page that failed or came out nearly empty.
6. **The code:** `session.set_up_areas`, so the knowledge graph covers the boundary being traced, what it uses and what uses it.

## Bots
| When | Bots |
|---|---|
| Get the context in | One bot, following the `context` agent's instructions |
| Divide the system | The same bot |
| Trace the boundaries | One bot for each boundary, four at a time, reading code and captured context, and writing only that boundary's notes |
| Write the map | One bot, joining the notes into the one story map |
| Lock the first boundary with tests | One bot |
| Lock the other boundaries | One bot for each boundary, three at a time, and one review bot |
| Change it | One bot for each boundary being changed, three at a time, and one review bot |

A boundary is a module, a user journey or an API. Tracing covers every boundary at once. Tests do not: take the first boundary through to passing tests before locking the others. Each locking or changing bot gets a sandbox of its own, with its own data and ports, so no bot's test run changes what another sees.

## Cards
1. The sandbox, running with its outside systems stubbed.
2. The documents partitioned, as one card, and the application captured, as another.
3. Divide the system into boundaries, from the code, the documents and the captured screens together.
4. For each boundary: trace it, then map it.
5. For each boundary: scenarios of what it does today, then story tests that [wrap the running system](../planning.md#wrap-an-existing-system-in-story-tests) and pass on today's code.
6. The stubs compared with the real contracts, by a bot that did not write them.
7. Only then, cards that change behaviour, kept apart from the cards that describe it.
8. Last, hardening: one card for each epic's walk of the increment's scenarios by hand, the AI walking each scenario and then the person walking it from the numbered list the AI hands them, then one card for the final run, exploratory testing and then the regression run of every story test, as Stories hardening's Guidance says.

## Practices
1. Context: `partition`, `context-setup`, and `context-index.search` and `context-index.ask` to find a passage later.
2. Discovery, with the `document` action, which records what exists without correcting it: `clean-engineering-modules`, `stories-story-map`, `ddd-bounded-context`, and `ux-ia` from the captured screens.
3. Specification, with `document`: `stories-scenarios` of today's behaviour, `ddd-model` for the domain interfaces the tests call, and `clean-engineering-model` of today's classes.
4. Implementation: tests that pass on the current code, `stories-acceptance-tests` from the scenarios, through a wrapper for each way into the system, and `bdd-development` for a module that already has BDD tests. Then `clean-engineering-code` for approved changes.
5. Hardening: `stories-hardening`, one card for each epic's walk, then the final run, its exploratory testing (`exploratory-testing-supervisor`) aimed where the scenarios and tests are thinnest.

## Tests
When they run, as the [planning guide](../planning.md#8-say-when-the-tests-run) says:
- The sandbox: `context-setup.smoke_test`, when the sandbox card is finished.
- Each boundary: its own story tests on the running system, once, when its tests are written. While writing them, run the one test being worked on.
- Never run the other boundaries' tests after each boundary. When a bot has finished all its boundaries, ask the person, then run its own boundaries' tests through the screens, and no others.

## Checks
- What context is in hand and what is missing, before anything is captured.
- That documents may be sent to the embedding service, before they are.
- **Must pass:** the sandbox, with nothing in it reaching a live system.
- The captured screens: are any missing?
- The boundaries, before anything is traced.
- **Must pass:** each boundary's map, before its scenarios are written.
- The tests of today's behaviour, before the first change.

## Rules
- Trust the sources in this order: what the system does when run, then the code, then the documents. Where they disagree, record both and ask which is intended.
- Follow the code from its entry points. Every story names where it was seen: the file and line, the captured screen, or the document passage.
- Mark each finding as certain, likely or a guess. Ask about the guesses; never fill them in.
- Do not fix, rename or tidy while mapping. A quirk is recorded as what the system does.
- Write what you learn in `.context`, which is committed. The capture in `sandbox/` is not, so nothing may be known only there.
- A failing test of today's behaviour means the wrapper, the stub or the scenario is wrong, never the system.
- Any change to behaviour needs the person's yes.

## Change strategy when
- The decision is to replace it: [legacy migration](legacy-migration.md), reusing the context, the sandbox, the map and the tests.
- A boundary is mapped and tested, and new work is wanted there: [new thin slice](new-thin-slice.md) or [new user story](new-user-story.md).
- The system cannot be run at all: [spike](spike-proof-of-concept.md), asking what it takes to run it.
