# Evaluating And Improving CDD's Work: What We Have, What Others Do, What To Build

2026-12-15. Analysis for one consistent evaluation and improvement loop, to replace the mechanisms now spread across the repository. It comes before the grill, so it proposes and does not decide.

**Two kinds of rule.** This document keeps them apart, because they fail and are fixed differently.
- **Prose rule:** guidance text the agent reads and may or may not follow. Examples are the always-on rule files in `.claude/rules/`, a practice's rules in its markdown, `AGENTS.md`, and the robot briefs. It is not deterministic: the same text can be followed in one run and ignored in the next.
- **Coded rule:** a deterministic check that code runs. Examples are a practice rule the knowledge graph checks ("Checked: the graph decides this rule"), a scanner, a spec, a hook that refuses a tool call, and a tool's own refusal. It finds the same violation every time.

Many practice rules are both: prose that tells the agent what to do, and code that checks it was done. A plain "rule" below names which one it means.

## 1. What the repository has today

Every mechanism that records, judges, measures, corrects or traces agent work, grouped by what it is for.

**How the evidence was gathered (2026-12-15):**
- Records in each store were counted.
- Dates come from the first and last commit, or from the file's modification time for files outside git.
- Tool calls were counted in the 23 session logs. The logs roll over, so they reach back only to 2026-11-18 at the earliest.
- "Who reads it" names the code that consumes the records. "Nothing" means no code reads it back.

Verdicts:
- **In use:** records are written and something reads them.
- **Written, not read:** records accumulate but nothing consumes them.
- **Barely used:** a handful of records.
- **Unused:** built but never exercised here.
- **Orphan:** points at something that does not exist.

### Corrections and learning

| Mechanism | How it is used | Evidence | Who reads it | Verdict |
|---|---|---|---|---|
| `corrections.log` | the agent appends prose when the person rejects work it just made (Learning From Corrections rule) | 29 files, 228 lines, 77 commits, 2026-09-19 to 2026-12-14; 59 lines added since 2026-12-01 | nothing | written, not read |
| Session-log notes (`/append-log`, `/mark-loop`) | the agent records a correction or decision in the current loop | 4 `append_log` and 1 `mark_loop` calls across 23 session logs; 2 note lines; no session past loop 1 | `/read-loop`, never called | barely used |
| Handoff "corrections document" | the handoff format tells the writer to read `corrections.md` and a "corrections-cli" | neither file nor tool exists | — | orphan |
| `/repair`, `verify_fix` | slash command; returns repair instructions | **0 calls** in 23 session logs; mentioned in 75 chat transcripts | — | unused as a tool |
| Failing and repaired example per rule | specs check each rule against a failing and a repaired example | about 95 pairs, 60 commits, last 2026-12-15 | spec runs | in use |
| Fix this one / Fix rule / Fix all | Graph and Files app buttons build the fix prompt | not logged as a tool call; the wording is sent through the chat | — | in use, no record kept |
| Planned: `Cdd-Correction` commits | — | not built | — | — |

### Judging

| Mechanism | How it is used | Evidence | Who reads it | Verdict |
|---|---|---|---|---|
| Validation reports | `validate.validate` writes one per run; the agent may add a Judgment section | 81 validate calls in the logs; 51 reports kept, newest 2026-12-15; **4 with a Judgment** | `judged_findings.py` reads the judgments onto nodes | in use; judging rare |
| `violation-history.jsonl` | each validate run appends found, judged and fixed events | graph-fixes 6,787 lines (39 runs, 94 judged, 187 fixed); graph-ui 13 lines; no other session | the board's violation views (`ticket.violations*`) | in use in 2 sessions |
| `violations-accepted.json` | `fidelity-progress.accept_violation` | 1 entry, last 2026-12-01 | validate, to skip it | barely used |
| e2e review | `e2e-review.walk` and `record_walked_step` in a release review | 68 walked steps, 6 walks; 60 result sets; **0 `review.json`**, so no verdict ever recorded | `server-health` summary | partly used; verdicts never recorded |
| Agent BDD `ai_judge` | an assertion inside agent specs | kept only in the spec's temporary workspace | the spec run | in use, no history |
| Exploratory testing defects | tester robots write one file per defect | 329 files, all from one session on 2026-11-24 | the supervisor's final report | used once |

### Measures

| Mechanism | How it is used | Evidence | Who reads it | Verdict |
|---|---|---|---|---|
| Measured facts per commit | heavy budget specs record a figure per node per commit | 2 files, 3 facts, 2026-12-14 | the Performance overlay's checks | barely used |
| Limit breaks | the cdd server's watch records each slow call or memory break and raises the slow-calls card | 42 causes in `breaks-told.json`, modified 2026-12-15; latest state only | the queue card | in use, no history |
| Test runs | `scripts/test.ps1` records each tier's run | 12 tier and checkout entries, latest and previous only, modified 2026-12-14 | `server-health.report` | in use, no history |
| Robot runs | `bot.record_run` at the end of each robot's card | 924 runs in 16 chats, 2026-12-09 to 2026-12-16 (289 on 2026-12-11, 250 on 2026-12-15) | `queue.robot_runs` totals | in use, the only run history |

### Traces

| Mechanism | How it is used | Evidence | Links | Verdict |
|---|---|---|---|---|
| `session.log` / `session.err` | every CDD tool call is logged with its chat | 23 logs from 2026-11-18; e.g. 21,341 `failure-fix.of` and 3,709 `prompt-queue.show` lines | chat id, transcript path and line range | in use, mostly noise |
| `change-log.jsonl` | every node edit, replayed by the graph | 850 edits across sessions | chat, branch, node path; no card or commit | in use |
| Queue archives | each card taken off the queue | 689 archive files | chat; commits only as prose | written, rarely read |
| Chats | `chat.json` per chat, pointing to the transcript | 261 chats | lead chat only; robots' transcripts unlinked | in use |
| Debug reports | `session.debug_session` (20 calls), `failure-fix.report` (11 calls) | 130 reports, last 2026-12-15; 14 link a GitHub issue; `failure-fixes.json` holds the last 100 | the error display's state | in use, scattered |
| Handoffs, CDRs | written at session end and at decisions | 58 handoffs (last 2026-12-16), 56 CDRs (last 2026-12-15) | prose | in use |

### What this adds up to

- **Corrections are kept in four places and read in none.** What the person actually corrects lives only in chat transcripts and in `[interruption]` text on cards.
- **Judging happens in three places with no shared verdict store:** validate judgments, e2e verdicts and `ai_judge`.
- **Failures go to four or five stores:** debug reports, GitHub issues, `failure-fixes.json`, `session.err`, and exploratory defect files.
- **There is almost no history of quality over time.** Every store keeps only the latest one or two runs, except a capped violation history in two sessions.
- **Tracing a robot's card:**
  - Card to lead chat works.
  - Card to the robot's own transcript does not: a sub-agent's transcript id is recorded nowhere.
  - Card to commits works only by searching commit messages for "card <id>" (57% of commits since 2026-12-01 carry it).
  - Card to validation results and to the person's corrections is missing entirely.

## 2. What industry and the frontier labs do

These are the points most sources agree on. Full references are in the research notes at the end.

