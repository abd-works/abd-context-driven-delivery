# cdd_guidance/practices/performance
The *Performance overlay* holds work to speed and memory targets. It is a practice supplement, not a practice of its own: it adds guidance and rules to the fidelities of Stories and Clean Engineering it names in `performance.md`'s front matter, at each stage. At Discovery a target is named only where the risk is real. At Specification the figure goes in the scenario's Then step. At Implementation each target gets a heavy budget test, and code is optimised only against a missed target, with a profile. At Hardening the release gets a full profile and a memory growth run over many edits, both on a throwaway copy, never a live server. It puts targets and measured facts on nodes other practices own: epics, stories, scenarios and steps of Stories, and modules, classes and operations of Clean Engineering. Stories itself uses no metrics, and no pattern holds performance knowledge.

*Performance* (`performance.py`) is the *PracticeSupplement*. *PerformanceOverlay* (`graph_overlay.py`) reads each target written in a node's own source onto that node: a step's `(target: speed at most 0.3 s on dataset cdd-story-map)`, or an operation's docstring line `Target: memory at most 6 MB on dataset twenty-story-edits`. It then records on the node the latest measured fact the repository's *MeasuredFactLog* keeps for it, and whether that fact is current. For a step whose target was missed, it records the operations the step calls, followed through the graph's links. Its graph rules (`rules/__init__.py`) each read one of those facts on one node:
- checked: `target-has-budget-test`, `target-names-its-dataset`, `measurement-is-current`, `latest-measurement-meets-target` and `budget-raised-only-by-person`;
- judged by the validate prompt: `optimisation-cites-profile` and `measure-says-what-it-times`.

Which profiler, memory tool and benchmark a language uses is the project's choice, kept in `.context/config.json` beside `code_measures` (`performance_tools`).

- **Purpose:** Hold scenarios, stories and operations to the speed and memory targets the person sets, proven by a heavy budget test on every commit.
- **Seam (terms):** Performance, PerformanceOverlay, WrittenTarget (`found_in`), the target notation in a step or docstring
- **Dependencies (one-way):** `harness/metrics` (*Target*, *MeasuredFactLog*, *TargetCheck*, *CommitHistory*), `harness/guidance` (*PracticeSupplement*), `harness/graph` (*Graph*, *Node*, *GraphOverlay*, *SharedPracticeGraphRule*), `cdd_guidance/practices/stories` and `cdd_guidance/practices/clean_engineering` (the practices whose nodes it records facts on)

## Constraint

A target is set by the person and raised only on their word, recorded as `raised_by` with the fact measured against it. Never give an operation a default target: an operation's target comes from a figure measured after a profile named it the bottleneck and it was fixed.
