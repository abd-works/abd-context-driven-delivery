---
always_apply: true
supplements:
  stories: [story_map, scenarios, acceptance_tests, hardening]
  clean_engineering: [modules, model, code]
---

## Overview

The Performance overlay holds scenarios, stories and operations to the speed and memory targets the person sets, and proves each with a heavy budget test that records a measured fact on every commit. It is a supplement: it adds guidance and rules to the Stories and Clean Engineering fidelities its front matter names, at each stage. It puts its targets and measured facts on nodes those practices own: epics, stories, scenarios and their Then steps, and modules, classes and operations. Stories itself uses no metrics, and no pattern holds performance knowledge, so the overlay works the same whatever stack a project is built on. It is on in every session, and it adds nothing to a node that has no target written.

Targets and measured facts come from `harness/metrics`:
- A target is a limit of one measure type, speed or memory here, on one node.
- A measured fact is one figure of that type for that node on one commit, naming the machine and the dataset it was taken on.
- The rule is the one every measure type shares: the latest measured fact meets its node's target.

Measured facts are kept in the repository for good, one file for each commit measured under `.context/measured-facts/`, only ever added to. Two branches therefore never conflict over them. Figures are compared across commits; one figure per node per commit is enough, and repeated runs on one commit are not needed.

The overlay records on each node that holds a target:
- the target (`performance_target`);
- the latest fact the log keeps for it (`latest_measurement`);
- whether that fact is current (`measurement_is_current`);
- for a target missed, the operations behind it to profile (`operations_to_profile`).

Its checked rules read those facts, and validate judges the rest.

## Guidance

### List every edit combination first, and measure every cell

Before measuring anything, write the table of every edit combination of the practices and overlays the session has on, and hold the work to it. Earlier audits measured only story and code edits with DDD, UX and BDD switched off, so moving a module, moving a class to a new file, changing an aggregate, a screen or a spec were never measured, and nobody could see they were missing.

Work the table out from each practice's `model/schema.yaml`, and each overlay's schema for a practice, never from the edits you can think of. It has two kinds of cell:
- **An edit cell:** every node type the schemas declare, by every operation, made each way.
  - The operations are add, move, remove, and a change of each fact and relation the type declares.
  - The ways are by node tool and by hand, with the graph reading the file.
- **A refresh cell:** every relation that joins one practice's type to another's, changed while the graph holds both. Examples are a story's `shownOn` screen, a story's `invokes` operation, and a story map with its story test. Measure a combination of three or more practices, such as a class with its spec and its scenario, through each pair a relation joins, and list it as a cell of its own where no pair covers it.

Write the table to `.context/performance/edit-combinations.md`, one line per cell. Name each cell by the identity its measured facts are kept under, such as `edit/stories/story/change/name/node-tool` or `refresh/stories+ux/story/change/shownOn/by-hand`. Give each line a target, the latest figure, and a status. Then:
1. Ask the person for a target for each cell, such as `at most 0.3 s on dataset cdd-story-map`, and keep every target already set when you write the table again.
2. Measure each cell with a budget test that records the figure under the cell's identity.
3. Mark each cell met, missed, unmeasured or with no target from the measured fact log, and write the count of cells not yet met above the table.

The work is not done while any cell is not met. The table is the check you are held to, not a list of suggestions: a report that calls performance work finished names the count above the table, and that count is zero. A cell you add for a combination the schemas cannot show says why beside it.

### Name a target only where the risk is real

At Discovery, name a speed or memory target on an epic or a story only where a source shows the risk. Good sources are a slowdown someone measured, a dataset that grows, or a person who waited. A target nobody needed costs a budget test on every commit and teaches people to ignore the figure. Write the risk and its source in the story's description, such as "renaming a story took 2.8 s on the CDD story map (2026-12-11)".

### Put the figure in the scenario's Then step

At Specification, write the target as a figure in the Then step of the scenario that shows the behaviour, so the target lives in the node's own source and is read with it:

`*Then* the story is renamed on the map (target: speed at most 0.3 s on dataset cdd-story-map)`

Give every speed and memory target the dataset it is measured on, named so a budget test can build it again. A figure taken on a ten-line map says nothing about a 3,500-line one. An operation's target goes in its docstring, on a line of its own: `Target: memory at most 6 MB on dataset twenty-story-edits`.

### Prove each target with a heavy budget test

