# UX context — Story Demo shell (Manage Character Sheet)

Optional notes not shown on screens. Locked from the grill (`grill-answers.md`).
Primary sketch: `story-runner-sketch.md` (themes; ce → bdd → ux).

## Invariants (by concern)

**Shell**
- `StoryDemoFrame` LEFT + `ExplorerFrame` RIGHT (epic → story → scenario → steps).
- Two modes of the same shell: **Play** and **Interactive** (separate screens in the sketch).
- UX Story Demo submodule: `StoryDemoPage` / `StoryDemoFrame` / `ExplorerFrame` / `StoryDemoControl`.
  Plain `Screen` / `Control` stay product UX: a `Control` may carry `bound_field`, but only a `StoryDemoControl` runs the steps of its interactions' When→Then pairs (`story_steps`, written from those pairs).
- `PlayDualRunner` lives under UX `story-demo/play-dual-runner/`.

**Play**
- `PlayDualRunner.collect(create{Story}Story, mode)` then `start` / `playNext`.
- Same step `fn`s as node tests; story declares GWT only — runner owns `steps[]`.
- **Only explorer Play next invokes Play** — product `StoryDemoControl`s are not triggered.
- After each `playNext`: `step.fn()` → `StoryDemoFrame.bind(expose())` via `bound_field` → emphasize via the steps of its interactions' pairs (`data-story-steps`) → if Then, `ThenFeedback`.
- Stories mode wiring as is: `create{Story}Story(mode)`; `helper.given*({ mode })` only inside step fn bodies.

**Paint vs Then**
- `StoryDemoFrame.bind(snapshot)` — controls update from `bound_field`, once for each snapshot; they do not own domain.
- `ThenFeedback` → Explorer mark/message + `StoryDemoFrame.tintFailed` — peer to paint.
- Emphasize: explorer owns step list; `StoryDemoFrame` matches the steps of the control's pairs to the current step by path.

**StoryDemoControl fields**
- `bound_field` — what to display from expose.
- `interactions[]` — each carries out one When→Then pair: its When is the trigger (click/hover/drag/…), its Thens the effect; the pairs' steps are what this control emphasizes in Play and which When `fn` it runs in Interactive. Product controls do not call `playNext`.

**Interactive**
- Same `StoryDemoFrame`; Given already applied.
- `StoryDemoControl.Interaction` → its pair's `whenStep` → `whenStep.fn()` → bind.
- Control does **not** call `helper.given*` — that stays inside the When fn. No ThenFeedback. No `playNext`.

**Product**
- Updating an Ability rank leaves the Character sheet consistent.

## Notes

- Fidelity: **mockup** — greybox; Play, emphasize, Then fail message/tint visible; no brand.
- Demo subject: Manage Character Sheet — Create Character · Update Ability Rank.
- Product IA for the sandbox epic: `sandbox/play-core-mechanics/.context/` (a local sandbox, not in this repository).
- Implemented: UX `story-demo/` (shell + `play-dual-runner/`); `StoryDemoControl` in `practices/ux/model` + its HTML data attributes; the JS builds each control back from those attributes (`StoryDemoControl.fromElement` in `story-demo/control.js`). Engagement shell under sandbox.

## Same folder

- `story-runner-sketch.md` — **primary** Story Demo sketch (integrated)
- `ux-model-sketch.md` — plain Control + StoryDemoControl (an earlier sketch: steps are now reached through interactions' pairs)
