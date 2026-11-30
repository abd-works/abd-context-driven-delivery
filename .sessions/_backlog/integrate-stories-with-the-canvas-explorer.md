# Integrate Stories With The Canvas Explorer

Part 1: a Test button on the design canvas's story explorer, and pass or fail shown on each scenario and step. Split on 2026-11-30. The stories already built (canvas comments answered through the knowledge graph, playing and navigating stories in the explorer, screens framed in the explorer) are recorded as done in the ticket cached-knowledge-graph-that-filters-never-rebuild. Running the Thens on the canvas and finding out what pml-web's `check_screen.cjs` does are queued as one card on that ticket's chat. Playing UI steps, packaged end-to-end results, stale labels, and editing the story map from the canvas and Story UI are in [Story Editor Improvements](story-editor-improvements.md). The full plan before the split is in git at commit 96e283b7d.

The other design canvas increments: [Sync Design Canvas With Production](sync-design-canvas-with-production.md), [Consistent Linked Model Rendering Across Formats](consistent-linked-model-rendering-across-formats.md).

## Epic: Build Design Canvas Screens

### Feature: Check Screens Against Their Scenarios

**Goal.** A person on the canvas presses Test and sees, for each scenario, whether what they are looking at behaves as the specs say.

**Done means.** Pressing Test on a scenario or a story shows pass or fail on each step, with the failing assertion's message.

**Depends on** the queued card that runs the Thens on the canvas: today the canvas fixtures record Givens only (`canvas-fixtures.ts` discards each `it()` body and `build-canvas-fixtures.mjs` makes `expect` a no-op), so there is nothing for the button to run until that card is done.

**What needs testing** depends on the screen's state from Sync Design Canvas With Production: an attached screen runs the same code Playwright already tested, so the useful question is whether its bundle matches a passing run; a detached screen is the real risk, because its behaviour differs from production by design.

**Limits.** A canvas cannot start local processes, so the button runs only what is in the page. Page state does not persist, so results vanish on reload unless written to the `db` capability, whose rule on this canvas is `write: admin`; whether a viewer's page can write there is unverified.

**Open question.** The story map moves the story explorer into the Story UI app (epic Explore Stories In Story UI). If the explorer moves first, the button moves with it.

#### Story: Test A Scenario From The Explorer
- Add a Test button to the explorer panel, for each scenario and each story, which runs that scenario's steps through the story host that runs Thens.

#### Story: Mark Each Explorer Scenario Passed Or Failed
- Show a pass mark, a fail mark or "no result" on each explorer scenario, and pass or fail on each step with the failing assertion's message.
