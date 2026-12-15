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
- A measured fact is one figure of that type for that node on one commit, naming what was measured, by its product's generic name and never a computer's, since facts are committed for good, and the dataset it was taken on. `graph.return_nodes` and the explorer show the latest facts of a node among its metrics.
- The rule is the one every measure type shares: the latest measured fact meets its node's target.

Measured facts are kept in the repository for good, one file for each commit measured under `.context/measured-facts/`, only ever added to. Two branches therefore never conflict over them. Figures are compared across commits; one figure per node per commit is enough, and repeated runs on one commit are not needed.

The overlay records on each node that holds a target:
- the target (`performance_target`);
- the latest fact the log keeps for it (`latest_measurement`);
- whether that fact is current (`measurement_is_current`);
- for a target missed, the operations behind it to profile (`operations_to_profile`).

Its checked rules read those facts, and validate judges the rest.

## Guidance

### List every combination first, and measure every cell

Before measuring anything, write the table of every combination the solution's performance depends on, and hold the work to it. Performance work that measures only the operations someone remembers leaves the rest unmeasured, and nobody can see what is missing until a person waits on it.

Work the table out from what the solution itself declares: its domain model, its operations, and its entry points. Never work it out from the cases that come to mind. Each cell is one combination of these:
- **What is acted on:** every kind of thing the solution keeps, such as each entity, record, document or file type in its domain model.
- **The operation:** every operation on it. These are create, read, list or search, change of each field and each relationship, move or reorder, and delete, with the bulk forms the solution offers, such as import, export or many at once.
- **The way in:** every way the operation is reached, such as each screen, API, command line, scheduled job and message consumer. Include a change made outside the product that it must pick up, such as a file edited by hand or a row written by another system.
- **The size:** each dataset that matters, from empty through typical to the largest the solution must handle. Measure memory growth over many repeats of the operation, not only one run.
- **The parts touched together:** an operation that crosses modules, services, stores or caches is a cell for that combination of parts. So is one part changing while another holds a copy of it, such as a cache, a search index, a read model or a screen left open.

Write the table to `.context/performance/combinations.md`, one line per cell. Name each cell by the identity its measured facts are kept under, its parts joined in order, such as `order/change-shipping-address/api/ten-thousand-orders`. Give each line a target, the latest figure, and a status. Then:
1. Ask the person for a target for each cell, such as `at most 0.3 s on dataset ten-thousand-orders`, and keep every target already set when you write the table again.
2. Measure each cell with a budget test that records the figure under the cell's identity.
3. Mark each cell met, missed, unmeasured or with no target from the measured fact log, and write the count of cells not yet met above the table.

The work is not done while any cell is not met. The table is the check you are held to, not a list of suggestions: a report that calls performance work finished names the count above the table, and that count is zero. Leave a combination out only when the solution cannot reach it, and say why beside it, so the person can tell an impossible case from a forgotten one.

### Name a target only where the risk is real

At Discovery, name a speed or memory target on an epic or a story only where a source shows the risk. Good sources are a slowdown someone measured, a dataset that grows, or a person who waited. A target nobody needed costs a budget test on every commit and teaches people to ignore the figure. Write the risk and its source in the story's description, such as "searching the catalogue took 4 s once it held 50,000 products (support ticket, 2026-03-02)".

### Put the figure in the scenario's Then step

At Specification, write the target as a figure in the Then step of the scenario that shows the behaviour, so the target lives in the node's own source and is read with it:

`*Then* the customer sees the matching products (target: speed at most 0.3 s on dataset fifty-thousand-products)`

Give every speed and memory target the dataset it is measured on, named so a budget test can build it again. A figure taken on ten records says nothing about fifty thousand. An operation's target goes in its doc comment, on a line of its own: `Target: memory at most 6 MB on dataset two-hundred-order-imports`.

### Prove each target with a heavy budget test

At Implementation, give each target a budget test in the slow tier of the TDD supplement, the tier that runs real resources. The test:
- builds the dataset;
- times or sizes what the target names, through `harness/metrics`' `Measurements`;
- records one measured fact on the current commit, so the figure is compared across commits rather than run again on one.

Run it on each commit that changes the node's code, so `measurement-is-current` holds.

### Optimise only a missed target, from a profile

Change code for speed or memory only when a target is missed, and only where a profile shows the time or memory goes. When a scenario misses its target:
1. The overlay lists the operations behind its steps (`operations_to_profile`). Profile those with the profiler the project chooses for its language in `.context/config.json`, such as a sampling profiler for time and a heap profiler or allocation tracer for memory.
2. Record a measured fact on the operation the profile names.
3. Fix it, and name the profile in the commit.
4. Set the operation's target from the fixed figure, with a budget test of its own.

Never give operations a default target: a target on an operation nobody measured is a guess that fails for reasons nobody can act on.

### Watch every target while the product runs

A budget test runs on a small dataset, when somebody runs it. The product runs on the person's own data, all day. Hold each target there too, through the *Watch* of `harness/metrics` or the project's own monitoring:
- Name each action as it starts by the node that holds its target and by its dataset, and time it over every call it takes, its waiting for other work included. Leave out only the time somebody else takes, such as a person answering.
- Read each limit from its target. A limit written again in code is wrong as soon as the person changes the target.
- Tell the person each limit passed, once for each cause: the action, its size, the figure, the limit, and what it waited on. Send the diagnosis to whoever fixes it.
- Find the cause from a profile taken while it is slow, before changing anything. A retry, a longer wait or a looser limit hides it.

The cdd server watches its own work this way: each node edit, refresh and check against the Then step that shows its size, and its memory.

