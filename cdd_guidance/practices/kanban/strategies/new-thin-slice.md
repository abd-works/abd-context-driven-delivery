# New thin slice

**When it fits:** about five to fifteen stories that cut across features or layers of an existing solution, such as a new role, integration or kind of screen.

**Increment:** one new increment for the slice, named for what it lets someone do, such as "Pay By Invoice". It holds every story of the slice.

## Context
1. Read the story map, the module cards and the models of each area the slice crosses.
2. `partition` any new documents the slice brings, such as a brief or an API guide.
3. `session.set_up_areas`, so the knowledge graph covers the areas the slice changes, uses and affects.

## Bots
| When | Bots |
|---|---|
| Discovery | One bot for the whole slice |
| First story | The same bot, all the way to working code |
| The rest | One bot for each epic, three at a time, and one review bot |

Two epics that change the same module go to one bot. The discovery bot keeps the first epic, because it already knows it.

## Cards
1. Extend the story map, create the slice's increment (`story-map.new_increment`) and add each of its stories to it (`increment.add_story`), in the order they are built, as one card. No later card starts before this one is done.
2. The first story, end to end, alone.
3. The rest of the first epic, as one card.
4. One card for each later epic, cut into stories only when its turn comes.
5. Last, hardening: one card for each epic's walk of the increment's scenarios by hand, the AI walking each scenario and then the person walking it from the numbered list the AI hands them, then one card for the final run, exploratory testing and then the regression run of every story test, as Stories hardening's Guidance says.

Every card names the increment and the stories of it that it delivers.

## Practices
1. Discovery: `stories-story-map`. Add `ux-ia` when screens are added, `clean-engineering-modules` when modules are.
2. Specification: `stories-scenarios`, `clean-engineering-model`, `ux-mockup`. Add `ddd-model` for new business concepts.
3. Implementation: `stories-acceptance-tests`, `clean-engineering-code`, `ux-front-end-code`.
4. Hardening: `stories-hardening`, one card for each epic's walk, then the final run, across the slice.

## Tests
When they run, as the [planning guide](../planning.md#8-say-when-the-tests-run) says:
- Each card: the story tests of its stories and the unit specs of the code it changed.
- Heavy and end-to-end specs: listed as cards finish. When a bot has finished all its cards, ask the person, then run those of the changed code only.
- The first story is proven end to end by its story test. It does not start the end-to-end tier.

## Checks
- The increment: its name, its stories and their order, on the map.
- Every step of the first story.
- Then once for each card.

## Rules
- A story found along the way is added to the map and to this increment, or to a later one the person agrees to. A story in no increment is tracked by nobody.
- The slice is finished when every story of its increment is.
- Every slice goes through screen, logic and storage. A slice that is only one layer proves nothing.
- Once the next epic's stories are known, its scenarios can be written while the last epic is still being coded.

## Change strategy when
- The first story shows the architecture cannot carry the slice: [spike](spike-proof-of-concept.md), then come back.
- The existing code turns out to be unmapped: [brownfield current state](brownfield-current-state.md) for that area first.
