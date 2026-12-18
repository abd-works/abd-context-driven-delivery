# Bug fix

**When it fits:** something that should work does not, or is too slow or uses too much memory, and the right behaviour is known.

**Increment:** none. The defect belongs to a story an increment already delivered.

**Before a second card:** stop cutting. Gather every defect known in this area, group them into themes and find the root cause of each, as Cards says, then cut one card for each cause and fold the symptom cards into it; a card cut for each symptom fixes the same cause again and again.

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

With two or more defects, or a second one in an area just fixed, find the causes before cutting any card that changes code. Fixing each one as it appears (whack-a-mole) leaves the cause in place, so the next failure comes from the same spot and each fix makes the code harder to follow.

1. **Gather** every failure known in the area: the queue, the Backlog, the logs, the judges' reports and the defects already fixed there.
2. **Group them into themes.** A theme is one plain sentence saying what goes wrong in all of them, such as "an edit to one format marks the others as written". Group by what goes wrong, not by screen or file.
3. **Find the root cause of each theme.** Reproduce two of its failures and follow each to the line where it starts. For slowness or memory, take the cause from a profile, never from a guess. It is the root cause when it explains every failure in the theme; a failure it does not explain goes to another theme.
4. **Predict one more failure** the cause should produce, and try it. When it fails as predicted, the cause is right; when it does not, look again.
5. **Cut one card for the cause**, listing the failures it should end. Its tests are those failures. Fix it where it starts, not in each place it shows.

Only a failure that is losing work now is stopped before its cause is known, and the card for the cause stays open.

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
- When a second fix in one place does not hold, or a fix brings out a new failure beside it, stop fixing. The cause is still there, or the design is wrong: go back to the themes, and take a design change to whoever leads the work.

## Change strategy when
- The cause is unknown after about an hour: [spike](spike-proof-of-concept.md), asking what the cause is.
- The fix shows behaviour nobody wrote down: [brownfield current state](brownfield-current-state.md) for that area.
- The "defect" is really new behaviour: [new user story](new-user-story.md).
