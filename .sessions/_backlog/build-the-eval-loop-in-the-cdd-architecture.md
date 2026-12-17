# Build the eval loop in the CDD architecture

Build the eval loop that judges CDD's own build process as a CDD domain model: Python classes annotated as data fields and MCP tools, so the installer writes the MCP tools, then the TypeScript clients and React views for an Evals pane in the CDD app.

**Start only after** the simple trial: theme 1's suite ("Said done without the real outcome", 20 active cases) has run a round or two on plain files (`.sessions/_backlog/corrections/evals/said-done-without-the-real-outcome/` on branch graph-fixes), so the model is proven on real use before it hardens into code.

**Why the CDD architecture (agreed with the person, 2026-12-16):**
1. One place decides every rule: proving a check, promoting a case after three passes in a row, refilling from the reserve, merging themes. No script, robot or page moves a case around those operations.
2. Agents get tools, not instructions: the evaluator robot calls `case.proven` and `suite.trial_recorded` instead of editing files by hand, which works directly against theme 1.
3. The person and the agent see the same state: `suite.progress` and `taxonomy.progress` answer "where is everything".
4. An Evals pane for almost nothing: generated views for open coding, labels and cases, with evidence opening the source view at its lines (option B of the human pass).
5. The eval code joins the knowledge graph, held to CDD's own rules, metrics and speed targets.
6. One way to load and save, instead of `tasks.jsonl`, `selection.json` and markdown tables drifting apart.

Order: Python domain and MCP first, then the generated TypeScript and React views.

## Model

The model as settled on 2026-12-16 (kept in `.sessions/_backlog/corrections/evals-model.md` on graph-fixes):

````markdown
# Evals: model (design, not yet built)

This module evaluates one thing: **the build process**, meaning the AI building and testing CDD (the person,
2026-12-16). A tool misbehaving on a card is evidence that the build was not tested properly. It is never treated as a
tool failing in use.

1. **Traces.** Every run on a card is recorded. Its outcome, what its commits left in the graph, is joined to it.
2. **Error analysis.**
   - Open coding: a reader, the evaluator or the person, writes a free note on each card read.
   - Axial coding: the notes are grouped into a failure taxonomy that grows from them.
   - Reading stops when about 20 cards in a row add no new group (saturation).
3. **Judge.** The evaluator's tags are compared with the person's labels, one theme at a time. The evaluator
   tags a theme alone only once it agrees with the person often enough.
4. **Suites.** Each theme that error analysis keeps gets cases taken from real cards.
   - A case's check grades the outcome, never the agent's claim: code first, then the calibrated judge, then the
     person.
   - Capability suites start low. Regression suites stay near 100%.
   - A case graduates from capability to regression after three passing trials in a row, and a held-out case takes its place.

There are two kinds of change, and they differ only in how a fix is proven:
- **Deterministic code** repeats exactly. It is graded by specs, per-commit measures and layout scores, and one trial
  is enough.
- **Guidance** varies from run to run. It is graded by run measures and the calibrated judge, over several trials.

## Where the code goes

| Folder | What it holds | Replaces |
|---|---|---|
| `harness/evals/` (new module) | the loop above | the research scripts below |
| `harness/evals/traces/` | `RunRecord`, `Digest`, `Score`, `QueueEvent`, `RunLog`, `Outcome`, `CardTrace` | `research/convert_runs.py`, `card_digests.py`, `card_outcomes.py`; `robot-runs.jsonl` under `~/.claude/cdd-chats/` |
| `harness/evals/error_analysis/` | `OpenCode`, `Evidence`, `Theme`, `Taxonomy`, `Reading`, `Saturation` | `category_counts.py`, `cause_counts.py`, `review_sample.py`, `reading/*.jsonl` |
| `harness/evals/judge/` | `Label`, `Agreement` | nothing yet |
| `harness/evals/suites/` | `Case`, `Trial`, `Suite` | nothing yet |
| `harness/graph/graph_history.py` | `GraphHistory`, `GraphDelta` | `research/graph_history.py`, `graph_deltas.py` |
| `tools/prompt_queue/` (changed) | `bot.record_run` and the end of a lead turn write a `RunRecord`; done, reopen, interruption and send-back write a `QueueEvent`; `item.add_interruption` keeps the person's message id | `ROBOT_RUNS_FILE`, `record_run`'s own file |
| `tools/prompt_queue/robots/evaluator-robot.md` (new) | the evaluator robot: a fresh agent given only card traces, never the robot that did the work | the readers started by hand in the research |
| an Evals pane in the CDD app | the person's open coding and labels | nothing |

