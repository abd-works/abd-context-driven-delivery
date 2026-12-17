# Evals: model (design, not yet built)

This module evaluates one thing: **the build process**, meaning the AI building and testing CDD (the person,
2026-12-16). A tool misbehaving on a card is evidence that the build was not tested properly. It is never treated as a
tool failing in use.

It follows the loop the labs and eval practitioners use. The sources are in `evals-review.md`.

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
| `harness/evals/judge/` | `Label`, `Agreement` | nothing yet: the person's corrections went into `corrections.log`, not labels |
| `harness/evals/suites/` | `Case`, `Trial`, `Suite` | nothing yet |
| `harness/graph/graph_history.py` (in the graph module) | `GraphHistory`, `GraphDelta` | `research/graph_history.py`, `graph_deltas.py` |
| `tools/prompt_queue/` (changed) | `bot.record_run` and the end of a lead turn write a `RunRecord`; done, reopen, interruption and send-back write a `QueueEvent`; `item.add_interruption` keeps the person's message id | `ROBOT_RUNS_FILE`, `record_run`'s own file |
| `tools/prompt_queue/robots/evaluator-robot.md` (new) | the evaluator robot: a fresh agent given only card traces, never the robot that did the work | the readers started by hand in this research |
| a review page in the CDD app (see *Human pass*) | the person's open coding and labels | nothing |

Data:

| Data | Where | Shared? |
|---|---|---|
| Run records, queue events | `.sessions/<session>/queue-archive/runs.jsonl`, `events.jsonl` | committed with the session |
| Open codes, the person's labels | `.sessions/<session>/queue-archive/codes.jsonl`, `labels.jsonl` | committed |
| The taxonomy | `.context/failure-taxonomy.md`, grown by each reading | committed |
| Cases and trials | `evals/<theme>/cases.jsonl`, `trials.jsonl` at the repository root | committed |
| The graph's history | `refs/graph-history/main` | in the repository |
| Chat transcripts | where Claude Code writes them; a run record keeps only the path and a digest | **local only, never committed or published** |

Dependencies run one way: `tools/prompt_queue` → `harness/evals` → `harness/graph`, `harness/metrics`. Neither graph
nor metrics knows evals exist.

---

# harness/evals

### Trace
- What happened on one card: its runs (the transcript side) and what its commits left in the graph (the outcome side), joined by the card id each commit carries.

### Error analysis
- Reads card traces, writes a free note on each (open coding), groups the notes into themes (axial coding), and says when reading can stop.

### Judge
- Says how far the evaluator can be trusted on each theme, from the person's labels.

### Suites
- Turns themes into cases with checks, runs them in trials, and gates a release on the regression suite.

Build order: `traces` → `error_analysis` → `judge` → `suites`

- **Purpose:** tell how well the build process works, find which failures happen most and why, and prove that a fix
  works: its theme's count falls, its cases pass, and nothing else gets worse.
- **Seam (terms):** RunRecord, RunLog, CardTrace, OpenCode, Evidence, Theme, Taxonomy, Reading, Label, Agreement, Case, Trial, Suite
- **Dependencies (one-way):** harness/graph (GraphHistory, GraphDelta), harness/metrics (targets)

## Constraint

A run record points at its transcript and keeps a digest of it. A transcript never leaves the person's computer. A
theme is named in generic words of software building, true of any solution. Class, file and commit names go
in the evidence only. A reader always writes the free note before choosing a theme. Nothing is written under
`~/.claude`. An open code points to its evidence by line numbers and quotes it. Held-out cases are never read while the guidance is changed, and a case's status moves forward only through the Suite's operations, never by editing its file.

---

# harness/evals/traces

## RunRecord

The *RunRecord* is one run of a robot, a review or the lead on one card, written when the run ends.

- **Says what the run was.** It holds its card, its kind, the chat and agent that ran it, the guidance commit it ran under, and the path to its transcript.
- **Says how it went.** It holds its working and waiting seconds, its tokens, why it stopped, the commits it made, and its *Scores*.

