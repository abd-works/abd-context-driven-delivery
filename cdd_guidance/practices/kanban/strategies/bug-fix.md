# Bug fix

**When it fits:** something that should work does not, and the right behaviour is known.

**Increment:** none. The defect belongs to a story an increment already delivered.

## Context
1. The steps, data and error text that show the defect, from whoever saw it.
2. A sandbox to reproduce it in, with a copy of the data and outside systems stubbed. Never reproduce it on the live system.
3. The story, scenario and tests that cover the behaviour today.

## Bots
| When | Bots |
|---|---|
| One defect | None. The lead fixes it |
| Several defects in one code area | One bot, fixing them in order |
| Defects in several code areas | One bot for each area, three at a time, and one review bot |

A bot is tactical when every one of its defects has a named failing case, and strategic otherwise.

## Cards
One card for each cause, not one for each symptom. Cut it to the smallest case that shows the defect.

## Practices
1. Reproduce it, then write the failing test, with one or both of:
   - `stories-acceptance-tests` when a story's scenario is broken;
   - `bdd-development` when the module already has BDD tests, or when no scenario reaches the defect.
2. Fix it: `clean-engineering-code`.
3. Correct what was wrong or missing in writing: `stories-scenarios`, and the story map only if the story changed.

## Tests
When they run, as the [planning guide](../planning.md#8-say-when-the-tests-run) says:
- The failing test: before the fix, to see it fail for the right reason, and after it.
- Then the unit specs and story tests of the code the fix changed, once.
- When only a heavy or end-to-end spec shows the defect, run that one example and no others.

## Checks
- What the defect is, before the fix, when there is any doubt.
- The corrected scenario and the fix, together.

## Rules
- Find the story the defect breaks before changing code. If no scenario covers it, that gap is part of the fix.
- The test must fail for the right reason first. Never weaken a test to make it pass.
- If the first fix fails, make the case smaller. Do not widen the change.

## Change strategy when
- The cause is unknown after about an hour: [spike](spike-proof-of-concept.md), asking what the cause is.
- The fix shows behaviour nobody wrote down: [brownfield current state](brownfield-current-state.md) for that area.
- The "defect" is really new behaviour: [new user story](new-user-story.md).