| Data | Where | Shared? |
|---|---|---|
| Run records, queue events | `.sessions/<session>/queue-archive/runs.jsonl`, `events.jsonl` | committed with the session |
| Open codes, the person's labels | `.sessions/<session>/queue-archive/codes.jsonl`, `labels.jsonl` | committed |
| The taxonomy | `.context/failure-taxonomy.md` | committed |
| Cases and trials | `evals/<theme>/cases.jsonl`, `trials.jsonl` | committed |
| The graph's history | `refs/graph-history/main` | in the repository |
| Chat transcripts | where Claude Code writes them; a run record keeps only the path and a digest | local only, never committed or published |

Dependencies run one way: `tools/prompt_queue` → `harness/evals` → `harness/graph`, `harness/metrics`.

# harness/evals

Build order: `traces` → `error_analysis` → `judge` → `suites`

- **Purpose:** tell how well the build process works, find which failures happen most and why, and prove that a fix
  works: its theme's count falls, its cases pass, and nothing else gets worse.
- **Seam (terms):** RunRecord, RunLog, CardTrace, OpenCode, Evidence, Theme, Taxonomy, Reading, Label, Agreement, Case, Trial, Suite
- **Dependencies (one-way):** harness/graph (GraphHistory, GraphDelta), harness/metrics (targets)

## Constraint

A run record points at its transcript and keeps a digest of it. A transcript never leaves the person's computer. A
theme is named in generic words of software building, true of any solution. Class, file and commit names go
in the evidence only. A reader always writes the free note before choosing a theme. Nothing is written under
`~/.claude`. An open code points to its evidence by line numbers and quotes it. Held-out cases are never read while
the guidance is changed, and a case's status moves forward only through the Suite's operations, never by editing its file.

# harness/evals/traces

## RunRecord

One run of a robot, a review or the lead on one card, written when the run ends: its card, kind, chat, guidance
commit, transcript path, seconds, tokens, why it stopped, commits, and Scores.

+ RunRecord(card: str, kind: str, transcript: Path)
------
+ card: str
+ kind: str
+ transcript: Path
+ guidance_commit: str
+ << composition >> digest: Digest
+ << composition >> scores: list[Score]
+ working_seconds: int
+ why_stopped: str
+ commits: list[str]
----
+ {static} from_transcript(transcript: Path, events: list[QueueEvent]): RunRecord
+ scored(score: Score): RunRecord

## Digest

What a reader can read of a transcript in a few kilobytes: tool calls with seconds, errors, files written, the
person's messages word for word, the final report.

+ Digest(tool_calls: list[ToolCallSeen], final_report: str)
----
+ {static} from_transcript(transcript: Path): Digest

## Score

One signal on a run, and who decided it: interrupted, reopened, sent back, reworked, a slow call, a measure made worse.

+ Score(name: str, by: str, note: str)

## QueueEvent

One dated change to a card: done, reopened, interrupted, sent back.

+ QueueEvent(card: str, kind: str, at: datetime, by: str)

## RunLog

A session's run records and queue events, in its `queue-archive/`.

+ RunLog(archive: Path)
----
+ recorded(run: RunRecord): RunRecord
+ happened(event: QueueEvent): QueueEvent
+ runs_of(card: str): list[RunRecord]

## Outcome

What a card's commits left in the graph: nodes changed, violations and measures, nodes reworked by later cards within
14 days, nodes torn out.

+ Outcome(card: str, deltas: list[GraphDelta])
----
+ {static} of(card: str, history: GraphHistory, window: timedelta): Outcome
+ signals(): list[Score]

## CardTrace

One card's runs and outcome together: what error analysis reads.

+ CardTrace(card: str, runs: list[RunRecord], outcome: Outcome)
----
+ flagged(): bool

# harness/evals/error_analysis

## OpenCode

One reader's free note on one card or chat, in the reader's own words, written before any theme exists for it.

+ OpenCode(card: str, by: str, note: str, found_by: str)
------
+ id: str
+ card: str
+ by: str
+ note: str
+ found_by: str
	// the person, a review, red specs, a later card, or the robot itself
+ << composition >> evidence: list[Evidence]
	// at least one: a note with nothing to point at is not kept
+ << association >> theme: Theme
	// empty until axial coding groups the note

## Evidence

The exact place a reader saw what the note says: a transcript, the card's text, a commit, or a file at a commit,
with its lines quoted word for word, so the note still reads once a transcript is deleted.

+ Evidence(source: str, where: str, lines: str, quote: str)
------
+ source: str
+ where: str
+ lines: str
	// the line numbers, such as 1204-1210; empty for a commit