### Raise a budget only on the person's word

A target is the person's, and only the person raises it. When they do, record their words as `raised_by` with the next fact measured against the looser target. A budget raised to make a test pass hides the slowdown the target was set to catch.

### Harden on a throwaway copy

At Hardening:
- Profile the release in full.
- Measure memory growth over many repeats of each operation the table lists, such as two hundred order imports against one running process, each run recorded as a memory fact.
- Sample a running server with a sampling profiler while the operations run.

Do all of it on a throwaway copy of the system and its data, never the live one: a profiler slows the server for everyone using it, and a live server's figures change with whatever else it is doing.

## Shared rules

```yaml
alwaysApply: false
globs: "**/*heavy*,**/*benchmark*,**/*.story.test.*,**/*_story.test.*,**/story-map.md,**/.context/performance/**"
```

Whenever you set, measure or change a speed or memory target, or change code to make something faster or smaller. Follow these rules.

- **`every-combination-measured`** — Before measuring anything, write the table of every combination to `.context/performance/combinations.md`, worked out from the solution's domain model, operations and entry points. A combination is each thing the solution keeps × each operation on it × each way in × each dataset size × each set of parts the operation touches together. Measure each cell against the target the person sets, and call the work done only when the count above the table is zero. A combination nobody listed is never measured, and its slowdown is found by the first person who waits on it. Judged: a judge or a person reads the table's count and its unmeasured cells to decide.
- **`budget-raised-only-by-person`** — Loosen a target only on the person's word, recorded as `raised_by` with the next fact measured against it. The graph reports a target looser than the limit its latest fact was measured against when that fact records no person's word. A budget raised to make a test pass hides the slowdown it was set to catch. Checked: the graph decides this rule, and what it finds is a violation.
- **`targets-watched-while-running`** — Hold every target while the product runs, not only in its budget test: measure each action whole, over every call it takes, against the limit its target writes, and keep every limit passed in the product's log. Tell the person only what stops somebody's work: an action that takes 10 seconds or more, about as long as a person keeps their attention, or never ends, or a machine with no memory left. Mark an action whose ordinary work takes minutes as a long one, with a limit of minutes, because ordinary work told as slow hides the real waits. Leave out of when an action is told the seconds it waited for a first read, such as one just after a restart, because it comes once. Name an action that only waited behind another by that other one's work, so one cause is told once. Put each cause on the one open card marked as about slow actions and make a card only when there is none, because a card for every small overrun fills the queue faster than anybody empties it. Find the cause from a profile before anything is changed. A slowdown on the person's own data is never seen by a test on a small dataset, and a fix made without a profile leaves its cause in place. Judged: a judge or a person reads what the product watches, and each fix of a limit passed, to decide.
- **`optimisation-cites-profile`** — Make a change for speed or memory only against a missed target, and name in its commit the profile that showed where the time or memory went. A change made without a profile speeds up what nobody measured and often leaves the real bottleneck as it was. Judged: a judge or a person reads each change to decide.

## stories-story-map, clean-engineering-modules

Name targets at Discovery only where a source shows the risk, on the epic, story or module it is about.

### Rules

- **`target-only-where-risk-is-real`** — Name a speed or memory target only on an epic, story or module whose source shows a risk: a measured slowdown, a growing dataset, or a person who waited; write the source in its description. A target nobody needed costs a budget test on every commit and teaches people to ignore the figure. Judged: a judge or a person reads each target to decide.

## stories-scenarios

Put each target's figure in the Then step of the scenario that shows the behaviour, with its dataset.

### Rules

- **`target-names-its-dataset`** — Give every speed and memory target the dataset it is measured on: `(target: speed at most 0.3 s on dataset fifty-thousand-products)`. The graph reports a target with no dataset. A figure means nothing without the data it was taken on, and a budget test cannot build data nobody named. Checked: the graph decides this rule, and what it finds is a violation.

## stories-acceptance-tests, clean-engineering-code

Give each target a heavy budget test that records a measured fact on every commit, and optimise only a missed target, from a profile.

### Rules

- **`target-has-budget-test`** — Give every target a heavy budget test that records a measured fact for its node through `Measurements`. The graph reports a target the measured fact log holds no fact for. A target nothing measures is a wish, and it is found missed only when a person waits again. Checked: the graph decides this rule, and what it finds is a violation.
- **`latest-measurement-meets-target`** — Keep the latest measured fact of each target within its limit. The graph reports a target whose latest fact is past it, naming the figure, the limit and the commit, and lists the operations behind it to profile. A missed target left standing is a slowdown everyone now lives with. Checked: the graph decides this rule, and what it finds is a violation.
- **`measurement-is-current`** — Run a target's budget test again on each commit that changes the node's files. The graph reports a target whose latest fact was taken before a later commit changed them, naming that commit. A figure older than the code says nothing about how the code runs now. Checked: the graph decides this rule, and what it finds is a violation.
- **`measure-says-what-it-times`** — Make each budget test and profile say exactly what it times or sizes, from where to where, and on which dataset and product, in its name or its fact. A figure whose start and end nobody knows cannot be compared with the next one. Judged: a judge or a person reads each to decide.

## stories-hardening

Profile the release in full and measure memory growth over many repeats of each operation, on a throwaway copy of the system and never the live one.

### Rules

- **`profile-a-throwaway-copy`** — Profile, sample and measure memory growth on a throwaway copy of the system and its data, never the live one, and record each memory growth run as a memory fact. A profiler slows the live server for everyone on it, and its figures change with whatever else it is doing. Judged: a judge or a person reads each run to decide.