At Implementation, give each target a heavy budget test (`*_heavy_spec.py`, by the TDD supplement's tiers). The test:
- builds the dataset;
- times or sizes what the target names, through `harness/metrics`' `BudgetTest`;
- records one measured fact on the current commit, so the figure is compared across commits rather than run again on one.

Run it on each commit that changes the node's code, so `measurement-is-current` holds.

### Optimise only a missed target, from a profile

Change code for speed or memory only when a target is missed, and only where a profile shows the time or memory goes. When a scenario misses its target:
1. The overlay lists the operations behind its steps (`operations_to_profile`). Profile those with the tool the project's config chooses for the language (`code_measures.performance_tools` in `.context/config.json`, such as cProfile or pyinstrument, tracemalloc or memray for Python, `node --cpu-prof` or heap snapshots for TypeScript).
2. Record a measured fact on the operation the profile names.
3. Fix it, and name the profile in the commit.
4. Set the operation's target from the fixed figure, with a budget test of its own.

Never give operations a default target: a target on an operation nobody measured is a guess that fails for reasons nobody can act on.

### Raise a budget only on the person's word

A target is the person's, and only the person raises it. When they do, record their words as `raised_by` with the next fact measured against the looser target. A budget raised to make a test pass hides the slowdown the target was set to catch.

### Harden on a throwaway copy

At Hardening:
- Profile the release in full.
- Measure memory growth over many edits, such as twenty story edits against the graph worker, recorded as a memory fact.
- Sample a running server with a sampling profiler such as py-spy.

Do all of it on a throwaway copy of the server and its project, never the live one: a profiler slows the server for everyone using it, and a live server's figures change with whatever else it is doing.

## Shared rules

```yaml
alwaysApply: false
globs: "**/*_heavy_spec.py,**/*.story.test.md,**/*_story.test.md,**/story-map.md"
```

Whenever you set, measure or change a speed or memory target, or change code to make something faster or smaller. Follow these rules.

- **`every-edit-combination-measured`** — Write the table of every edit combination of the practices and overlays switched on, worked out from their schemas, to `.context/performance/edit-combinations.md` before measuring anything. Measure each cell against the target the person sets, and call the work done only when the count above the table is zero. An edit nobody listed is never measured, which is how moving a module, a class, an aggregate, a screen or a spec went unmeasured while story and code edits were tuned. Judged: a judge or a person reads the table's count and its unmeasured cells to decide.
- **`budget-raised-only-by-person`** — Loosen a target only on the person's word, recorded as `raised_by` with the next fact measured against it. The graph reports a target looser than the limit its latest fact was measured against when that fact records no person's word. A budget raised to make a test pass hides the slowdown it was set to catch. Checked: the graph decides this rule, and what it finds is a violation.
- **`optimisation-cites-profile`** — Make a change for speed or memory only against a missed target, and name in its commit the profile that showed where the time or memory went. A change made without a profile speeds up what nobody measured and often leaves the real bottleneck as it was. Judged: a judge or a person reads each change to decide.

## stories-story-map, clean-engineering-modules

Name targets at Discovery only where a source shows the risk, on the epic, story or module it is about.

### Rules

- **`target-only-where-risk-is-real`** — Name a speed or memory target only on an epic, story or module whose source shows a risk: a measured slowdown, a growing dataset, or a person who waited; write the source in its description. A target nobody needed costs a budget test on every commit and teaches people to ignore the figure. Judged: a judge or a person reads each target to decide.

## stories-scenarios

Put each target's figure in the Then step of the scenario that shows the behaviour, with its dataset.

### Rules

- **`target-names-its-dataset`** — Give every speed and memory target the dataset it is measured on: `(target: speed at most 0.3 s on dataset cdd-story-map)`. The graph reports a target with no dataset. A figure means nothing without the data it was taken on, and a budget test cannot build data nobody named. Checked: the graph decides this rule, and what it finds is a violation.

## stories-acceptance-tests, clean-engineering-code

Give each target a heavy budget test that records a measured fact on every commit, and optimise only a missed target, from a profile.

### Rules

- **`target-has-budget-test`** — Give every target a heavy budget test that records a measured fact for its node through `BudgetTest`. The graph reports a target the measured fact log holds no fact for. A target nothing measures is a wish, and it is found missed only when a person waits again. Checked: the graph decides this rule, and what it finds is a violation.
- **`latest-measurement-meets-target`** — Keep the latest measured fact of each target within its limit. The graph reports a target whose latest fact is past it, naming the figure, the limit and the commit, and lists the operations behind it to profile. A missed target left standing is a slowdown everyone now lives with. Checked: the graph decides this rule, and what it finds is a violation.
- **`measurement-is-current`** — Run a target's budget test again on each commit that changes the node's files. The graph reports a target whose latest fact was taken before a later commit changed them, naming that commit. A figure older than the code says nothing about how the code runs now. Checked: the graph decides this rule, and what it finds is a violation.
- **`measure-says-what-it-times`** — Make each budget test and profile say exactly what it times or sizes, from where to where, and on which dataset and machine, in its name or its fact. A figure whose start and end nobody knows cannot be compared with the next one. Judged: a judge or a person reads each to decide.

## stories-hardening

Profile the release in full and measure memory growth over many edits, on a throwaway copy of the server and never the live one.

### Rules

- **`profile-a-throwaway-copy`** — Profile, sample and measure memory growth on a throwaway copy of the server and its project, never the live server, and record each memory growth run as a memory fact. A profiler slows the live server for everyone on it, and its figures change with whatever else it is doing. Judged: a judge or a person reads each run to decide.