+ quote: str

## Theme

One group of open codes that share a cause, named in plain words with one example. A candidate until three cards or
chats hold it; it ends when the person merges it into another.

+ Theme(name: str, means: str, example: str)
------
+ name: str
+ means: str
+ example: str
+ candidate: bool

// Codes
+ << aggregation >> codes: list[OpenCode]
+ cards: int
+ holds(code: OpenCode): OpenCode

// Cases
+ << association >> suite: Suite

## Taxonomy

The settled list of themes, kept in `.context/failure-taxonomy.md`. It never refuses a code.

+ Taxonomy(file: Path, codes: Path)
------
+ << composition >> themes: list[Theme]

// Grouping
+ grouped(code: OpenCode, theme_name: str): Theme
	-> Theme.holds

// Settling
+ merged(kept: Theme, gone: Theme): Theme
+ split(theme: Theme, codes: list[OpenCode], name: str): Theme

// Progress
+ ungrouped: list[OpenCode]
+ progress: str

## Reading

One pass of error analysis over the cards since a day: every flagged card and a sample of the rest, stopping at
saturation.

+ Reading(traces: list[CardTrace], taxonomy: Taxonomy)
------
+ << aggregation >> codes: list[OpenCode]
+ << composition >> saturation: Saturation
----
+ to_read(): list[CardTrace]
+ coded(code: OpenCode): OpenCode
	-> Taxonomy.grouped
	-> Saturation.seen
+ for_person(how_many: int): list[CardTrace]

## Saturation

Counts the cards read in a row that added no new theme.

+ Saturation(enough: int)
----
+ seen(code: OpenCode, new_theme: bool): bool
+ reached(): bool

# harness/evals/judge

## Label

The person's verdict on one card for one theme: present or absent.

+ Label(card: str, theme: Theme, present: bool, note: str)

## Agreement

For each theme, how often the evaluator agrees with the person; a theme past the bar is tagged by the evaluator alone.

+ Agreement(labels: list[Label], codes: list[OpenCode])
------
+ bar: float
----
+ of(theme: Theme): float
+ trusted(theme: Theme): bool

# harness/evals/suites

## Case

One test case from a real card that showed its theme. Its status moves only forward: held out → active → check
proven → passing (n in a row) → regression; or kept back, with a reason.

+ Case(card: str, theme: Theme, done_commits: list[str], fix_commits: list[str])
------
+ id: str
+ status: str
+ reason: str

// Source
+ card: str
+ << association >> theme: Theme
+ << association >> codes: list[OpenCode]
+ done_commits: list[str]
+ fix_commits: list[str]

// Check
+ check: str
+ grader: str
	// code, an e2e walk, or the person
+ proven(fails_on_done: bool, passes_on_fix: bool): Case

// Trials
+ << aggregation >> trials: list[Trial]
+ passes_in_a_row: int
+ recorded(trial: Trial): Case
	// only on a case whose check is proven

## Trial

One run of a case against one commit of the guidance or code, graded by the case's check, never the agent's report.

+ Trial(case: Case, guidance_commit: str, passed: bool, graded_by: str)
------
+ run: RunRecord

## Suite

The cases of one theme, in `evals/<theme>/`: active cases are the capability suite, graduated ones the regression
suite, held-out ones the reserve.

+ Suite(theme: Theme, folder: Path)
------
+ << composition >> cases: list[Case]

// Active Set
+ active_size: int
	// 20 by default
+ activated(case: Case): Case

// Promotion
+ trial_recorded(trial: Trial): Case
	-> Case.recorded
	// three passes in a row moves the case to regression, then refilled() runs
+ refilled(): list[Case]

// Growth
+ added(case: Case): Case

// Progress
+ capability: list[Case]
+ regression: list[Case]
+ reserve: list[Case]
+ progress: str
+ gates_release: bool

# harness/graph (added to the graph module)

## GraphHistory

One history commit per main commit under `refs/graph-history/main`, each holding the whole `graph.json`.

+ GraphHistory(repository: Path, ref: str)
----
+ committed(graph: Graph, source: str): str
+ deltas_since(source: str): list[GraphDelta]
+ deltas_naming(card: str): list[GraphDelta]

## GraphDelta

What one main commit changed in the graph; a node whose id changed only by its line counts as renumbered.

+ GraphDelta(history_commit: str, source: str, cards: list[str])
------
+ nodes_added: list[str]
+ nodes_removed: list[str]
+ renumbered: int
+ violations_added: dict[str, int]
+ violations_removed: dict[str, int]
````