1. **Read the work before writing any check (error analysis).** Read 20 to 100 real runs and note what went wrong in each. Group the notes into failure categories, count them, and build checks only for the categories that happen most. The criteria change as you grade, so this never finishes (Husain; Shankar et al. "Who Validates the Validators?").
2. **Grade the result, not the agent's claim.** Check the state of the files, tests and pages, not the agent's report. Use code checks first. Use an LLM judge only where code cannot decide, calibrated against your own pass or fail labels. A separate sceptical evaluator beats self-grading: agents "reliably skew positive" about their own work (Anthropic, *Demystifying evals*, January 2026; *Harness design for long-running apps*, March 2026).
3. **Keep one run store.** Each run is a trace: session, run id, guidance version, tool calls with timing, outcome, and why it stopped. Every human signal attaches to the trace as a score: a correction, a judgment, a slow call. A dataset case keeps a link back to the trace it came from (Langfuse, Braintrust, OpenTelemetry GenAI conventions).
4. **Turn each real failure into a case, and re-run the cases when anything changes.** Checked against the sources on 2026-12-16:
   - **Anthropic** ("Demystifying evals for AI agents", 2026-01-09) keeps two suites. A *capability* eval asks what the agent can do well and should start at a low pass rate. A *regression* eval asks whether it still does what it used to and should pass nearly 100%. Capability tasks with high pass rates "graduate" into the regression suite, run continuously. It gives **no threshold for graduating and no number of trials**; it says to run several trials because agent runs vary, and to use pass^k (all k trials pass) where consistency matters. Start with 20 to 50 tasks drawn from real failures; each task needs a reference solution and a verdict two experts would agree on. Run on every agent change and model upgrade in CI. Prefer code graders, then calibrated model graders, then people; grade what the agent produced rather than the path, and read the transcripts. Claude Code's evals began with narrow areas (concision, file edits) before broader ones (over-engineering).
   - **Cursor** builds its offline suite (CursorBench) from its own engineers' sessions: Cursor Blame links committed code to the agent request that produced it, so each task is a real request paired with the committed solution. The suite is refreshed every few months. Online, it A/B tests harness variants on real use and tracks tool-call errors, which catch regressions the offline suite misses.
   - **Cognition** keeps an internal suite (cognition-golden) of tasks from real use, graded by evaluator agents with Devin's own tools, with simulated users for chat.
   - **What this means for CDD (a proposal, not from the sources):** the card id in commit messages already links a commit to the card that asked for it, as Cursor Blame does, so a case can be built from any finished card: the card text and the commit it started from, with the committed result as the reference. A failure becomes a capability case; it graduates to regression when it passes 3 runs out of 3 (pass^3), a threshold we choose because the sources give none. Guidance runs cost about 10 minutes and 240k tokens each, so the regression suite runs when guidance changes, not on every commit, while the per-commit measures and the run measures of real work play the part of Cursor's online signals.
5. **Fix at the most deterministic level available.** Choose the first that works:
   1. a coded rule or a hook that refuses the wrong action;
   2. a change to the tool, so the wrong result cannot be produced;
   3. a prose rule.

   Add a prose rule only when no code can decide the matter. When one is added, pair it with a coded rule where possible, so a broken prose rule is found by code and not only by the person. Always-loaded instructions decay as they grow: about 68% are followed at 500 instructions (IFScale), and reliability falls as context grows (Chroma, "context rot"). Rewriting guidance wholesale with an LLM loses detail; small incremental edits keep it (ACE, ICLR 2026).
6. **Git carries identity, not evaluation history.** Trailers or git notes name the run that made a change (Aider; the Agent Trace spec backed by Cursor and Cognition; Cursor Blame). Scores, traces and cases live in a separate store. No source argues for tagging a commit per correction.

## 3. Two kinds of change, and what they share

The two kinds are **deterministic code**, everything CDD runs as code: diagram layout and rendering, node editing, the graph, sync between formats, coded rules and hooks, install and git handling; and **guidance**, the prose an agent reads: practice markdown, rule files, robot briefs and prompts. The split is the one that changes how a fix is proven. Code gives the same result every time it runs; guidance gives a different run each time. Layout code, tools and coded rules are all code, are all proven the same way, and are no longer kept apart.

**What both share:**
- **One history: measures per commit.** Guidance lives in the repository, so a guidance version is a commit like any other. Every measure goes in the per-commit store that already exists (`harness/metrics`), and both kinds are compared with the last commit the same way.
- **One set of code measures for both:** code quality, performance (speed and memory against their targets), and violations reported by the scanners. For deterministic code they measure the code that was changed. For guidance they measure the code the agent wrote under the changed guidance, and guidance adds its run measures on top: interruptions and corrections by the person, reopens, completion rate, runs per card, seconds and tokens per card (the table below).
- **A regression is a measure getting worse against the last commit.** A wrong fix shows the same way in both kinds.
- **A real case taken from a failure** sits beside the measures, so the failure that started the fix is checked for again.
- **A fix is accepted** when the measure it aimed at gets better and nothing else gets worse.

**What differs:**

| | Deterministic code | Guidance |
|---|---|---|
| **What fails** | a wrong answer, a refusal, slowness, lost data, a false or missed violation, or valid but poor output such as overlapping cards and crossing arrows | the agent ignores or misreads it |
| **Repeatable** | yes | no: the same guidance gives different runs |
| **Graded by** | code: specs, measures per commit, and for drawn output the layout scores (overlaps, edge crossings, bends, edge length) over a fixed set of real diagrams | run measures: interruptions and corrections by the person, reopens, completion rate, runs per card, seconds and tokens per card, on top of the shared code measures of the code written under the guidance; then a judge calibrated on the person's labels |
| **The real case kept from a failure** | a spec from the real call that failed, or the diagram that came out badly, added to the fixed set | a golden output: the starting input (card, brief, files) and the output the person accepted, compared by code checks first, then the calibrated judge |
| **Runs to prove a fix** | one | several; success is a rate (pass^k) |
| **Feedback time** | seconds (unit) to minutes (heavy) | minutes to hours per run |
| **Where the fix goes** | the code, or a new or corrected coded rule | a coded rule or hook first (which turns the fix into deterministic code), then the tool, and a prose rule last |
| **Typical wrong fix** | a better result on one case and a worse one on others, such as one diagram improved and others made worse, or a coded rule that reports a false violation | prose the agent ignores, or prose that crowds out other prose rules |

The repository already has the per-commit fact store (`harness/metrics`) that deterministic code needs. It is nearly empty, so it is the natural home for layout scores and test history. Guidance needs a per-run store, which today exists only as `robot-runs.jsonl` with no quality score.

## 4. Git

This agrees with the person's view, and the research supports it:
- **Drop the planned per-correction commits and the `Cdd-Correction` / `Cdd-Corrects` trailers.** No source finds value in them.
- **Use git for "when did this get worse".** Scores keyed by commit, plus reverts and rework commits, show when a change was poor. The per-commit fact store already does this.
- **Keep the card id in commit messages** (already "card <id>" on 57% of commits), and make it reliable. That one link joins commits to runs, and nothing more is needed in git.

## 5. Measures: what good and bad look like

Candidate measures, to choose from in the grill. Each needs a baseline run and history.

| Measure | Kind | Good is | Source today |
|---|---|---|---|
| Card done without the person stepping in | C | rises | card steps, interruptions |
| Card reopened or reworked after "done" (premature completion) | C | falls | card state, rework commits |
| Person corrections per card | C | falls | transcripts (not recorded) |
| Repeat corrections: same correction again | C | falls toward zero | not recorded |
| Architecture rule violations introduced per card | B/C | falls | violation-history (no card id) |
| Wall-clock per card, and runs needing a human to unstick | B/C | falls | robot-runs seconds; slow-calls card |
| Calls over 10 seconds | B | falls | breaks-told (latest only) |
| Unit and heavy pass rate per commit | B | stays at 100% | test-runs (latest and previous only) |
| Layout scores: overlaps, crossings, bends on a fixed diagram set | A | falls, never rises | none |
| Mockup fidelity: built screen matches the given design | C | rises | e2e results, never judged |

## 6. Tracing: what is missing

To trace what happened between robot archives, chats and commits, each run record needs:
- the card id;
- the robot's own transcript id, not only the lead chat's;
- the commits made;
- the validation runs made, with card and chat;
- the corrections given.

Today the card id is missing from violation history and from change-log lines. The robot's transcript is missing everywhere. Corrections are recorded nowhere. Consolidation means one run record that points to all of these, not more stores.

The run log itself has defects, seen on card 92a30153e17a (graph-fixes, 2026-12-15): three runs written as seven lines, no run saying "done" although the card was finished and passed the judge, and a first run of 40,184 seconds (11 hours), which counts waiting as well as work. Across the log 41 of 980 lines are repeats. No line says why a run stopped. The MVP's run record fixes all four: one line per run, the finishing run always recorded (the lead's too), working seconds kept apart from waiting, and a reason for stopping.

