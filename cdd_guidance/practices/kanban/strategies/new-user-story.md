# New user story

**When it fits:** one to three stories inside a solution that already has its story map, scenarios and model.

**Increment:** the one being worked. Add each story to it.

## Context
In hand already: the story map, the neighbouring scenarios, the model and `corrections.log`. Read them first. A document that comes with the story is read whole; nothing is captured.

## Bots
None. The lead works the stories itself, one after another, and the person reviews each one.

## Cards
One card for each story, all queued at once. Its first step adds the story to the story map and to the increment. A change to a single scenario step is one card: step, failing test, code.

## Practices
1. Discovery: `stories-story-map`, to add the story to the map under the sub-epic it belongs to. Nothing else in Discovery.
2. Specification: `stories-scenarios`. Add `ddd-model` or `clean-engineering-model` when a class gains or loses an operation, and `ux-mockup` when a screen changes.
3. Implementation: `stories-acceptance-tests`, then `clean-engineering-code`, with `ux-front-end-code` when a screen changes. TDD throughout.

## Tests
When they run, as the [planning guide](../planning.md#8-say-when-the-tests-run) says:
- Each story: its own story test and the unit specs of the code it changed, when the story is finished.
- Heavy and end-to-end specs: after the last story, ask the person, then run those of the changed code only.

## Checks
- The story's name and place on the map, and its scenarios, before any code.
- The finished story, working, once its tests pass.

## Rules
- Read the story map, the neighbouring scenarios and `corrections.log` first, and use the words already there.
- Extend an existing story openly. Never write a second version of it beside the first.

## Change strategy when
- The map itself has to be rearranged, or there are more than about four stories: [new thin slice](new-thin-slice.md).
- The code it touches has no scenarios or tests: [brownfield current state](brownfield-current-state.md), for that area only.