+ RunRecord(card: str, kind: str, transcript: Path)
------
+ card: str
+ kind: str
+ transcript: Path
	// local only; Claude Code deletes transcripts after its cleanup period, so the digest is what lasts
+ guidance_commit: str
+ << composition >> digest: Digest
+ << composition >> scores: list[Score]
+ working_seconds: int
+ why_stopped: str
+ commits: list[str]
----
+ {static} from_transcript(transcript: Path, events: list[QueueEvent]): RunRecord
	-> Digest.from_transcript
	-> Score.from_events
+ scored(score: Score): RunRecord

## Digest

What a reader can read of a transcript in a few kilobytes: the tool calls with their seconds, the errors with samples,
the files read and written, the compactions, the person's messages word for word, and the run's final report.

+ Digest(tool_calls: list[ToolCallSeen], final_report: str)
------
+ tool_calls: list[ToolCallSeen]
+ tool_errors: int
+ error_samples: list[str]
+ files_written: list[str]
+ person_said: list[str]
+ final_report: str
----
+ {static} from_transcript(transcript: Path): Digest

## Score

One signal on a run, decided by code or by someone: interrupted, answered, reopened, sent back, reworked, a slow call,
a measure made worse. It names who decided it.

+ Score(name: str, by: str, note: str)
------
+ name: str
+ by: str
+ note: str
+ message_id: str
----
+ {static} from_events(events: list[QueueEvent]): list[Score]

## QueueEvent

One dated change to a card that the queue used to overwrite: done, reopened, interrupted, sent back.

+ QueueEvent(card: str, kind: str, at: datetime, by: str)

## RunLog

A session's run records and queue events, in its `queue-archive/`.

+ RunLog(archive: Path)
------
+ << aggregation >> runs: list[RunRecord]
+ << aggregation >> events: list[QueueEvent]
----
+ recorded(run: RunRecord): RunRecord
+ happened(event: QueueEvent): QueueEvent
+ runs_of(card: str): list[RunRecord]
+ since(day: date): list[RunRecord]

## Outcome

What a card's commits left in the graph, read from the graph history's deltas. It holds what changed and what came
after:
- **What changed:** nodes added, removed and changed; violations added and removed by rule; measures made worse.
- **Reworked:** nodes of its own that another card changed within 14 days, and which cards changed them.
- **Torn out:** nodes it added that a later commit removed within 14 days.

+ Outcome(card: str, deltas: list[GraphDelta])
------
+ nodes_touched: int
+ violations_by_rule: dict[str, int]
+ measures_worse: dict[str, int]
+ reworked_by: dict[str, int]
+ torn_out: int
----
+ {static} of(card: str, history: GraphHistory, window: timedelta): Outcome
	-> GraphHistory.deltas_naming
+ signals(): list[Score]
	// reworked becomes a Score "reworked" by code, found by a later card; violations added and measures worse likewise

## CardTrace

One card's runs and outcome together: what error analysis reads.

+ CardTrace(card: str, runs: list[RunRecord], outcome: Outcome)
------
+ card: str
+ runs: list[RunRecord]
+ outcome: Outcome
----
+ flagged(): bool
	// any score, any rework, any violation added or measure worse: a card worth reading

---

# harness/evals/error_analysis

## OpenCode

The *OpenCode* is one reader's free note on one card or chat, saying what went wrong in the reader's own words, with
the evidence quoted word for word. The person or the evaluator writes it first, before any theme exists for it. Axial
coding later puts it under a theme.

An OpenCode starts with no theme, and is grouped once. It may be moved to another theme when the person merges or
splits themes.

+ OpenCode(card: str, by: str, note: str, found_by: str)
------
+ id: str
+ card: str
	// a card id, or a chat id before cards had ids