## 7. Failure catalogue (candidates, to be vetted by MVP 1)

Every failure category is described the same way, in one table. The **dimension** says where the cause sits:

- **Deterministic code:** diagram layout and rendering, the graph, node editing, sync between formats, install, git handling, and the coded rules (scanners and hooks that report or refuse).
- **Orchestration:** the prompt queue, robots and the lead.
- **Guidance quality:** what the prose rules and briefs say.
- **Guidance delivery:** whether the right prose reaches the agent when it applies.
- **Context use:** whether the project's own context is carried into the work: the story map and scenarios, the session brief's requirements and technical constraints, module cards and decision records, existing screens, mockups and code, and the knowledge graph that links them. Guidance says how to work; context says what this project already has and needs. Context lost between fidelities (scenarios written, then tests built without them) is the typical case.
- **Agent conduct:** the agent did the wrong thing with the guidance in front of it. Each category here is a symptom until it is root-caused; its fix then lands in one of the other dimensions.

Evidence is from 2026-12-01 to 2026-12-16 unless dated otherwise: 3,557 work commits (about half of them fixes), 2,124 messages typed by the person (about 40% of them corrections, read from 160 hand-labelled samples), 980 robot run lines over 567 cards, and the committed diagrams. Commit counts come from a pattern match checked by reading samples (about 75 to 80% of matches are real fixes) and overlap, so read them as a ranking. "Corrections n/32" is the share in one hand-read sample of 32 corrections. Research files: `research/research-commits.md`, `research/research-corrections.md`, `research/research-layout.md` and the layout scorer `research/layout_score.py`, beside this document.

Fix level is the ladder of section 2, point 5: **1** a coded rule or hook that refuses the wrong action, **2** a change to the tool so the wrong result cannot be produced, **3** a prose rule. The case kept follows section 3: a diagram added to the fixed layout set, a spec from the real call, or a golden output.

