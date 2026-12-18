# Legacy migration

**When it fits:** an existing system is being replaced or rewritten, and what it does today is the truth.

**Increment:** one for each boundary, named for what that boundary does, in the order they move.

## Context
Nothing is rebuilt until the old system runs in a sandbox and is wrapped in story tests. Without them, nobody can say whether the new system does the same.

1. Set up the old system as [brownfield current state](brownfield-current-state.md) says in its Context part: the list of what there is, the sandbox, the stubs, the documents, the captured screens and the code.
2. Wrap it as [the planning guide](../planning.md#wrap-an-existing-system-in-story-tests) says. The whole system is story mapped and domain modelled, and implemented only as tests.
3. Save real requests and replies from each outside system, with personal data removed. The person provides them. The stubs are copied from these.
4. Make room for the new system in the same sandbox, using the same stubs and the same examples.

## Bots
| When | Bots |
|---|---|
| Get the context in and the sandbox running | One bot, following the `context` agent's instructions |
| Trace the old system | One bot for each boundary, four at a time, reading only |
| Map and model the whole system | One bot |
| Wrap the first boundary | One bot, until its story tests pass on the old system |
| Wrap the other boundaries | One bot for each boundary, three at a time, and one review bot |
| Check the stubs against the real contracts | One bot that wrote none of them |
| Move the first boundary | One bot, until the same tests pass on the new system |
| Move the other boundaries | One bot for each boundary, three at a time, and one review bot |

Give each wrapping and moving bot its own session, worktree and sandbox. Write the pattern proven on the first boundary into the session's bot instructions before the others start.

## Cards
1. The old system running in its sandbox, with every outside system stubbed.
2. The documents partitioned and the screens captured.
3. The whole system story mapped and domain modelled, with the boundaries and the order they move in.
4. The test foundation: the domain interfaces, the setting that picks a wrapper, and the seeding.
5. For each boundary: its scenarios, its wrappers, and its story tests passing on the old system. The simplest boundary goes first.
6. The stubs compared with the real contracts.
7. For each boundary: build it new, then pass the same story tests. The simplest goes first, then those others depend on, then the rest by value.
8. Cutover: data, compatibility and the way back, on cards of their own.
9. Last, hardening: one card for each epic's walk of the increment's scenarios by hand, the AI walking each scenario and then the person walking it from the numbered list the AI hands them, then one card for the final run, exploratory testing and then the regression run of every story test, as Stories hardening's Guidance says.

Wrapping and moving overlap. A boundary can move as soon as its own tests pass on the old system and its stubs are checked.

## Practices
1. Context: `partition`, `context-setup`, then `context-index.search` and `context-index.ask`.
2. Discovery of the whole system, with the `document` action: `stories-story-map`, `ddd-bounded-context`, `clean-engineering-modules`, and `ux-ia` from the captured screens.
3. Specification: `stories-scenarios` with the old system's real values, and `ddd-model` for the domain interfaces the tests call.
4. Implementation, old system: `stories-acceptance-tests` for the stories, and `ddd-tactics` with the `document` action for the wrappers and stubs.
5. Implementation, new system: `clean-engineering-model` and `clean-engineering-code`, until the same tests pass. `bdd-development` for modules tested directly.
6. Hardening: `stories-hardening`, one card for each epic's walk, then the final run, walking and running old and new side by side.

## Tests
When they run, as the [planning guide](../planning.md#8-say-when-the-tests-run) says:
- The sandbox: `context-setup.smoke_test`, when the sandbox card is finished.
- Wrapping a boundary: its own story tests on the old system, once, when they are written. While writing them, run the one test being worked on.
- Moving a boundary: the same story tests on the new system, through the API, when its code is finished. The ones through the screens are listed.
- When a bot has finished all its boundaries, ask the person, then run its own boundaries' tests on old and new through the screens, and no others. Never after each boundary.
- Every boundary together runs on the cutover card, when the person asks for it.

## Checks
- **Must pass:** the sandbox, with nothing in it reaching a live system.
- The map, the model and the order the boundaries move in.
- Every step of the first boundary, both wrapped and moved.
- **Must pass:** each boundary's tests on the old system, before any new code for it.
- The stubs compared with the real contracts.
- Then once for each boundary moved. Money, access and data stay at every step.

## Rules
- Replace it the [strangler](../planning.md#replace-it-from-behind-the-interface-one-operation-at-a-time) way: one boundary at a time behind the domain interfaces, tested at the API in most cases and through the screens where the behaviour lives there.
- **The same story tests run on both systems.** Where the new one keeps the same screens and addresses, point the same wrapper at it. Where they change, write a new wrapper. The stories do not change.
- The old system's production code does not change. A failing test on it means the wrapper, the stub or the scenario is wrong.
- A test that fails on the new system means the new system is wrong. A bot may not change the story, the example or the stub to make it pass. It reports the difference.
- Cover what the old system refuses, gets wrong and must not call, as well as what works. These are what a rewrite loses first.
- Add no new behaviour. New features wait until the boundary has moved.
- Design the new code from the domain model, not from the old folders and not line by line.
- Data and backward compatibility are on every boundary's card.

## Change strategy when
- The old behaviour is wrong and nobody wants it kept: plan that boundary as a [new thin slice](new-thin-slice.md).
- The replacement is cancelled: the sandbox, the map and the tests carry on as [brownfield current state](brownfield-current-state.md).
- The old system cannot be run at all: [spike](spike-proof-of-concept.md), asking what it takes to run it.
