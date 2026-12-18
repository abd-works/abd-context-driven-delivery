# New initiative, no settled architecture

**When it fits:** a new product or a large new area, with briefs and rough requirements but no map and no architecture.

**Increment:** one for the spine, then one for each thin slice after it.

## Context
1. `partition` the briefs, notes and rough requirements, with Stories, DDD and Clean Engineering, so each story traces to its exact words.
2. `grill` the person on what the documents leave open.
3. List each outside system the product must reach, and whether there is a test account for it.

## Bots
| When | Bots |
|---|---|
| Discovery | Three: one writes the story map, one researches similar products, one researches technology choices |
| The spine | One bot |
| Cross-cutting concerns | One bot, one concern at a time |
| The rest | One bot for each epic, three at a time, and one review bot |

The spine is the simplest flow that goes through every layer. Nobody else writes code until it works: every later bot copies its structure.

## Cards
1. The whole story map, wide and shallow, with an increment for the spine and one for each thin slice.
2. The spine: one story, end to end.
3. One card for each cross-cutting concern on top of it: sign-in, then stored data, then running it.
4. The rest by business value. Cut only the next three epics into stories.
5. Last, hardening: one card for each epic's walk of the increment's scenarios by hand, the AI walking each scenario and then the person walking it from the numbered list the AI hands them, then one card for the final run, exploratory testing and then the regression run of every story test, as Stories hardening's Guidance says.

## Practices
1. Discovery: `stories-story-map`, `clean-engineering-modules`, `ddd-bounded-context`, `ux-ia`.
2. Specification: `stories-scenarios`, `clean-engineering-model`, `ddd-model`, `ux-mockup`.
3. Implementation: `stories-acceptance-tests`, `clean-engineering-code`, `ux-front-end-code`, with a pattern overlay once the stack is chosen.
4. Hardening: `stories-hardening`, one card for each epic's walk, then the final run, before the first release.

## Tests
When they run, as the [planning guide](../planning.md#8-say-when-the-tests-run) says:
- The spine: its story test, when the spine is finished. It is started for real once, for the person to see.
- Each later card: the story tests of its stories and the unit specs of the code it changed.
- Heavy and end-to-end specs: listed as cards finish. When a bot has finished all its cards, ask the person, then run those of the changed code only.

## Checks
- Each epic's words and actors, during Discovery.
- Every step of the spine.
- The module boundaries after the spine, before more bots start.
- Then once for each card.

## Rules
- Let the architecture grow from the spine. Do not design all of it first.
- When the spine teaches something that changes later cards, change those cards before going on.
- Record each choice of technology as a decision (`session.write_cdr`).

## Change strategy when
- An outside system turns out to be the main doubt: [proprietary technology risk](new-initiative-proprietary-technology-risk.md).
- The doubt is whether people want it: [business or user experience risk](new-initiative-business-user-experience-risk.md).
