---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Find And Fix Performance Misses

Story map: [Find And Fix Performance Misses](../../../../.context/story-map.md#e-find-and-fix-performance-misses). Session performance-overlay.

**Evidence mode.** Every scenario here is *Intended*, from the design agreed with the person on 2026-12-14. Tracing a missed target to operations is checked by the graph. Profiling, setting an operation's target and measuring memory growth are the agent following the overlay's Implementation and Hardening guidance: `optimisation-cites-profile` and `measure-says-what-it-times` are judged by the validate prompt, and a memory fact is recorded through the same budget test as a speed fact. The figures are real: the graph worker grew 84 MB over 20 edits before its fix and 6 MB after (`.sessions/main/performance-plan-20261211.md`).

### Domain terms

- ++missed target++ — a target whose latest measured fact is past its limit.
- ++operations behind a step++ — the operations a step calls, read from the graph's links from the step to Clean Engineering's operations.
- ++profile++ — the output of the profiler the project's config chooses for the language, kept in the session's folder, naming where the time or memory goes.
- ++throwaway copy++ — a copy of the server and its project made for one measurement run and removed after, never the live server.

> In steps: the rename step calls `StoryNode.rename`, which calls `StoryMapFile.write_lines`.

## Story: [Trace Missed Scenario Target To Operations](#deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/trace-missed-scenario-target-to-operations)

#### Scenario: List the operations behind a step whose target was missed

*Given* the rename step holds a speed target of at most 0.3 s on dataset cdd-story-map
  *And* the log's latest fact for it is 2.8 s
*When* the agent asks which operations to profile for the rename step
*Then* the rename step's node lists `StoryNode.rename` as an operation behind it, to profile
  *And* `latest-measurement-meets-target` reports the rename step: 2.8 s is past its limit of 0.3 s

#### Scenario: List no operations behind a step whose target is met

*Given* the rename step's latest fact is 0.17 s against its 0.3 s target
*When* the agent asks which operations to profile for the rename step
*Then* the rename step's node lists no operation to profile

## Story: [Set Operation Target From Fixed Figure](#deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/set-operation-target-from-fixed-figure)

### Examples

#### profile

| profile | example | of | names | taking | dataset | machine |
| --- | --- | --- | --- | --- | --- | --- |
| profile | rename profile | a rename on the CDD story map | `StoryMapFile.write_lines` | 2.6 s of 2.8 s | cdd-story-map | a throwaway copy on jeff-laptop |
| profile | release profile | the release's story map edits | where the time goes, operation by operation | | cdd-story-map | a throwaway copy on jeff-laptop |

#### operation target

| operation target | example | operation | docstring line |
| --- | --- | --- | --- |
| operation target | write lines target | `StoryMapFile.write_lines` | "Target: speed at most 0.2 s on dataset cdd-story-map" |

#### Scenario: Set the operation's target from the figure after the fix

*Given* the ++[rename profile](#deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/set-operation-target-from-fixed-figure/rename-profile)++ names `StoryMapFile.write_lines` as taking 2.6 s of 2.8 s
  *And* after the fix a budget test records 0.15 s for `StoryMapFile.write_lines` on c2
*When* the agent sets the operation's target
*Then* the operation's docstring holds the ++[write lines target](#deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/set-operation-target-from-fixed-figure/write-lines-target)++, "Target: speed at most 0.2 s on dataset cdd-story-map"
  *And* the commit that fixed it names the profile it acted on

## Story: [Profile Release On Throwaway Copy](#deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/profile-release-on-throwaway-copy)

#### Scenario: Profile a throwaway copy of the server

*Given* the release is in Hardening with the Performance overlay on
*When* the agent profiles the release
*Then* the ++[release profile](#deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/set-operation-target-from-fixed-figure/release-profile)++ was taken on a throwaway copy of the server, never the live one, and says what it timed and on which dataset

## Story: [Measure Memory Growth Over Many Edits](#deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/measure-memory-growth-over-many-edits)

#### Scenario: Record the memory a throwaway server grew over twenty edits

*Given* the target of a batch of node edits is memory at most 10 MB on dataset twenty-story-edits
*When* the agent runs the budget test that makes twenty story edits on a throwaway copy and measures the server grown by 6 MB
*Then* the log holds 6 MB of memory for a batch of node edits on the current commit, dataset twenty-story-edits
  *And* the target is met