+ by: str
+ note: str
+ found_by: str
	// the person, a review, red specs, a later card, or the robot itself
+ << composition >> evidence: list[Evidence]
	// at least one: a note with nothing to point at is not kept
+ << association >> theme: Theme
	// empty until axial coding groups the note

## Evidence

The *Evidence* is the exact place a reader saw what the note says, so anyone can open it and read the same lines: a
transcript, the card's text, a commit, or a file at a commit. It quotes the lines word for word, so the note still reads
once a transcript is deleted.

+ Evidence(source: str, where: str, lines: str, quote: str)
------
+ source: str
	// transcript, card, commit, or file
+ where: str
	// the transcript's path, the card id, the commit hash, or the file's path with its commit
+ lines: str
	// the line numbers, such as 1204-1210; empty for a commit, which is read whole
+ quote: str
	// the lines word for word

## Theme

The *Theme* is one group of open codes that share a cause, named in plain words with one example. The Taxonomy keeps
it.

A Theme starts as a candidate when a note fits no theme the Taxonomy has. It becomes a theme once three cards or chats
hold it. It ends when the person merges it into another.

- **Codes.** The Theme holds the open codes that formed it, and counts the cards they come from.
- **Cases.** The Theme names the Suite that tests it, once one exists.

+ Theme(name: str, means: str, example: str)
------
+ name: str
+ means: str
+ example: str
+ candidate: bool
	// true until three cards or chats hold it

// Codes
+ << aggregation >> codes: list[OpenCode]
+ cards: int
	// derived: the distinct cards and chats among its codes
+ holds(code: OpenCode): OpenCode
	// a code is held by one theme at a time

// Cases
+ << association >> suite: Suite

## Taxonomy

The *Taxonomy* is the settled list of themes, kept in `.context/failure-taxonomy.md`. It groups each open code under a
theme, and the person settles each grouping: confirm, merge or split. It never refuses a code: a code that fits no
theme starts a candidate theme.

- **Grouping.** The Taxonomy puts each code under a theme, starting a candidate when none fits.
- **Settling.** The Taxonomy merges and splits themes when the person says so, moving their codes with them.
- **Progress.** The Taxonomy says how many codes there are, how many are still ungrouped, and how many cards each theme
  holds.

+ Taxonomy(file: Path, codes: Path)
------
+ << composition >> themes: list[Theme]

// Grouping
+ grouped(code: OpenCode, theme_name: str): Theme
	// a code under no existing theme starts a candidate theme
	-> Theme.holds

// Settling
+ merged(kept: Theme, gone: Theme): Theme
	// every code of the theme gone moves to the theme kept
+ split(theme: Theme, codes: list[OpenCode], name: str): Theme

// Progress
+ ungrouped: list[OpenCode]
+ progress: str
	// codes, ungrouped codes, themes, candidates, cards per theme

## Reading

One pass of error analysis over the cards since a day. It runs when a ticket enters hardening and at each release.
It picks the cards to read: every flagged card, and a random sample of the rest. It hands them to the evaluator and,
when the person chooses, to the person. It stops at saturation.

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
	// the person's own words first, then a spread across themes, then cards the evaluator was least sure of

## Saturation

Counts the cards read in a row that added no new theme.

+ Saturation(enough: int)
	// 20, the stopping point practitioners use
----
+ seen(code: OpenCode, new_theme: bool): bool
+ reached(): bool

---

# harness/evals/judge

## Label

The person's verdict on one card for one theme: present or absent. It is made in the review page, or from a
correction the person gives in chat.

+ Label(card: str, theme: Theme, present: bool, note: str)

## Agreement

For each theme, how often the evaluator flags what the person flags, and clears what the person clears. A theme
whose agreement passes the bar is tagged by the evaluator alone. Below the bar, its cards go to the person.

+ Agreement(labels: list[Label], codes: list[OpenCode])
------
+ bar: float
----
+ of(theme: Theme): float
+ trusted(theme: Theme): bool

