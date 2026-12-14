---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Hold Nodes To Measured Targets

Story map: [Hold Nodes To Measured Targets](../../../../.context/story-map.md#e-hold-nodes-to-measured-targets). Session performance-overlay.

**Evidence mode.** Every scenario here is *Intended*: it comes from the design agreed with the person on 2026-12-14 for measuring nodes, and `harness/metrics` is written to it. The figures are real ones from that week: a story rename went from 2.8 s to 0.17 s (`harness/graph/story_map_budgets_heavy_spec.py`), and the graph worker grew 84 MB over 20 edits before its fix and 6 MB after.

### Domain terms

- ++target++ — a limit of one measure type on one node, set by the person in the node's own source, such as `(target: speed at most 0.3 s on dataset cdd-story-map)` in a scenario's Then step.
- ++measured fact++ — one figure of one measure type for one node on one commit; a speed or memory fact also names the machine and the dataset.
- ++measure type++ — speed, memory, complexity, size, coupling, cohesion, duplication, maintainability or reuse, each with its unit and whether a lower figure is better.
- ++path identity++ — the node's path in the graph, such as `author-story-maps/build-expand-rearrange-and-plan-story-map/rename-story/rename-a-story/then-1`, which names it whatever its words say.
- ++measured fact log++ — the facts kept in the repository, one JSON Lines file for each commit measured under `.context/measured-facts/`.

> In steps: the rename step is the node at the path identity `author-story-maps/build-expand-rearrange-and-plan-story-map/rename-story/rename-a-story/then-1`, whose Then step reads "the story is renamed on the map (target: speed at most 0.3 s on dataset cdd-story-map)". The commits are ++c1++, ++c2++ and ++c3++, oldest first.

## Examples

### commits

| commit | after | changes the rename step's files |
| --- | --- | --- |
| ++c1++ | (first) | yes |
| ++c2++ | c1 | no |
| ++c3++ | c2 | yes |

### measured facts

| node | type | figure | commit | machine | dataset |
| --- | --- | --- | --- | --- | --- |
| rename step | speed | 2.8 s | c1 | jeff-laptop | cdd-story-map |
| rename step | speed | 0.17 s | c2 | jeff-laptop | cdd-story-map |

## Story: [Record Measured Fact For Commit](#map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/record-measured-fact-for-commit)

#### Scenario: Record a speed fact for the commit it measured

*Given* the measured fact log holds no fact
*When* a budget test records 0.17 s of speed for the rename step on commit c2, on machine jeff-laptop and dataset cdd-story-map
*Then* the log holds one fact naming the rename step's path identity, speed, 0.17 s, commit c2, machine jeff-laptop and dataset cdd-story-map

#### Scenario: Refuse a second figure for the same node on one commit

*Given* the log holds the 0.17 s speed fact of the rename step on commit c2, machine jeff-laptop, dataset cdd-story-map
*When* a budget test records 0.19 s for the same step, type, machine and dataset on commit c2
*Then* the record is refused with FactAlreadyRecorded naming the step's path identity and commit c2, and the log still holds 0.17 s

#### Scenario: Keep a figure of another dataset on the same commit

*Given* the log holds the 0.17 s speed fact of the rename step on commit c2 for dataset cdd-story-map
*When* a budget test records 0.05 s for the same step on commit c2 for dataset ten-story-map
*Then* the log holds both facts

## Story: [Keep Measured Facts In Repository](#map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/keep-measured-facts-in-repository)

#### Scenario: Write each commit's facts to its own file

*Given* the log holds the rename step's facts on commits c1 and c2
*When* the log's folder is listed
*Then* it holds `.context/measured-facts/c1.jsonl` and `.context/measured-facts/c2.jsonl`, each one line

#### Scenario: Read the facts back across commits in commit order

*Given* the log holds the rename step's facts on commits c1 and c2
*When* the facts of the rename step's speed are read
*Then* they are 2.8 s on c1 then 0.17 s on c2, and the latest is 0.17 s on c2

#### Scenario: Refuse a line the log cannot read

*Given* the measured fact log's file for commit c2 holds a line cut off part way, `{"node": "rename step", "figure":`
*When* the facts of the rename step's speed are read
*Then* the read is refused with MeasuredFactLogUnreadable naming `.context/measured-facts/c2.jsonl` and line 1

## Story: [Check Latest Fact Against Node Target](#map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/check-latest-fact-against-node-target)

#### Scenario: Pass a target the latest fact meets

*Given* the rename step's target is speed at most 0.3 s on dataset cdd-story-map
  *And* the log holds 2.8 s on c1 and 0.17 s on c2
*When* the target is checked
*Then* it is met by 0.17 s on c2

#### Scenario: Miss a target the latest fact is past

*Given* the rename step's target is speed at most 0.3 s on dataset cdd-story-map
  *And* the log holds 2.8 s on c1 alone
*When* the target is checked
*Then* it is missed, naming 2.8 s, the limit 0.3 s and commit c1

#### Scenario: Meet a target where a higher figure is better

*Given* a module's target is maintainability at least 20
  *And* the log holds a maintainability figure of 35 for the module on c2
*When* the target is checked
*Then* it is met by 35 on c2

#### Scenario: Say a target has no measured fact yet

*Given* the rename step's target is speed at most 0.3 s on dataset cdd-story-map
  *And* the log holds no fact for the rename step
*When* the target is checked
*Then* it is not measured

## Story: [Report Stale Measurement](#map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/report-stale-measurement)

#### Scenario: Call a fact current when no later commit changed the node's files

*Given* the log holds 0.17 s on c2 for the rename step
  *And* the history is c1, c2, and no commit after c2
*When* the target is checked
*Then* the measurement is current

#### Scenario: Call a fact stale when a later commit changed the node's files

*Given* the log holds 0.17 s on c2 for the rename step
  *And* commit c3, after c2, changes the rename step's files
*When* the target is checked
*Then* the measurement is stale, naming commit c3
