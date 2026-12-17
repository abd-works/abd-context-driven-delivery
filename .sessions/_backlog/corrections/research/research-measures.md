# Research: measure, signal and trace stores, and MVP baselines (2026-12-16)

Read-only. Repos scanned: C:\dev\abd-cdd-graph-fixes (this worktree), C:\dev\abd-context-driven-delivery (main checkout, holds most .sessions), ~/.cdd, ~/.claude/cdd-chats.

## 1. Inventory

| Store | What it records | Size / range | Writer | Readers (code) | Card id? |
|---|---|---|---|---|---|
| `.context/measured-facts/<commit>.jsonl` (harness/metrics *MeasuredFactLog*) | one figure per node, measure type, product, dataset, commit, target limit | **2 files, 3 facts**, both commits of 2026-12-14 (04f7950, 9990fd1); all `speed` | heavy budget specs only, via `Measurements.record/timed`: code_edit_budgets, section_in_both_documents, map_read_alone, story_example_budget, story_placed_again, ux edit_budgets, every_file_read, watch_budget (8 heavy specs); written only when someone runs them | `cdd_guidance/practices/performance/graph_overlay.py` (latest fact per node, met/stale onto the graph) | no (node path + commit) |
| `harness/metrics` measure types | speed, memory, complexity, size, coupling, cohesion, duplication, maintainability, reuse (`measure_types.py`). *CleanCodeMeasurement* exists | **0 clean-code facts ever recorded**; `CleanCodeMeasurement` is built only in specs and `Measurements` | — | — | — |
| `~/.cdd/metrics/` | not a store: a tool install (venv with radon, lizard, complexipy, cohesion, grimp; node-tools with jscpd, dependency-cruiser, typescript), 2026-11-16 | — | installer | Clean Engineering `measures/measuring_tools.py` imports lizard/radon | n/a |
| `~/.cdd/stops-told.json` | latest state per slow-call/memory cause: failure text, at, **card** | 33 causes, 2026-12-15 00:54 to 12-16 01:26 | `cdd_guidance/practices/performance/breaks_told.py` (BreaksTold) | same class only (dedupe "already told") | **yes** |
| `~/.cdd/breaks-told.json` | old name of the above: failure, at | 42 causes, 2026-12-14 19:25 to 12-15 00:40 | nothing now (renamed to stops-told.json, commit bdba98751) | **nothing** | no |
| `~/.cdd/failure-fixes.json` | per failure text: state (fixing/fixed/reinstall), root_cause, note, reported_at; capped at 100 | 100 entries (69 fixing, 30 fixed, 1 reinstall), 2026-12-14 21:40 to 12-16 01:27 | `tools/error_display/failure_fix.py` (failure-fix.report, 49 calls) and BreaksTold | guidance panel `failure-fixes.ts`/`files-notices.ts`; BreaksTold `_is_fixed`; `failure-fix.of` (50,960 calls in session logs) | no (card only in note prose) |
| `~/.cdd/server-faults.log` | Python fault dump of a dying cdd server | 145 lines, **all opening banners, 0 faults** | `harness/mcp/mcp_daemon.py` via *FaultFile* | `harness/mcp/front_door.py` (`death`) | no |
| `~/.cdd/test-runs.json` | per tier@checkout: latest, previous, script run (outcome, commit, summary) | 12 keys; real runs only 2026-11-20 to 12-07; 9 stale "running" entries | `harness/release/test_runs.py` via `scripts/test.ps1` (whole-tier heavy/e2e only) | `harness/diagnostics/server_health.py`, `harness/release/release.py`, `cdd_version.py` | no |
| `~/.cdd/queue-band-perf.log` | queue band draw timings | 600 lines, 2026-12-11 only | `tools/prompt_queue/hooks/queue/band-perf.ts` | **nothing** | no |
| `<repo>/.pycache/spec-seconds.json` | seconds per spec file, latest run | 1,344 files, 2026-12-15 | `scripts/test.ps1` | `scripts/test.ps1` (batch ordering) | no |
| `.sessions/*/violation-history.jsonl` (gitignored) | events run / found / judged / fixed with **commit**, fidelity, paths, rule, file, node | 23 files across checkouts; largest: main 13,311 lines (155 runs, 60 commits, 11-26 to 12-15), release-1-2-fixes 19,704, graph-fixes (this worktree) 8,007 lines (44 runs, 94 judged, 187 fixed) | `cdd_guidance/actions/validate/checked_graph.py` (511 validate calls in logs) | `space/session/validation/violation_history.py` → board `ticket.violations*` (2 calls in logs); `scripts/backfill_violation_history.py` | **no** (session + commit) |
| `.sessions/*/validation-reports/*.md` | one report per validate run, optional Judgment section | 34 distinct reports kept, 2026-12-08 to 12-16; **4 with a Judgment** | validate (`report_files.py`) | `space/session/validation/judged_findings.py`, `validation_report.py`, kanban report | no |
| `.sessions/*/whole-check/found.jsonl` | cache: per file hash, passed/violations, whole-repo check | main: 634 files, 24 violations, 2026-12-15 | `harness/graph/whole_check.py` | graph (files changed since check) | no; no commit |
| e2e review `e2e-test-results/**/results.json`, `review.json` | screenshots and per-step results of e2e runs | 5,101 files over 5 session folders, 2026-11-17 to 12-15; **1 review.json** ever (11-17) | Playwright e2e runs, `e2e-review.record_walked_step` (68 calls) | `harness/e2e_review/e2e_review.py` → `server-health.report`; `space/repo/latest_release.py` | no |
| exploratory defects `.sessions/*/exploratory-testing/defects/*.md` | one prose file per defect (story, module, steps, severity) | 329 files in 4 sessions, 2026-11-23 to 12-07 | tester robots | supervisor's final report (agent, not code); **no code reads them** | 35 of 100 in main mention a card |
| `.sessions/*/change-log.jsonl` (gitignored, but force-tracked in graph-fixes) | node edits (position, node_path, operation, arguments), edit writes (chat, branch, before/after, waits/why), line records, check results per practice | graph-fixes 607 lines; main 10,144; ~10 sessions | `harness/graph/change_log.py` | graph replay, `saved_graph.py`, drawings catch-up, discard | **no**; chat + branch on write records only |
| `.sessions/*/render-stamps.jsonl` | drawing file stamps (size, mtime, hash, by practice) | 200-575 lines per session | `harness/graph/render_stamps_file.py` | render, drawings caught up | no; not a measure |
| `~/.claude/cdd-chats/*/robot-runs.jsonl` | robot, card, tokens, seconds (wall-clock since sub-agent start), outcome (read from card), at | 16 of 261 chats, **980 lines, 2026-12-09 to 12-16** | `bot.record_run`, called from `prompt-queue.ts:1383` at every sub-agent turn end | `queue.robot_runs` (totals only) — **0 calls** in session logs | **yes** |
| `corrections.log` (29 tracked files) | prose: mistake and correction | 228 lines, 2026-09-19 to 12-14 (33 commits since 12-01) | agents, by rule | **nothing** | 3 of 29 files mention a card |
| `.sessions/*/session.log` | one line per tool call/action: time, tool, chat id, transcript path + line range | 29 distinct logs, 108,618 lines, 2026-11-18 to 12-16; failure-fix.of 50,960 (47%), story-map.open_in_session 17,697, queue.show_segment 14,793 | `space/session/session_log.py` | `read_loop` (0 calls), fix sending / debug_session; mostly none | no (chat only) |
| queue archives `.sessions/*/queue-archive/*.json` (committed) | whole queue snapshot: cards with id, text, steps (state, `[interruption]` text), robot, is_done | 2,529 files, 1,965 distinct cards | prompt queue on each removal/flush | rarely (queue restore) | **yes** |