| Dimension | Category | What goes wrong | Evidence (counts, examples) | Where the fix goes | Fix level | Evaluated by (today's value) | Case kept |
|---|---|---|---|---|---|---|---|
| Deterministic code | Arrows through or along cards, crossings | arrows cut through cards, run along each other, cross needlessly | 7+ fix commits (687a113f6, 861b06cfa); IA correction 2026-11-06 | `class_layout.py` routing; `drawio_ux.mjs` | 2, with counts from the 10 drawio scanners (1) | arrows through other cards and crossings per committed diagram: kanban-model 190 and 1,382; session-model 46 and 428 | the diagram, in the fixed layout set |
| Deterministic code | Drawings too wide | a drawing too wide to read | 04b804010 ("2252 wide, not 68000"), fa50d1eec; corrections logs: 77,000 px thin slice, 128,528 px story map | `diagram_story_map.py` grid | 2 | width and aspect: story-map.drawio 45,330 x 461 (98:1); story-map.whiteboard 132,534 px | story map and thin slice in the fixed set |
| Deterministic code | Cards overlap | cards drawn over each other | 874720c4d, dcd4adcfe | layout code; whiteboard writer | 2 | card overlaps: story-map.whiteboard 125, ooad-model 15, session-model 7 | the diagram |
| Deterministic code | Person's layout lost on re-render | cards a person moved jump back | most frequent layout complaint in December: a088c17d4, df682a8ff, b60b5d27b | `story_map_places.py`, kept positions in class layout | 2 | a spec: positions a person set survive a re-render | a spec from the real re-render |
| Deterministic code | Slowness and memory | node tools, graph loads and refreshes over their targets | 465 fix commits (48 in Oct to Nov); card 2f5349326f11 took 158 commits; 19 calls over their limit (0f84010f7, about 2.5 min) | graph, refresh, node tools | 2, held by per-commit speed budgets (1) | speed against scenario targets per commit; slow calls per run | a heavy budget spec |
| Deterministic code | Lost edits and stale content | an edit lost, or a screen shows old content | lost edits 180 (5d2984f61, a628d95b7); stale content 140 (698cc19fd); refresh and read-again 301 | change log, refresh, persistent nodes | 2 | specs; no measure counts lost edits today | spec from the real call |
| Deterministic code | Identity breaks on rename or join | a rename or move breaks the link between nodes | 301 fix commits (7f59e5eac) | graph identity, paths | 2 | specs | spec from the real call |
| Deterministic code | Formats out of sync | markdown, drawio and whiteboard disagree | 225 fix commits (fddf2f9dc) | sync, `format-alignment` | 2, with `diagnose_alignment` as a coded check (1) | alignment differences per commit (not recorded yet) | spec |
| Deterministic code | Tool refuses or raises | a node tool errors or refuses a valid call | 408 fix commits (a297e7916, 8b6a5a91d) | the tool | 2 | tool-call error rate per run, the signal Cursor tracks (not recorded yet) | spec from the real call |
| Deterministic code | Git and worktree damage | work lost or a worktree broken | 61 fix commits (f16c42a86, 08d5846c0) | `space/repo`, session checkout | 1: a hook refusing destructive git commands | specs; incidents per week | spec |
| Deterministic code | Install, restart, environment | the server or install breaks the session | 201 fix commits | installer, cdd server | 2 | server faults per day (`server-faults.log`) | heavy spec |
| Deterministic code | Wrong violations | a rule flags correct work, misses real faults, crashes, or costs too much | about 20 to 30 genuine rule fixes: false (858fee22f, c832c297a), crash (4b75deab0), cost (87ee8b7c8, 1.8 million edges; a 116 MB violation history) | the rule in `practices/*/rules` | 1 | each rule's failing and repaired examples (`rule_examples.py`); violation count per commit, any jump explained | a rule example from the real file |
| Orchestration | Runs stop with the card not done | robot stops, card handed out again, person steps in | 980 log lines are 873 real runs over 567 cards; 63.6% stopped not done, but 217 of the 270 cards whose last robot run was not done were archived done, finished by the lead whose runs are not recorded; 22.8% of cards needed more than one run, one card 29 | queue hand-out, run recording | 2: record why each run stopped, then fix by reason | runs per card; share stopped not done; working seconds per card (median 644 s per card, 81 lines over an hour, includes waiting) | the card's runs |
| Orchestration | Runs cost too much | a run takes far more tokens or time than its card needs: repeated work, too much loaded, too little context passed | median 259k tokens per card; about 30k tokens loaded before any work; corrections 4/32; no baseline for what a card should cost | briefs, hand-out prompt | 2: cut what is loaded, pass the card's context | tokens and working seconds per card; words loaded per run | golden output |
| Guidance quality | Rules reversed within days | a rule says one thing, then the opposite | hand edits by robots reversed 4 times (36a91f824, 1e89404ab, 0dbcf0a1b, c8621de20); push procedure 3 versions; slow-call threshold 5, 10, 30 s, files still disagree; 92% of guidance re-changes within 2 days | the setting, in one place | 1: a value used by code lives in code; a spec checks prose quotes it | contradictions found by spec; re-changes within 2 days | none: the spec is the check |
| Guidance quality | Brief drift | briefs grow by incident, duplicate rule files, never shrink | 104 brief commits; global brief 531 to 3,438 words in 5 days; 33 of 73 points duplicate a loaded file | `.cdd` briefs, `cdd_guidance` | 1: a word budget spec per brief; then move points to code or practices | words per brief; duplicate points | none |
| Context use | Context not carried across practices, fidelities and formats | what the knowledge graph already holds is not used: work at one fidelity or practice built without what an earlier one produced; something built new when it already exists; a change made in one place and left undone in the places the graph links to it; one format changed and the others not | scenarios written, then tests built without them ("Read the scenarios and answer the open questions", 2026-12-10); "why would you create all this new code when it already exists?" (2026-12-09); this increment's mockups did not start from the existing pages although told many times ("i gave to the /practices-ux-ux-mockup tool ... do it properly", 2026-12-07); common controls moved to the guidance panel but still kept in the other UIs; corrections 7/32 for UX or practice guidance ignored | generate and the card hand-out, for every practice, from the knowledge graph | 1: a coded rule, one for all practices, that every node links to the node it came from at the fidelity before, and copied blocks counted per commit; 2: generate hands the agent the earlier nodes, the existing nodes of the same kind and, for a change, every place the graph links to it as steps on the card | context coverage per commit (share of nodes linked to their earlier node, per practice and fidelity; copied blocks; not recorded yet); corrections tagged | golden output |
| Context use | What was asked did not reach the work | what the person asked for, written or spoken, is only partly done or must be asked again: the session brief's requirements and technical constraints, the ticket or card, or the conversation around the ask (what it was about, why, what was already decided), lost between turns, after a long chat is summarised, in the hand-off to a robot, or in a new chat | the person: the session brief's requirements and constraints half ignored; the same point repeated across chats and days ("told a million times"); robots get a card's text, not the conversation it came from | card and hand-off; session brief | 2: each requirement and constraint becomes a step or check on the card, and a card made from the person's message carries the person's words and the decisions around them into the hand-off; 1: a check that such a card quotes the message, and code checks for constraints code can decide | share of requirements met, judged per card; corrections that repeat an earlier one (neither recorded yet) | golden output |
| Context use | Decisions and design not followed | module cards, decision records and the architecture they set not read or not followed | 58 fix commits; corrections 3/32 ("you forgot the architecture 3 times!"); graph worker built at length, then removed by CDR 0008 | queue hand-out, hooks | 2: hand-out puts the module context and decision records of the files a card touches in the robot's prompt; 1: dependency scanners | corrections tagged; scanner violations | golden output |
| Agent conduct | Work treated as fine when it is not | a card or step reported done when it is not, or a failure seen and passed over | 26 commits make red specs green after an earlier change; corrections 7/32 ("queue still empty"); 11.2% of cards with a done run had another run later; failures ignored named in the corrections; 8 of 1,339 done cards reopened (the queue records no reopen event) | `item.done`, `item-step.done`; a hook on failing tool results | 1: done refused until the specs of the files the card touched ran green after its last change, and a failing tool result puts a card on the queue | rework after done per card (11.2% today); failures in tool results with no card; corrections tagged | golden output |
| Agent conduct | Wrong call on what to decide alone | the agent asks what it could decide or look up, or decides what it should not: work nobody asked for, the wrong card first, the wrong session | new from the corrections ("Stop asking ... just do it"; unrequested scope; wrong priority; wrong session), no count yet | tools, then prose | 1 for the wrong session (actions restricted to the active session); 3 otherwise | questions answered "just do it"; corrections tagged | golden output |
| Agent conduct | Design built, then torn out | a design built at length, then removed | graph worker: 148 fix commits, then CDR 0008 removed it (5c8ceb5c0); ViewsFirst removed (7e4c692ca) | design review before build | 3 now; open | fix commits on code later removed | none yet |

### Vetting: every category is a candidate until MVP 1 counts it

The table above is a starting list, not a finding. Error analysis works the other way round: read real cards first, name what went wrong in each (open coding), then group the names into categories (axial coding). Categories chosen up front tend to find themselves in the data. So MVP 1 vets this list:

1. **Read 20 to 50 cards without the table**, naming what went wrong in each in a few words.
2. **Then group those names.** A category stays only if at least 3 cards in the sample show it. A category no card shows is dropped, whoever proposed it. A name that fits no category becomes a new candidate.
3. **Tag the symptom and the cause separately.** The category is what was seen (premature completion, a screen built new). The cause is found by root-causing, and only then given a dimension (guidance missing a fact, a tool that does not hand over context). The table above mixes the two, and that has to stop before counting.

**How strong each candidate's evidence is today:**

| Strength | Categories | Why |
|---|---|---|
| **Counted, from several independent sources** | premature completion; context not carried across practices, fidelities and formats; slowness and memory; the four layout categories | each has a count from at least two of: fix commits, the hand-labelled corrections, the run log, the committed diagrams' scores |
| **Counted from one source only** | lost edits and stale content; identity breaks; formats out of sync; tool refuses or raises; git damage; install and restart; wrong violations; rules reversed; brief drift; runs stop not done; decisions and design not followed | fix commits found by a pattern (75 to 80% right, overlapping), or the run log with the lead's runs missing. Fix commits count work already done, not how often the failure still happens; "runs stop not done" is inflated by the missing lead runs |
| **One example, or the person's word, no count** | what was asked did not reach the work; wrong call on what to decide alone; design built, then torn out; runs cost too much | named by the person, from one or two examples, or from outside research; plausible, but nothing here shows how often. Several were named in this conversation because the person named them, which is the reason to vet them hardest |

**Merged on 2026-12-16, before counting:**
- "Requirements and constraints not met" and "the context of the ask lost" became **what was asked did not reach the work**: the same symptom, the request lost between where it was stated and where the work happens; whether it was written or spoken is a detail of the cause.
- "Premature completion" and "failures ignored" became **work treated as fine when it is not**.
- "Over-asking" and "unrequested scope, wrong priority, wrong session" became **wrong call on what to decide alone**: too little decided alone, or too much.
- "Inefficient robot use" became **runs cost too much**, a symptom measured in tokens and time.
- "Guidance missing what the agent needs to know" and "guidance crowded out" are **causes, not categories**, and moved to the cause list below.

Phase 0 can split any of these again if the cards show two different things.

**Causes found so far** (tagged when root-causing a failure, never counted as categories):
- guidance missing a fact the agent needs (example: the story tests held more detail than the scenario markdown, and the agent wrote markdown that conflicted with them);
- guidance crowded out by too much loaded text (IFScale, context rot);
- guidance contradicting itself (rules reversed within days);
- a tool that does not hand the agent the context it needs (the earlier fidelity's nodes, existing work, the places a change reaches);
- context lost in a hand-off or a summary.

**Overlaps still to settle when counting:**
- "Decisions and design not followed" overlaps "context not carried" for module cards, which are graph content.
- The deterministic tool categories come from commit messages, so they say where the fixing went, not what still fails. In MVP 1 they are counted from tool-call errors per run and failing specs instead.

**Reading the table:**
- **Where the fixes went:** about 85% of last increment's fix commits were in deterministic code other than layout, mostly the graph and node editing (`harness/graph` 579, `practices/stories` 416). Layout was 9% and guidance 9%.
- **The most repeated areas:** `harness/graph/graph.py` (150 fix commits), `story_map.py` (149), `opened_story_map.py` (126), `graph_reads.py` (118), `persistent_node.py` (115).
- **What the person corrects most:** premature completion and ignored UX or practice guidance, 7 of 32 each in the sample. Context use is the largest theme behind them: work built without the scenarios, the brief, the existing screens or the module context that the project already holds.
- **What has no fix at level 1 or 2 yet:** most of "wrong call on what to decide alone", and design reversals. These are the categories where a prose rule may be all there is, so they are measured before any rule is written.

### First reading: 395 cards since Friday 2026-12-11 (2026-12-16)

**How it was read.** `research/card_digests.py` wrote a digest of each card since 2026-12-11: its text, steps, every run with why it stopped, tool errors and report, and every interruption, answer and reopen. It read every card carrying such a signal (295), 60 other flagged cards and 40 clean cards chosen at random, 395 of the 1,048. Six readers, each a fresh agent that did none of the work, named what went wrong on each card in their own words first and only then matched a candidate category or proposed a new one (`reading/tags-0*.jsonl`). `research/category_counts.py` groups the new names under the category whose fix is the same and counts them (`reading/categories.md`).

**What the reading corrects in the data.** Most "interruption filed" scores were filed by the lead, folding a robot's slow call into a card, not by the person; the person's own words or act are on 131 of the 395 cards. Many cards exist to fix a defect, so the card's own text is the evidence of a tool failure even when its work went cleanly. Both are why 300 of the 395 show a failure: the selection is not a failure rate.

| Category | Cards | With the person's words | Signal that flags it without reading |
|---|---|---|---|
| Slowness and memory | 100 | 23 | slow calls over target and measured facts (exists) |
| Work treated as fine when it is not (includes defects found in review, specs left red, UI fixes never seen in the real app, regressions) | 74 | 31 | rework or reopen after done; a later card naming this card's commit |
| Context not carried across practices, fidelities and formats (includes a mechanism built beside an existing one, screens designed without looking at the running app) | 27 | 13 | graph history: nodes added that duplicate existing ones; links missing from the fidelity before |
| Tool refuses or raises | 27 | 11 | tool errors per run (exists) |
| Lost edits and stale content | 26 | 12 | count only |
| **new:** Tool writes wrong content (a node tool or render writes a wrong or broken file without failing) | 21 | 1 | format round trips over the kept examples |
| Identity breaks on rename or join | 15 | 4 | graph history: a node removed and one added in the same commit at the same place |
| What was asked did not reach the work (includes scope read narrower than meant: "EVERY NODE", "ALL practices") | 14 | 13 | corrections per card |
| **new:** Queue and hand-out errors (queue state out of step, answer misread, card taken from a working robot, near-miss slow calls filed as cards) | 13 | 7 | count only |
| **new:** Tests that cannot catch the fault (tests that pass whatever the code does, or test a path production does not take) | 13 | 8 | a fix commit whose new example would have passed before the fix |
| Formats out of sync | 8 | 2 | `diagnose_alignment` per commit |
| Install, restart, environment | 7 | 3 | `server-faults.log` |
| Design built, then torn out | 6 | 4 | graph history: nodes added and removed within 14 days |
| **new:** Wrong diagnosis or measurement (figures a re-count does not reproduce, a fix planned before the problem is shown real) | 6 | 1 | count only |
| **new:** Tests and runs leave files behind or remove others' (temporary folders, a destructive command, git damage) | 6 | 1 | count only |
| **new:** Told the person in words they cannot use (questions and reports in terms the person cannot follow: "noidea") | 5 | 0 (the person's words are in answers the counter did not credit) | count only |
| **new:** Hand edit or missing node tool | 4 | 0 | hand-edit refusals and tool coverage (`NodeToolCoverage`) |
| Wrong call on what to decide alone | 3 | 3 | count only |
| Guidance wrong or contradictory (absorbs rules reversed and brief drift: no card showed either directly) | 3 | 0 | brief word budget; count only |
| Wrong violations | 3 | 1 | violations accepted as wrong |

**Kept:** every category of 3 cards or more above. **Not shown by any card, kept on other evidence:** the four layout categories (one card in all) and runs cost too much (2). Layout complaints come in chat and in the fix commits, not on cards, so a card reading cannot count them; their count comes from the layout scores. **Dropped:** decisions and design not followed (no card; its cards read as context not carried), rules reversed within days and brief drift as categories of their own (merged into guidance wrong or contradictory).

**What it says to fix first.** Slowness is the largest by far but mostly reported by robots and the lead; the person's own words fall most on *work treated as fine when it is not* (31), *context not carried* (13), *what was asked did not reach the work* (13) and *lost edits and stale content* (12). Two new categories are about the tools' own honesty: *tool writes wrong content* (21) and *tests that cannot catch the fault* (13), and each hides the others, since work built on a wrong file or a test that cannot fail is then treated as fine.

**Limits.** One reading, by agents, not yet checked by the person: the person's correction of the tags is the next step, and each correction is kept beside the reader's tag. The 295 signalled cards outweigh the 100 sampled, so the counts rank categories, they do not give rates.

### Robot brief review (2026-12-15)

A robot loads about 8,000 to 8,800 words of robot guidance alone: the queue's standing rules (1,555 words), `robot-cdd-tools.md` (701), and the global, repository and session briefs. The always-on rules come on top of that. Each of the 73 points in the five briefs was sorted by where it belongs:

| Where it belongs | Points |
|---|---|
| Duplicates a rule file or AGENTS.md that is already loaded | 33 |
| Universal guidance, belongs in `cdd_guidance` | 20 |
| Could be a code check, a hook or a tool permission instead of prose | 19 |
| Truly a robot brief point, keep | 12 |
| This repository only | 11 |
| Obsolete or contradicted | 10 |
| One session only | 7 |

A point can belong in two places, so the counts add up to more than 73.

**How the briefs grow:**
- Almost every change since 2026-12-13 reacts to one incident, with the person's quote and the incident's story.
- Rule-file changes are copied into the brief in the same commit.
- Little is ever removed. Four times a newer line says "this comes before every other line" instead of the old line being edited, so contradictions build up:
  - "fix, never card" against AGENTS.md "Failures and robots";
  - judging per card against judging per theme;
  - when heavy specs run;
  - half a minute against 10 seconds for a slow call.
- The global brief went from 531 words on 2026-12-10 to 3,438, adding about 1,200 words on 2026-12-15 alone.

**Cleanup estimate:**
- **Delete the duplicates:** saves about 2,300 words.
- **Settle the contradictions.**
- **Move universal points into `cdd_guidance`:** review before work, removing only on the person's word, the push procedure, the lead and judge rules.
- **Turn points into checks:**
  - report-form lines (Reviewed, Removed, Stories to test);
  - a Bash hook refusing banned git commands and plain `mamba`;
  - taking `queue.new_item`, `sessions.switch` and the `ticket.*` tools away from robots;
  - fixing the bug that makes "try sessions in a clone" necessary.
- **Hold each brief to a word budget with a spec:** global 800, repository 500, session 400.

That brings a robot's load from about 8,500 words to about 3,700.

## 8. Shape of an MVP (for the grill to settle)

The smallest loop the sources agree on, fitted to what exists:

1. **Run record.** Move `robot-runs.jsonl` out of `~/.claude/cdd-chats/<chat>/` into the session folder beside the card archives, `.sessions/<session>/queue-archive/`, so it is committed, travels with the session's branch, merges to main and moves to `.sessions/_complete/<session>/` when the session closes. Nothing of CDD's own is kept under `~/.claude`. Today the log sits there per chat, out of git, so runs from other machines and robots cannot be joined. Extend it into one record per card run with these fields:
   - card;
   - robot, with a pointer to its transcript (chat and agent id) and a digest of it, never the transcript itself. Robot transcripts measured 2026-12-16: 2,270 files, 5.8 GB, median 1.7 MB, 90th percentile 4.5 MB, largest 96 MB, so committing them is out. The digest, written when the run ends, is a few kilobytes: the tool calls in order with their seconds, files read and written, errors, tokens, and the robot's final report. Claude Code can delete old transcripts on its own (its `cleanupPeriodDays` setting), although robot transcripts on this machine still reach back to 2026-10-22; the digest keeps what error analysis reads whatever happens to them. Only a run kept as a golden output keeps its whole transcript, compressed, beside its case;
   - lead chat;
   - guidance version (commit of `cdd_guidance/`);
   - commits made;
   - validate runs;
   - outcome;
   - seconds;
   - why it stopped.
2. **Signals attached to the run.** Each correction, reopen, interruption, judge verdict and slow call is written as an entry on the run record it happened in, by the tool that already sees it. Langfuse and Braintrust call such an entry a **score**: a name (what kind of signal), a value that can be counted (a number, pass or fail, or a failure category), who gave it (the person, a judge or a tool), when, and an optional note. Because every signal has that one form, they can be counted per run, per category and per commit; today they are free text that nothing counts. `corrections.log`, the orphan corrections document and session-log notes are retired.
3. **Error analysis.** A **run** is every turn of one robot, or of the lead chat, on one card, from when work starts until it stops (one line of `robot-runs.jsonl` today). It stops for one of five reasons, kept as the run's `why_stopped`: **done** (a success unless a later run or a reopen shows it was not: premature completion); **waiting on a decision** from the person (a failure when it should have known the answer); **failed** (an error, a tool refusal, a crash); **interrupted by the person** (the strongest correction signal, with what the person said as its note); **ran out** (context full, a time limit, the robot gone after a restart). The next run on the card starts where the last one stopped. A card often has several runs: the log's 980 lines are 873 real runs over 567 cards (107 lines are later turns of the same robot, 14 are repeats); 77.2% of cards had one run, the 90th percentile 3, the most 29. A session groups cards; a step is a line inside a run's digest, not a unit of its own. The run is what is recorded and scored, but the **card with all its runs** is what is read, because premature completion and endless retries show only across runs. A tool lists recent cards with their runs and signals; the person and the lead read 20 to 50 cards, tag each with a failure category (section 7), and count them. A card the lead works itself, with no robot, is recorded as a run too; today it is not.
4. **Cases.** What a regression case is depends on the kind of change (section 3):
   - **Every kind:** the regression check is the shared measures compared with the last commit (section 3), so most of it needs no case written by hand.
   - **Deterministic code:** a failure found in real use adds a spec from the real call, or its diagram to the fixed layout set when the output is drawn.
   - **Guidance:** for the top categories, keep the real run as a golden output: its starting input and the output the person accepted. A new run on that input is compared with it, by code checks first (files written, tools called, steps done), then by a judge prompt calibrated on the person's labels.
5. **Fix at the most deterministic level, and re-run.** Use a coded rule or hook first, then the tool, and a prose rule last (section 2, point 5). Re-run the category's cases after the fix. The fix is accepted when the category's count falls, no measure or violation count gets worse against the last commit, and no golden output stops matching. Scores go in the per-commit fact store, which already exists.

> **2026-12-16:** the design of MVP 1's code is `evals-model.md` (`harness/evals`), and `evals-review.md` compares it with what labs and practitioners do, describes the second pass over the commit history (graph deltas joined to the run logs) and the optional human pass. Where this plan and those two disagree, those two hold.

### MVP 1 plan

Three phases. Each ends with something the person can check.

**Phase 0: convert what already exists into the run record, then read it.** The data for past runs is already here, so the run record's format is built and proved on it rather than waited for:
1. **A converter** writes the run record (the fields of section 8, step 1) for every past run from what exists:
   - `robot-runs.jsonl`: 980 lines, made into 873 runs by joining a robot's later turns and dropping repeats;
   - the robot transcripts (back to 2026-10-22): run id, transcript pointer, digest, working seconds apart from waiting (from the gaps between turns), tool-call errors, and why the run stopped (from its last turns);
   - the lead's chat transcripts: the lead's own runs on a card, found by the queue tool calls that name the card;
   - the card archives: interruptions (`add_interruption` steps), each counted as a correction, and done, reopen and send-back events found by comparing one snapshot of a card with the next;
   - git: the commits naming the card, and the guidance commit at the time the run started;
   - the person's messages: corrections classified by a small model and tied to a card where the transcript allows (about 30 to 47% today).
2. **Read 30 cards** of the current increment in that form, without the catalogue; name each failure, group the names, and vet section 7's candidates (3 cards or more to stay).

Done when: every past run since 2026-12-01 is in the run record, and a counted list of categories exists, each with its cards.

**Phase 0 so far (2026-12-16).** The converter (`research/convert_runs.py`, its spec `research/convert_runs_spec.py`, and `research/place_runs.py`) turned every transcript into run records: 3,491 runs from 2026-11-17, when the queue's cards begin, to 2026-12-16, written to each session's `queue-archive/runs.jsonl` (about 10 MB in all, `main` 6.8 MB). Transcripts reach back to 2026-10-22, but runs before the queue have no card, so they are not runs by this definition. Each run carries its digest and the commits naming its card, with files, lines added and removed, specs and guidance files changed. The baseline (`research/baseline.py`, output in `research/baseline-2026-12-16.txt`):

| Measure | Value | How far to trust it |
|---|---|---|
| Runs | 1,105 robot, 123 review, 2,263 lead | firm |
| Robot cards needing more than one run | 41.2% (median 1, 90th percentile 4, most 41) | inflated: a robot run that names several cards counts for each |
| Rework after done | 2.5% (3 of 119) on cards whose runs name only that card; 29.5% over all robot cards | **not measurable from the past data**: a run naming several cards records one done for all of them. Needs phase 1's dated done and reopen events per card |
| Why robot runs stopped | stopped not done 422, unknown 313, done 311, waiting on a decision 27, ran out 24, interrupted 8 | the 313 unknown, all before the queue kept outcomes, need reading |
| Working seconds per robot card | median 1,096, 90th percentile 7,286; waiting apart, median 0 | firm: working and waiting now kept apart |
| Output tokens per robot card | median 135,522 | firm |
| Context at its fullest per robot run | median 274,325 tokens, 90th percentile 366,219 | firm |
| Robot runs whose context filled and was summarised | 17.2% | firm |
| Tool errors per robot run | median 1, 90th percentile 6 | firm (includes hook refusals) |
| Cards with a correction | 15.8% (332 of 2,100) | firm for what is recorded; most corrections are filed by the lead, not in a turn tied to a card |
| Robot cards reviewed by a judge | 11.6% | firm |

**What the conversion taught:**
- **Interruptions:** 240 found; read one by one, 97 were corrections, 107 were not (new directions, questions, approvals, system text) and 36 could not be told and count as corrections. Counting every interruption as a correction would have doubled the count. Only 36 of them fall in a lead turn tied to a card; the rest happened in turns that touched no card, so the lead's filing (`add_interruption`, 332) is what ties most corrections to a card today. Labels: `research/interruption-labels.json`.
- **Reviews are not rework.** Almost every run after a done run was a judge reading the card's commits, so reviews are a run kind of their own; true rework, such as card 1d01cf80a60d sent back as "not done until its examples are seen failing without the fix", is rare in the clean subset.
- **Card ids:** the last part of a chat id has the same shape as a card id, which first gave one card 238 runs; the converter now reads a card id only when it stands alone.
- **Per-commit measures are the graph's own history (the person, 2026-12-16: "save the graph in its entirety, track every change by committing the deltas, read metrics of the base, track deltas by reading the changed facts and measures and violations").** No second store of measures: the graph already keeps each node's code measures and the rules it breaks, so its history is the measure history.
  - **Where:** `refs/graph-history/main` in this repository, a ref outside branches, so no clone or plain fetch brings it and no release holds it (releases are tags on main). Each commit holds one file, `graph.json`, made with git's plain commands; nothing is checked out and the live graph stays where it is, the one `.sessions/main/graph.json` of the checkout.
  - **How:** `research/graph_history.py` builds the whole graph once at a191cd072 (2026-11-17), with today's CDD code, in a scratch worktree, then walks main's 3,452 commits since: each is checked out there, the files it changed are refreshed in the graph, and the graph is committed again. Each history commit names its source commit, its cards and the CDD commit that built it. Every commit is measured with today's choice of tools and limits (`code_measures` in today's `.context/config.json`): before 2026-11-22 the config chose none, so the graphs of those commits held no code measure at all.
  - **Diffable:** `graph.json` is now saved a record to a line (`harness/graph/json_parts.py`) and in a fixed order, nodes by id and edges by parent, kind and the child's file (`harness/graph/saved_graph.py`), so a save after a refresh lists every unchanged record where it was and a commit's diff is its own change: a one-line commit to `queue-view.tsx` is 2 lines of graph diff, where it was 47.
  - **Reading it:** `research/graph_deltas.py` reads each commit's diff into the nodes added and removed, the measures that changed (where a node sits in its file is left out, since an edit above moves it) and the violations added and removed by rule. The trend is the start graph's totals plus the deltas.
  - **Checked against lizard:** `research/commit_deltas.py` measured every commit's changed files with lizard and radon (5,166 commits, 35 minutes, `.sessions/main/queue-archive/commit-deltas.jsonl`). It counts test files too, which the graph's production measures leave out; on the first commit both found one new function over the paths limit. It is a check only, removed once the graph history is checked against it.
- **Still to decide:** whether the cdd server commits the graph to `refs/graph-history/main` itself after each commit lands on main (phase 1), so the history needs no rebuild.
- **The reading for the categories starts with every card since Friday 2026-12-11** (the person: that week ran across a good run of the most common failures), then fills to 30 or more cards from the weeks before, so the categories rest on the common cases first.

**Phase 1: keep recording in the same format (code).** Only what the past data cannot give is new:
1. **The queue writes the run record itself** for each new run, through the same code as the converter, in `.sessions/<session>/queue-archive/`.
2. **Dated queue events** for done, reopen, interruption and send-back, instead of overwriting `is_done`, so they are recorded rather than inferred from snapshots.
3. **`add_interruption` carries the person's message id**, so a correction is tied to its card every time instead of 30 to 47% of the time. Each interruption is classified as a correction or not from the person's next message where that message makes it clear; only an interruption whose words cannot tell counts as a correction by default (the person, 2026-12-16). The converter ties each interruption to the lead run it happened in, so its card is known exactly.
4. **Per-commit measures** into `harness/metrics`, compared with the previous measured commit: whole-repository violation counts, Clean Engineering's code measures, layout scores on the 9 diagrams (`research/layout_score.py`), context coverage, speed and memory against targets. Past commits can be measured too, by checking them out, for a baseline.
5. **One error-analysis list** of a week's cards with their runs and scores.

Done when: a week of new work is recorded with no gaps, and every metric in the table below has a value.

**Phase 2: fix and prove.** Take the top two or three vetted categories, root-cause each, fix at the most deterministic level, keep a case for each (a spec, a diagram in the fixed set, or a golden output re-run by hand at first), and compare the three proving measures over two weeks against the baseline from phase 0's converted runs.

**Left out of MVP 1:** an automatic re-run harness for golden outputs, a calibrated judge, and guidance cleanup such as the robot brief review (a fix to choose only if phase 0's counts point to it).

**Phase 3: retire every older correction and improvement mechanism (the person, 2026-12-16: "we don't want leftovers").** Each one goes in a single pass once its replacement from phase 1 is recording, as the `no-legacy-api-after-refactor` rule asks: the code, its specs, its registrations, its installed skills and commands, and every mention in guidance and context go together, so nothing still teaches or calls the old way. Code and story map changes go through the node tools.

| Retire | Where it is | Replaced by | What goes with it |
|---|---|---|---|
| `/repair` and `/verify_fix` (0 calls) | `cdd_guidance/actions/improvement/` (`improvement.py`, `repair.md`, its spec) | error analysis, cases and the fix ladder | its entries in `harness/guidance/action_catalogue.py`, `harness/diagnostics/guidance_diagnostics.py` and `guidance_probe.py`, the catalogue generator and installer specs that list it, the installed `actions-improvement-*` skills, and `catalog/workflow.md` (the /repair and /verify_fix lines and Scenario 4's repair steps) |
| `corrections.log` (29 files, read by nothing) | the Learning From Corrections rule, `cdd_guidance/rules/learning-from-corrections.md` and `cdd_guidance/rules/corrections.log` | interruptions and corrections scored on run records | the rule keeps its first part (fix the behaviour where it comes from, never in an `AGENTS.md`) and loses the log; the 29 files are read into phase 0's error-analysis list first, then removed; the mentions in `cdd_guidance/actions/sketch/sketch.md`, `cdd_guidance/practices/kanban/strategies/new-user-story.md` and the module contexts of `cdd_guidance/rules`, `harness`, `harness/chat-ui` and `space/repo` |
| Session-log notes: `/append-log`, `/mark-loop`, `/read-loop` (5 calls) | `space/session/session.py` (`append_log`, `mark_loop`, `read_loop`) and `space/session/session_log.py` (`read_loop`) | run records | their slash commands and skills; `session.log` itself stays, as the trace of tool calls |
| The handoff's "corrections document" (an orphan) | `space/session/HANDOFF-FORMAT.md` | the error-analysis list | the section telling the writer to find `corrections.md` and list its top rules |
| `robot-runs.jsonl` under `~/.claude/cdd-chats/` | `tools/prompt_queue/prompt_queue.py` (`ROBOT_RUNS_FILE`, `record_run`, read by `queue.robot_runs`) and its specs | the run record in `.sessions/<session>/queue-archive/runs.jsonl` | `bot.record_run` writes the run record instead; `queue.robot_runs` reads it |
| The planned commit-per-correction design (`Cdd-Correction` and `Cdd-Corrects` trailers, never built) | the story map (`.context/story-map.md`): the stories under "track the change in git" that ask for it, **Offer Correction Log Entry**, and the Repair Guidance From Mistakes increment; `space/repo/.context/module-context.md` and `repo-model.md`; `.context/main-sketch.md` | the card id in the commit message (section 4) | each story's scenarios and story tests, removed through the story map's node tools |
| Stores the measures research found useless: `queue-band-perf.log` | `tools/prompt_queue/hooks/queue/band-perf.ts` | speed and memory measured per commit | the log and the code that writes it |

**Kept, because they are part of the new loop:** the failing and repaired example of each rule (they are the cases of the coded rules), the Fix this one / Fix rule / Fix all buttons (the way a fix is asked for), validation reports and `violation-history.jsonl` (the commit checks' violation counts), the slow-call watch and its card (only its history moves to the per-commit measures), `item.add_interruption` (it gains the person's message id in phase 1), and `session.log`.

**Left as they are:** the dated design-canvas versions under `harness/.context/ux/design-canvas/version-*` mention `Cdd-Correction` and `corrections.log` in their walks. They record what an old version showed, so they are history, not guidance; changing them would rewrite that record. The grill answers stay for the same reason.

### The evaluator: what runs it, and how often

The evaluator is not one program. It is four checks that run at different times, from cheap and automatic to slow and read by a person, so each signal is found as early as it can be found.

| Check | What runs it | When | What it does | Who reads the result |
|---|---|---|---|---|
| **1. Run checks** | the cdd server, when a run ends (`bot.record_run` for a robot, the end of a lead turn) | every run | writes the run record and its scores from code alone: why it stopped, working and waiting seconds, tokens, tool errors, slow calls, interruptions, the commits it made; marks the run before it as **reworked** when a card that ended done gets another run | nobody at once; they feed the counts |
| **2. Commit checks** | the cdd server in the background after each commit; heavy budget specs batched | every commit; heavy specs when the person says yes, as the test-timing rule asks | whole-repository violation counts, code measures, layout scores on the fixed set, context coverage, speed and memory against targets, each compared with the previous measured commit; a measure that got worse becomes a score on the runs that made the commit | the lead, when a measure got worse: it goes on the queue as a failure |
| **3. Error analysis** | an **evaluator robot** on the prompt queue: a fresh agent given only the run records, never the robot or lead that did the work, so it is not anchored on their account (the sceptical evaluator of section 2) | once a week | lists the week's cards with all their runs and scores; names what went wrong in each, tags symptom and cause apart, labels what code could not decide (unknown stops, typed corrections), and counts per category | **the person**, about half an hour a week: corrects the tags and the counts, and chooses the categories to fix |
| **4. Case re-runs** | the evaluator robot, on the person's yes | when a commit changes prose guidance that a kept case covers, batched | re-runs the golden outputs of that category and compares each with its accepted output, code checks first | the person, for any case that stopped matching |

**How often, in short:** checks 1 and 2 on every run and commit, automatically; check 3 weekly; check 4 only when guidance changes, because each re-run of a guidance case costs about 10 minutes and 240k tokens.

**What the person does:** reads the weekly counts and the cards behind the top categories, corrects tags, and says yes to the batched heavy specs and case re-runs. Nothing else waits on the person.

### MVP 1 metrics

Every metric below has a definition, a source and today's value from the research (`research/research-measures.md`). "Not recorded" means the MVP has to start recording it; the value is the baseline the MVP is judged against.

**Run measures** (per card, read per week and per guidance commit):

| Metric | Definition | Source | Today |
|---|---|---|---|
| **Done in one run** | share of cards whose first run ends done, with no interruption, correction or later run within 7 days | run records and scores | not recorded; 77.2% of cards had one robot run, 8.4% of cards had an interruption |
| **Rework after done** | share of cards with a done run that get another run or a reopen within 7 days | run records; a dated reopen event in the queue | 11.2% |
| **Corrections per card** | corrections by the person tied to a card, by category | classifier over the person's messages (below) | not recorded; about 40% of 2,124 typed messages are corrections; corrections.log caught about 4% |
| **Runs stopped not done** | share of runs, split by why they stopped | `why_stopped` | 63.6%, overstated because the lead's finishing runs are missing |
| **Working seconds per card** | seconds working, apart from waiting | run digest | median 644 s including waiting |
| **Tokens per card** | tokens over all runs of a card | run records | median 259k |
| **Guidance loaded per run** | words of rules, briefs and injected instructions a run starts with | hand-out | about 8,500 words of robot guidance plus 16,400 always-on |
| **Tool-call errors per run** | node tool errors and refusals per run | run digest | not recorded |

**Per-commit measures** (compared with the previous measured commit):

| Metric | Definition | Source | Today |
|---|---|---|---|
| **New violations** | violations of a whole check of the repository, new against the last commit | scanners, whole-check counts into `harness/metrics` | not comparable: 122 of 126 recorded runs checked one file |
| **Code quality** | Clean Engineering's measures (paths through a function, class complexity, coupling, cohesion, file length, copied blocks, and the rest), count of nodes worse than the last commit | `clean_engineering/measures` into `harness/metrics` | computed on graph nodes, never stored per commit |
| **Speed and memory against targets** | each scenario's speed target and each operation's memory target, measured | heavy budget specs into `.context/measured-facts/` | 3 speed facts, both from 2026-12-14; no memory fact recorded yet, although 62 fix commits last increment quote memory in MB or GB (3 in October and November) |
| **Context coverage** | share of nodes linked to the node they came from at the fidelity before, per practice and fidelity (scenarios to tests, model to code, mockup to screen are instances), and copied blocks | the knowledge graph's links; Clean Engineering's copied-blocks measure | not recorded |
| **Layout scores** | card overlaps, arrows through other cards, arrows back through their own card, crossings per arrow, width and aspect, over the fixed set of 9 diagrams | `research/layout_score.py` into `harness/metrics` | kanban-model 190 arrows through cards and 1,382 crossings; story-map.whiteboard 125 overlaps and 132,534 px wide |

**The three that prove the MVP works:** rework after done falls (11.2% today), corrections per card fall, and no commit adds violations or makes a measure worse. The first two need the lead's runs recorded; the third needs whole-check counts per commit. Targets are for the grill.

## Answers to the open questions (from the research, 2026-12-16)

- **Where run records live.** Settled by the person: in `.sessions/<session>/queue-archive/` beside the card archives, committed; never under `~/.claude`. Everything joins on the card id.
- **How a correction is captured without asking the person.** Evidence: the person typed 2,124 messages and about 40% were corrections; keyword patterns find only about a third of them (v1: 32% found, about 80% of hits right); 88 interruptions, 65% followed by a correction; the queue's `item.reopen` was called once, while leads filed 466 `add_interruption` steps. Proposal:
  1. read the person's messages from the transcripts (`origin.kind == "human"`) and the interruption marker;
  2. a small model classifies each message, with the agent reply it answers, as a correction or not and by category, checked first against the 160 hand-labelled messages;
  3. `add_interruption` carries a kind (correction or new work) and the person's message id, so the card link is exact (today a card is found for about 30%);
  4. the queue records a dated event when a done card is reopened, interrupted or sent back;
  5. each correction becomes a score on its run.
- **Who reads runs, and how often.** Evidence: nobody reads run records today (`queue.robot_runs` 0 calls, `improvement.repair` 0, `e2e-review.judge_step` 0); judging happens as cards with prose verdicts (16 judge or review cards, 105 human-review steps). Proposal: a tool lists the week's cards with their runs and scores; the lead tags them against the failure catalogue, and the person reviews the tags and the counts once a week, 20 to 50 cards.
- **Which stores are retired or folded.** Evidence: the readers of each store (`research/research-measures.md`). Proposal: retire `breaks-told.json` (no writer or reader since bdba98751), `queue-band-perf.log` and `corrections.log` (nothing reads them); fold into the run record: slow calls, failure-fix reports, judgments, e2e verdicts, exploratory defects and interruptions; feed the per-commit measures: violation history as whole-check counts, `test-runs.json`, Clean Engineering's measures; keep `server-faults.log`, `change-log.jsonl`, `render-stamps.jsonl`, `spec-seconds.json` and the queue archives.
- **Where layout quality starts.** Evidence: `research/research-layout.md`. Proposal: 9 real diagrams (graph, kanban, session, guidance-panel, ooad and DDD models, kanban IA, story map, thin slice), scored on the committed files per commit in seconds, and on fresh renders in a heavy spec; card overlaps and arrows through cards may never rise (target 0); width and aspect tracked for the story map and thin slice.
- **What the per-commit comparison is missing.** A post-commit step that records code measures and whole-check violation counts, a measure type for violations, a "compare with the previous measured commit" read, a node path for repository totals, and heavy budget specs on a cadence.

## Left for the grill

The evidence cannot settle these:
- the target for each of the three MVP measures;
- whether the person reviews error analysis weekly, or per increment;
- which golden outputs come first (one per top category: premature completion, UX built from scratch, architecture context);
- the model and cost limit for the correction classifier;
- whether design reversals and over-asking get a prose rule now or are only measured first.

## Research notes

- Anthropic, Demystifying evals for AI agents: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
- Anthropic, Effective harnesses for long-running agents: https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents
- Anthropic, Harness design for long-running apps: https://www.anthropic.com/engineering/harness-design-long-running-apps
- Anthropic, Effective context engineering: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Claude Code best practices and hooks: https://code.claude.com/docs/en/best-practices, https://code.claude.com/docs/en/hooks
- Hamel Husain, error analysis and LLM judges: https://hamel.dev/blog/posts/evals-faq/why-is-error-analysis-so-important-in-llm-evals-and-how-is-it-performed.html, https://hamel.dev/blog/posts/llm-judge/
- Shankar et al., Who Validates the Validators?: https://arxiv.org/abs/2404.12272
- Eugene Yan, LLM evaluators (2024): https://eugeneyan.com/writing/llm-evaluators/
- OpenAI agent evals and trace grading: https://developers.openai.com/api/docs/guides/agent-evals, https://developers.openai.com/api/docs/guides/trace-grading
- Cursor, CursorBench: https://cursor.com/blog/cursorbench
- METR, long tasks: https://metr.org/blog/2025-03-19-measuring-ai-ability-to-complete-long-tasks/
- OpenTelemetry GenAI agent spans: https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-agent-spans/
- Langfuse, feedback to datasets and annotation queues: https://langfuse.com/resources/engineering/user-feedback-to-evaluation-datasets
- Braintrust, evaluate: https://www.braintrust.dev/docs/evaluate
- GEPA: https://arxiv.org/abs/2507.19457; ACE: https://arxiv.org/abs/2510.04618
- IFScale: https://arxiv.org/abs/2507.11538; Chroma, context rot: https://research.trychroma.com/context-rot
- ImpossibleBench (gaming tests): https://arxiv.org/abs/2510.20270
- Graph drawing metrics: https://drops.dagstuhl.de/storage/00lipics/lipics-vol357-gd2025/LIPIcs.GD.2025.30/LIPIcs.GD.2025.30.pdf, https://smsf.cs.arizona.edu/~kobourov/gd-metrics2024.pdf
- Agent Trace: https://agent-trace.dev/; Aider git: https://aider.chat/docs/git.html; git-ai: https://github.com/git-ai-project/git-ai
- Agent pull requests in the wild: https://arxiv.org/abs/2509.14745