---

# harness/evals/suites

## Case

The *Case* is one test case taken from a real card that showed its theme: the card called done, the commits that
called it done, the commits that fixed it, and the check that tells the two apart.

A Case moves through these statuses, in this order, and only forward:
1. **held out:** waiting to become active, never read while the guidance is changed;
2. **active:** in the capability suite;
3. **check proven:** its check fails on the done commits and passes on the fix commits;
4. **passing:** passing trials in a row, counted;
5. **regression:** three trials in a row passed.

A Case may also be **kept back**, with a reason, when it cannot be used yet, such as having no fix commit.

- **Source.** The Case keeps the card, the open codes it came from, and the done and fix commits.
- **Check.** The Case keeps its check and grader, and is proven only once the check tells done from fixed.
- **Trials.** The Case counts its passing trials in a row; a failure sets the count back to zero.

+ Case(card: str, theme: Theme, done_commits: list[str], fix_commits: list[str])
------
+ id: str
+ status: str
+ reason: str
	// why it is kept back, when it is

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
	// proven only when both are true; otherwise it stays active with the reason

// Trials
+ << aggregation >> trials: list[Trial]
+ passes_in_a_row: int
	// derived from the last trials
+ recorded(trial: Trial): Case
	// a trial is recorded only on a case whose check is proven

## Trial

The *Trial* is one run of a case against one commit of the guidance or code: an agent works the case's card in a fresh
worktree from its start commit, and the case's check grades the outcome, never the agent's report.

+ Trial(case: Case, guidance_commit: str, passed: bool, graded_by: str)
------
+ guidance_commit: str
+ passed: bool
+ graded_by: str
+ run: RunRecord

## Suite

The *Suite* is the set of cases of one theme, kept in `evals/<theme>/`. Its active cases are the capability suite and
its graduated cases are the regression suite; the held-out cases wait to take an active place. It moves each case from one status to
the next.

- **Active set.** The Suite keeps about 20 independent cases active and the rest held out.
- **Promotion.** The Suite moves a case to regression after three passing trials in a row, and fills its place from the
  held-out cases.
- **Growth.** The Suite takes in new cases from cards sent back or raised by the person, as held out.
- **Progress.** The Suite says how many cases it has at each status, and its pass rates.

+ Suite(theme: Theme, folder: Path)
------
+ << composition >> cases: list[Case]

// Active Set
+ active_size: int
	// 20 by default
+ activated(case: Case): Case
	// a case is active only when it is independent of the other active cases

// Promotion
+ trial_recorded(trial: Trial): Case
	-> Case.recorded
	// three passes in a row moves the case to regression, then refilled() runs
+ refilled(): list[Case]
	// takes held-out cases of this theme until the active set is full again

// Growth
+ added(case: Case): Case
	// a new case joins as held out

// Progress
+ capability: list[Case]
+ regression: list[Case]
+ held_out: list[Case]
+ progress: str
	// cases at each status, capability pass rate, regression pass rate
+ gates_release: bool
	// true only while every regression case passes

---

# harness/graph (added to the graph module)

## GraphHistory

One history commit per main commit, under `refs/graph-history/main`. Each holds the whole `graph.json`, saved one
record per line and packed as deltas.

+ GraphHistory(repository: Path, ref: str)
----
+ committed(graph: Graph, source: str): str
+ deltas_since(source: str): list[GraphDelta]
+ deltas_naming(card: str): list[GraphDelta]

## GraphDelta

What one main commit changed in the graph. A node whose id changed only by its line counts as renumbered, not as
removed and added (card 6e1e48157140).

+ GraphDelta(history_commit: str, source: str, cards: list[str])
------
+ nodes_added: list[str]
+ nodes_removed: list[str]
+ renumbered: int
+ measures_changed: dict[str, dict[str, float]]
+ violations_added: dict[str, int]
+ violations_removed: dict[str, int]
