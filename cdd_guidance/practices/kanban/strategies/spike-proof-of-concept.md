# Spike or proof of concept

**When it fits:** one technical or design question must be answered before the plan can go on.

**Increment:** none. A spike delivers an answer, not stories.

## Context
1. What is already known about the question, and where it says so. `partition` long documents, such as a vendor's guide.
2. A sandbox for each answer being tried, of its own.

## Bots
| When | Bots |
|---|---|
| One way to try | One bot |
| Two or three rival answers | One bot for each answer, at the same time |

Rival bots get the same question and the same test of success, and each works in its own worktree. Doing the same work at once is right here, because only one result is kept.

## Cards
1. The question, what would answer it, and how long to spend.
2. One card for each answer being tried.
3. The decision.

## Practices
As few as possible: plain code or a `ux-mockup`, run for real. No model and no story map. TDD's real end-to-end run matters here; unit tests do not.

## Tests
When they run, as the [planning guide](../planning.md#8-say-when-the-tests-run) says:
- The spike's own real run, as often as the question needs. It is the work.
- No unit specs, and no tier of the project's tests, because spike code is thrown away.

## Checks
- The question, before any code.
- The answer. The person judges what was learned, not the code.

## Rules
- The result is a decision, written down: what was learned, what it makes possible, and which strategy comes next. Keep it as a decision record (`session.write_cdr`) when it is hard to reverse.
- Spike code is thrown away. It is never merged unless a later strategy takes it through the full path.
- Stop when the time is spent, even without an answer, and say what is still unknown.

## Change strategy when
It always ends by naming the next strategy.
