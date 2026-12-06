# Coverage themes — release after v1.2.1, second round (2026-12-05)

**Status:** proposed 2026-12-05. The person added theme 6 (performance); themes 1–5 are as proposed in the release analysis.

The first round for this release is in `round-2026-11-27/`. It found 46 defects, and its final report is `round-2026-11-27/reports/final-report.md`.

## Scope

The six tickets in the board's Hardening column, and what their changes reach. There are 911 commits since v1.2.1.

- **In scope:** every-view-reads-the-knowledge-graph, comment-on-violations-and-tickets-from-the-board, group-members-by-concept-in-the-knowledge-graph, story-explorer-class-boxes-docked-below-with-examples.
- **Out of scope:** sync-design-canvas-with-production (analysis only, no code) and ux-map-in-the-graph-s-json-format-rendered-whole-in-canvas-mode (implementation not started). They have nothing to test, and they leave Hardening before the release.

## 1. Board comments reach the right file and chat

**Ticket:** comment-on-violations-and-tickets-from-the-board.
**Practice:** Stories hardening.
**Evidence:** the ticket is merged, and its session folder holds only a log, with no exploratory testing. Comments travel across three boundaries (board, chat bar, agent), and the files they name change under them.

## 2. Every view agrees with the graph after the first round's fixes

**Ticket:** every-view-reads-the-knowledge-graph.
**Practice:** Stories hardening.
**Evidence:** its own round found 37 defects across 6 themes, and `round-2/` lists more. Many fixes landed together on one branch, which merged hardening/story-map-and-install. Nobody has retested the whole set together on main.

## 3. Concept groups survive every format

**Ticket:** group-members-by-concept-in-the-knowledge-graph.
**Practice:** BDD hardening.
**Evidence:** the ticket's own file says that code formats did not yet write `// concept` groups when it began. One commit on its branch is still not merged into main.
**The person asked (2026-12-05) to test two cases in particular:**
- a model or code with no concepts at all: classes written before grouping existed, every member and no `// concept` line;
- members that fit no concept: a member left outside every group, or placed before the first concept line.

The question for both is what happens to them on every read, render and validate: whether they are kept and where, whether they are moved or lost, and whether the rule reports them.

## 4. Class boxes dock, open side by side, and filter examples

**Ticket:** story-explorer-class-boxes-docked-below-with-examples.
**Practice:** Stories hardening.
**Evidence:** this is a UX change in the story explorer with many rules about placement, width, chaining and filtering. Its session folder holds no exploratory testing.

## 5. Install and release

**Area:** cross-cutting (harness/installation, harness/release).
**Practice:** BDD hardening.
**Evidence:** two defects were found on 2026-12-05 outside any test tier:
- A plain install wrote into pml-web's `.claude` because the installer had saved that folder as its last install (fixed in 5451e1e9e).
- The `/release` command stayed stale after a repin.

The release steps also changed today (989ff0ba5).

## 6. Performance: opening the board, the Files app and every part of the repository

**Area:** cross-cutting (space/kanban board, Files app and file viewer, harness/graph loads).
**Practice:** BDD hardening.
**Evidence:**
- The person reports slowness opening the board, the file viewer, and parts of the repository.
- On 2026-12-05 a fresh load of this repository's graph took 329 seconds.
- The graph holds about 41,700 Clean Engineering nodes and 17,400 BDD nodes.
- No tier holds a time budget for opening the board or a file. `slow-call.spec.ts` checks only that a slow call shows progress.