Card id is carried by only three: robot-runs, stops-told, queue archives (plus "card <id>" in ~56% of commits since 12-01: 2,232 of 3,964).

## 2. Proposal per store

| Store | Verdict | Why |
|---|---|---|
| robot-runs.jsonl | **Fold into run record** (it becomes it) | only run history; fix: 107 of 980 lines are later turns of the same sub-agent (same start time), 14 more are repeats; seconds include waiting; lead runs missing |
| stops-told.json | Keep as dedupe state; **emit a slow-call score onto the run** of the card it opens/steps | latest-only, but has card id |
| breaks-told.json | **Retire** (delete file) | no writer or reader since rename |
| failure-fixes.json | Keep (UI state, capped 100); add a `failure` score on the run when reported | read by panel and BreaksTold |
| server-faults.log | Keep as-is | front door reads it; 0 faults so nothing to fold |
| test-runs.json | **Feed per-commit measures** (pass/fail, duration per tier per commit as facts); keep latest for server-health | latest+previous only, 9 stale entries |
| queue-band-perf.log | **Retire** | written once (12-11), no reader |
| spec-seconds.json | Keep (batch ordering); optionally feed per-commit "unit tier seconds" | — |
| violation-history.jsonl | **Feed per-commit measures** (whole-check violation count per practice per commit) and put **card/run id** on run events; keep the history for the board | per-file runs (122 of 126 clean-engineering-code runs in main cover 1 path), so counts across runs are not comparable today |
| validation reports | Keep; judgment → `judge` score on the run | 4 judgments only |
| whole-check found.jsonl | Keep (cache); its totals are the source of the per-commit violation count | whole-repo, no commit |
| e2e results / review.json | Keep files; verdicts → scores on the release run | 1 verdict ever |
| exploratory defects | Keep as prose; record each as a `defect` score on the tester's run | no code reader |
| change-log.jsonl | Keep as-is (graph machinery); add run id to write records later | not a measure store; replayed by graph |
| render-stamps.jsonl | Keep as-is | drawing cache, not a signal |
| corrections.log | **Retire**, replace by `correction` scores (interruptions, reopens) | nothing reads it |
| session.log | Keep as trace; drop `failure-fix.of`/`show_segment` noise; run digest replaces it for analysis | 47% one poll call |
| queue archives | Keep (the card side of the join) | has card id, steps, interruptions |
| ~/.cdd/metrics | Not a store: tool install, keep | — |

