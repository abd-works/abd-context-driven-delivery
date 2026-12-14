---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Hold Work To Performance Targets

Story map: [Hold Work To Performance Targets](../../../../.context/story-map.md#e-hold-work-to-performance-targets). Session performance-overlay.

**Evidence mode.** Every scenario here is *Intended*: it comes from the design agreed with the person on 2026-12-14, and the Performance overlay (`cdd_guidance/practices/performance/`) is written to it. Naming a target where the risk is real is the agent following the overlay's Discovery guidance, which the validate prompt judges; the rest the graph checks.

### Domain terms

- ++Performance overlay++ — the practice supplement that puts speed and memory targets on scenarios, stories and operations, chosen as an overlay for a session.
- ++target notation++ — how a target is written in a node's own source: `(target: speed at most 0.3 s on dataset cdd-story-map)` in a Then step, or `Target: memory at most 6 MB on dataset twenty-story-edits` in an operation's docstring.
- ++budget test++ — a heavy spec that times or sizes what a target names and records one measured fact for its node on the current commit.
- ++raised by++ — the person's word for loosening a target, recorded with the fact measured against the looser target.

> In steps: the rename scenario is *Rename a story* of the story *Rename Story*, whose Then step is the rename step. The project holds the CDD story map, dataset cdd-story-map.

## Story: [Name Performance Target Where Risk Is Real](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/name-performance-target-where-risk-is-real)

#### Scenario: Name a target on a story whose source shows a slowdown

*Given* the session has the Performance overlay on
  *And* the source records that renaming a story took 2.8 s
*When* the agent generates stories-story-map
*Then* the instructions it follows tell it to name the ++[rename target](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/put-target-figure-in-scenario-then-step/rename-target)++ on Rename Story and on no story whose source shows no risk

## Story: [Put Target Figure In Scenario Then Step](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/put-target-figure-in-scenario-then-step)

### Examples

#### target

| target | example | written in | type | limit | dataset |
| --- | --- | --- | --- | --- | --- |
| target | rename target | the rename step: "the story is renamed on the map (target: speed at most 0.3 s on dataset cdd-story-map)" | speed | 0.3 s | cdd-story-map |
| target | target with no dataset | the rename step: "the story is renamed on the map (target: speed at most 0.3 s)" | speed | 0.3 s | (none) |
| target | raised rename target | the rename step: "the story is renamed on the map (target: speed at most 0.5 s on dataset cdd-story-map)" | speed | 0.5 s | cdd-story-map |
| target | worker memory target | the docstring of `GraphWorker.edit`: "Target: memory at most 6 MB on dataset twenty-story-edits" | memory | 6 MB | twenty-story-edits |
| target | no target | the rename step: "the story is renamed on the map" | (none) | (none) | (none) |

#### Scenario: Read a target from a Then step onto its node

*Given* the session has the Performance overlay on
*When* the agent writes the ++[rename target](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/put-target-figure-in-scenario-then-step/rename-target)++ into the rename step
*Then* the rename step's node holds the ++[rename target](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/put-target-figure-in-scenario-then-step/rename-target)++, speed at most 0.3 s on dataset cdd-story-map

#### Scenario: Read a memory target from an operation's docstring

*Given* the session has the Performance overlay on
*When* the agent writes the line "Target: memory at most 6 MB on dataset twenty-story-edits" into the docstring of the operation `GraphWorker.edit`
*Then* the operation's node holds the ++[worker memory target](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/put-target-figure-in-scenario-then-step/worker-memory-target)++, memory at most 6 MB on dataset twenty-story-edits

#### Scenario: Leave a step with no target notation alone

*Given* the session has the Performance overlay on
*When* the agent writes the rename step as "the story is renamed on the map", with no target notation
*Then* the step's node holds ++[no target](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/put-target-figure-in-scenario-then-step/no-target)++

## Story: [Refuse Target Without Dataset](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/refuse-target-without-dataset)

#### Scenario: Report a speed target that names no dataset

*Given* the rename step holds the ++[target with no dataset](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/put-target-figure-in-scenario-then-step/target-with-no-dataset)++
*When* Claude Code validates stories-scenarios with the Performance overlay on
*Then* `target-names-its-dataset` reports the rename step: its speed target names no dataset to measure on

## Story: [Record Speed Fact On Each Commit](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/record-speed-fact-on-each-commit)

#### Scenario: Record the timed figure as a fact on the current commit

*Given* the rename step holds the ++[rename target](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/put-target-figure-in-scenario-then-step/rename-target)++
  *And* the checkout is at commit c2 on machine jeff-laptop
*When* the budget test times a rename at 0.17 s
*Then* the measured fact log holds 0.17 s of speed for the rename step on c2, machine jeff-laptop, dataset cdd-story-map
  *And* the budget test answers that the target is met

#### Scenario: Fail the budget test when the figure misses the target

*Given* the rename step holds the ++[rename target](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/put-target-figure-in-scenario-then-step/rename-target)++
*When* the budget test times a rename at 2.8 s
*Then* the fact of 2.8 s is still recorded
  *And* the budget test answers that the target is missed by 2.5 s

## Story: [Report Target Without Budget Test](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/report-target-without-budget-test)

#### Scenario: Report a target no fact was ever recorded for

*Given* the rename step holds the ++[rename target](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/put-target-figure-in-scenario-then-step/rename-target)++
  *But* the measured fact log holds no fact for the rename step
*When* Claude Code validates stories-acceptance-tests with the Performance overlay on
*Then* `target-has-budget-test` reports the rename step: no budget test has recorded its speed

#### Scenario: Pass a target a budget test has recorded

*Given* the rename step holds the ++[rename target](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/put-target-figure-in-scenario-then-step/rename-target)++
  *And* the log holds 0.17 s for the rename step on c2
*When* Claude Code validates stories-acceptance-tests with the Performance overlay on
*Then* `target-has-budget-test` reports nothing for the rename step

## Story: [Refuse Target Raised Without Person](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/refuse-target-raised-without-person)

#### Scenario: Report a target looser than the last one measured against

*Given* the log holds 0.17 s for the rename step on c2, measured against a limit of 0.3 s
  *And* the rename step now holds the ++[raised rename target](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/put-target-figure-in-scenario-then-step/raised-rename-target)++
  *But* no fact records who raised it
*When* Claude Code validates stories-scenarios with the Performance overlay on
*Then* `budget-raised-only-by-person` reports the rename step: its limit went from 0.3 s to 0.5 s with no person's word recorded

#### Scenario: Pass a raise the person's word is recorded for

*Given* the rename step holds the ++[raised rename target](#deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/put-target-figure-in-scenario-then-step/raised-rename-target)++
  *And* the log holds 0.4 s for the rename step on c3, measured against 0.5 s, raised by "the person, 2026-12-15: renames of 5,000-line maps may take 0.5 s"
*When* Claude Code validates stories-scenarios with the Performance overlay on
*Then* `budget-raised-only-by-person` reports nothing for the rename step