## 3. Code quality, performance, violations per commit

- **Code quality measures exist** in `cdd_guidance/practices/clean_engineering/measures/` (code_measures.py, measuring_tools.py, copied_blocks.py): paths through a function, readability score, total/average class complexity, classes depended on, methods set off, unshared method groups, modules importing, instability, abstractness, longest file lines, least maintainability, copied blocks; from lizard, radon, jscpd and the graph reader, limits in `.context/config.json` `code_measures`. They are kept **as node facts in the graph only** (`GraphReading.keep_code_measures`), not written to `.context/measured-facts/`. Zero CleanCodeMeasurement facts recorded.
- **Performance**: speed targets in scenario Then steps (listed in `.context/performance/combinations.md`); 8 heavy budget specs record facts; 3 facts on 2 commits. Unit example budget 100 ms in `scripts/test.ps1` (fails a file, nothing kept). Watch/BreaksTold keep latest only.
- **Violations**: violation-history has `commit` on every run event, but validate runs are scoped to a few files, so no whole-repo count per commit exists.
- **Nothing is computed per commit automatically**: facts are written only when a person runs a heavy spec; no hook or cadence runs them.
- **Missing to compare a commit with the previous one**: (1) a step that on each commit (post-commit hook or cdd server cadence) records clean-code measures and whole-check violation counts as facts; (2) a measure type for violations (none of the 9 types fits); (3) a "compare head with previous measured commit" read on *Measurements* (only `latest`/`facts_of` exist); (4) a repo-level node path for totals; (5) the heavy budget specs run on a cadence so speed facts exist on more than 2 commits.

## 4. Measures to prove the MVP, with baselines now

From robot-runs (980 lines, 16 chats, 2026-12-09..16), collapsed to 873 runs (lines of one sub-agent merged) over 567 cards, joined to 1,965 archived cards.

| Measure | Baseline now | Caveat |
|---|---|---|
| **Cards needing more than one run** | **22.8%** (129/567); median 1, p90 3, max 29 | lead's finishing run not recorded |
| **Runs stopped without the card done** | **63.6%** (526 stopped, 28 waiting on person, 1 on chat; 318 done) — rising by day: done share 60% (12-09) → 14% (12-15) | inflated: of 270 cards whose last robot run was not done, **217 were archived done** (finished by the lead, unrecorded) |
| **Reopen / rework after done** | 11.2% of cards with a done run had a later run (31/277); from archives, 12.7% of cards ever done appear not-done later (189/1,487, rough: archive copies across worktrees) | `item.reopen` leaves no event; only 4 `prompt-queue.reopen` calls logged |
| Person interruptions per card (correction proxy) | 369 `[interruption]` steps on 166 of 1,965 cards (8.4%; 0.19/card); 7.9% of robot-run cards | only what lead filed via add_interruption |
| Seconds per card | median 644 s, p90 3,085 s; per run median 548 s; 81 lines > 1 h, max 44,471 s | wall-clock incl. waiting |
| Tokens per card | median 259k, p90 742k | cumulative per sub-agent |
| Violation count trend | **not computable** from today's data | needs per-commit whole check |

Recommended three: (1) share of cards done in one run without interruption, (2) reopen rate within 7 days of done, (3) violations + measure regressions per commit (zero new). The first two need the lead's run recorded, else the baseline overstates failure.

## 5. Who reads runs today

Counts over 29 distinct session logs (108,618 lines, 2026-11-18..12-16):
- `queue.robot_runs`: **0**; `bot.accept_reviews`: **0**; `queue.accept_reviews`: 7; `item-step.review_done`: 5
- `e2e-review.judge_step`: 0, `record_verdict`: 0, `accept`: 0; `walk`: 5, `record_walked_step`: 68
- `improvement.repair`: 0 (2 lines name it), `verify_fix`: 0; `session.read_loop`: 0; `session.append_log` 3, `mark_loop` 1
- `ticket.violations`: 2; `fidelity-progress.accept_violation`: 1
- `bot.record_run` logged 110 times vs 980 lines in robot-runs (session log misses most)
- Judging happens as cards: 16 "Judge …"/"Review …" cards and 105 `[human review]` steps in archives; verdicts are prose in card steps, never structured.

Nobody reads run records; the only consumer is a totals tool never called.
