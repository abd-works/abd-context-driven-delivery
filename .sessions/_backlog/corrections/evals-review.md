# Evals Review: Our Design Against What Labs And Practitioners Do (2026-12-16)

The person asked why the first design (then `evaluation-model.md`, now rewritten as `evals-model.md`) leaves out open and axial coding and evals, what the labs and
eval practitioners do, and where we differ and why. This review answers that. It changes nothing in the design yet.

## What the labs and practitioners do

1. **Error analysis comes first, in two passes.** Hamel Husain and Shreya Shankar teach it, borrowing from grounded
   theory in qualitative research.
   - **Open coding:** read 20 to 50 real traces and write a free note on what went wrong in each, with no list to
     choose from.
   - **Axial coding:** group the notes into a failure taxonomy, name each group and count it.
   - Keep reading until about 20 traces in a row show no new group (saturation).
   - An LLM may propose the groups, but a person refines them, because LLM-made groups come out vague.
   - It never finishes. People need criteria to grade, yet grading is how they find the criteria ("criteria drift",
     Shankar et al., *Who Validates the Validators?*, UIST 2024).
2. **Then evals, built only for the failure modes that error analysis found.** Anthropic, *Demystifying evals for AI
   agents* (January 2026):
   - A *task* has an input, a reference solution, and a verdict two experts would agree on.
   - A *grader* scores the outcome (the state left in files and tests), not the agent's claim of success. Code
     graders come first, then model graders calibrated against people, then people.
   - A *capability suite* starts at a low pass rate. A *regression suite* sits near 100%. Tasks graduate from the
     first to the second.
   - Agent runs vary, so each task runs several trials. *pass@k* means at least one of k trials passes. *pass^k*
     means all of them pass, and it is the measure where consistency matters.
   - Start with 20 to 50 tasks drawn from real failures. Read the transcripts to catch grader bugs.
3. **The judge is held to people's labels.** An LLM judge is trusted only after its agreement with human labels is
   measured. MAST (*Why Do Multi-Agent LLM Systems Fail?*, NeurIPS 2025) built 14 failure modes from expert annotation
   of 1,642 traces, measured agreement between annotators (Cohen's kappa 0.88), and only then made an LLM annotator
   to scale it.
4. **Production failures feed the suites.** LangSmith, Braintrust and Promptfoo all run the same loop: a complaint
   becomes a trace, the trace a labelled failure mode, then a dataset case, then a regression test, then a release
   gate in CI. A person reviews ambiguous cases before they become permanent.
5. **Coding agents are tagged by root cause.** The SWE-agent paper sorted failed trajectories into 9 categories it
   defined by hand. SWE-Compass built a 6-category root-cause taxonomy from failed trajectories it read itself.
   SWE-EVO separates execution failures (syntax, tool use) from semantic ones (wrong implementation, instruction not
   followed). The other papers likewise build their categories from the trajectories they read.

## What we did, step by step

| Step | Industry | What we did | Verdict |
|---|---|---|---|
| Open coding | free notes on real traces | the first reading: six readers wrote an `open_code` per card in their own words first (`tags-*.jsonl`) | **matched** |
| Axial coding | group the notes, a person refines | first reading grouped the notes, but against my candidate list, read first; the second pass (`causes-*.jsonl`) chose from a fixed list; the generic categories were a renaming I mapped by hand (`GENERIC`), not a regrouping of the notes | **drifted top-down**: the person caught categories that embedded solution logic, the vagueness Shankar warns of |
| Saturation | stop when about 20 traces add no group | not measured | **missing** |
| Person refines the groups | yes | the person corrected framing five times; the corrections went into `corrections.log`, not into labels on cards | **partly** |
| Judge calibrated against people | agreement measured before trusting the judge | 19-card review sample written; no labels from the person, no agreement measured | **missing** |
| Tasks with reference solutions | 20 to 50 from real failures | proposed in the analysis (§2.4, §3: a card plus its start commit, with the accepted commit as reference); left out of the design | **dropped from the design** |
| Graders on the outcome | code first, then a calibrated judge | specs, layout scores, per-commit measures exist; none is wired as a grader of a task | **dropped from the design** |
| Capability and regression suites, trials, pass^k | yes | proposed in the analysis (graduate at pass^3); left out of the design | **dropped from the design** |
| Failures feed the suites; release gate | yes | not designed | **missing** |
| Separate evaluator, not self-grading | yes | the evaluator robot reads run records and digests only | **matched** |
| One trace store with scores | yes | run records with scores, a pointer to the transcript, a digest | **matched** |

## Why the design came out without evals

The design was written from MVP 1's research scripts, which cover the reading and counting half only. The analysis
already had the other half: section 2 point 4 and section 3's "case kept from a failure" for each kind of change. I
modelled the scripts that existed and left out what the analysis planned. On top of that, I turned the catalogue into
a gate: `FailureCatalogue.named` refuses a name the catalogue does not hold. That is the opposite of open coding,
where the reader's own words come first and the catalogue follows the notes.

## Where we really do differ, and why

- **We evaluate the build process, not a model's answers.** The thing graded is a card's work: the code, tests and
  guidance an agent produced. This is the coding-agent setting of SWE-bench and its taxonomies, so their practice
  applies: root-cause taxonomies, trajectory reading, and the outcome graded by tests. The *defect* and *found by*
  dimensions follow IBM's Orthogonal Defect Classification (defect type and trigger), which coding-agent papers do not
  use but software quality work does. That is an addition, not a departure.
- **Two kinds of change, not three.** Everything CDD runs as code (layout and rendering, tools, coded rules) gives the
  same result every run, so it is one kind: graded by code (specs, measures per commit from the graph history, and
  layout scores where the output is drawn), with one trial enough. Guidance varies from run to run, so it needs trials,
  pass^k and a calibrated judge. Industry says the same: code graders first. The analysis's section 3 had split layout
  code from deterministic tools, a split that changes nothing in how a fix is proven, so it is merged (the person,
  2026-12-16).
- **Guidance trials are expensive** (about 10 minutes and 240k tokens a run), so the guidance regression suite runs
  when guidance changes and at release, not on every commit. The per-commit measures and the run scores of real work
  stand in for an online signal, as Cursor's tool-call error rate does.
- **Reading history is not a difference.** Error analysis is reading past logs, and every source does it. Our log is
  the **graph history plus the run log tied to it**, together the trace that industry keeps:
  - The **run log** says what the agent did on each card: its runs, why each stopped, and the person's interruptions,
    reopens and answers. Each run points at its chat transcript and keeps a digest of it. This is Anthropic's
    *transcript*.
  - The **graph history** says what each commit left behind: the graph, its measures and its violations as they
    stood. This is Anthropic's *outcome*.
  - The card id in each commit message joins the two, so a commit's change in the graph is read beside the runs that
    made it. Error analysis reads both. The outcome shows that something went wrong; the run log shows why.

## What the design became

`evals-model.md` is the design now, as `harness/evals` with four packages: `traces` (run records and each card's
outcome from the graph history), `error_analysis` (free notes first, a taxonomy that grows from them, saturation),
`judge` (the person's labels and the evaluator's agreement with them) and `suites` (tasks, graders, trials,
capability and regression suites, pass^k). Error analysis runs when a ticket enters hardening; suites run at release.

## The second pass: deltas over the commit history

The first reading looked at the transcript side only: card digests, run records and your words. The second pass reads
the outcome side, the graph as each commit left it, and joins each commit to its card through the card id in its
message. Two scripts do it, and the classes `GraphDelta` and `Outcome` will replace them:

1. **`research/graph_deltas.py`** reads each history commit's diff of `graph.json`. For every node it records whether
   it was added, removed or renumbered, how its measures changed, and which violations were added or removed, by
   rule. All the diffs come from one git process. Git keeps the snapshots as chains of deltas, and a git call per
   commit rebuilt each snapshot from scratch, about 13 seconds a commit at the old end of the history.
2. **`research/card_outcomes.py`** groups the deltas by card and adds what came after each card. Its result is joined
   to the card's runs from every session's `runs.jsonl`:
   - **Reworked:** nodes the card edited itself (added, removed, or a measure of its own body changed) that another
     card edited within 14 days. A measure such as "methods one call sets off" also moves when a callee changes, so it
     does not count as an edit.
   - **Torn out:** nodes the card added that a later commit removed within 14 days.

**What it found on the last 250 history commits (8 to 11 December, 99 cards, 92 of them with runs):**
- **Rework is common and invisible without it.**
  - 62 of the 99 cards had nodes edited again by another card within 14 days, and 28 had 5 or more.
  - Example: eight cards between 21:14 and 21:58 on 11 December (`b9dad1f32df0`, `d1c717f32541`, `e6d8104df858`,
    `b89ac7419536`, `98ac5f06c515`, `c65adca59432`, `4c407557d90e`, `d927cce23fca`) each rewrote the
    branch-ownership rules the card before had just written. Every one stopped as done. None has an interruption,
    reopen or answer from you, and the first reading tagged one of them.
  - The deltas show that the work was redone. Only the transcripts can say why: a reviewer sending cards back, a plan
    split too fine, or each card breaking the last.
- **Torn out:** 28 cards added nodes that a later commit removed within 14 days.
- **Violations added:** 59 cards added more violations than they removed. Card `2f5349326f11` alone added 202 net.
  Over the sample, the rules that grew most were `then-observes-an-example` (82), `limit-paths-through-a-function`
  (58) and `put-logic-on-the-owning-resource` (50).
- **A defect in the graph itself.** Over 60 commits, 4,039 BDD node ids changed only because a line number moved,
  against 1,434 real additions. BDD observation, context and description ids carry their line, so anything that
  holds one loses it whenever lines move. It is on the prompt queue as card `6e1e48157140`, level 2. The delta pass
  now pairs such ids and counts them as renumbered.

**How it fits into evals:**
1. **It picks the cards to read.** A card with rework, nodes torn out, violations added or measures made worse is
   flagged even when nobody said a word. The first reading picked cards by scores alone, so it missed the
   branch-ownership chain.
2. **It goes into each card's trace.** A reader sees the card's runs and, beside them, what its commits changed and
   which later cards redid it. That is the outcome Anthropic says to grade instead of the agent's report.
3. **It adds found-by evidence.** Rework by a later card within 14 days is a `Score` named `reworked`, decided by
   code, with *found by: a later card*. Before, that finder was counted once in 300 cards.
4. **It grades deterministic-code tasks.** A suite task's trial is read like any commit. Violations added and measures
   made worse are code graders, so no judge is needed for deterministic code.
5. **It runs per commit from now on.** The cdd server commits each main commit to the graph history as it lands, and
   the delta is read then. A reading at hardening reads the deltas since the last reading, which takes seconds.

**The full pass (17 November to 11 December, 2026-12-16).** It read 1,706 history commits that changed the graph
(`research/graph-deltas.jsonl`) and joined them to 514 cards (`research/card-outcomes.jsonl`), 469 of them with runs.
- **The deltas flag cards nobody said anything about.** 262 cards had 5 or more of their own nodes edited again by
  another card within 14 days, and 221 of those carry no interruption, reopen or answer at all. Counting rework, nodes
  torn out (168 cards) and 10 or more violations added, 250 cards with no signal from anyone are flagged by the deltas
  alone. The first reading picked its cards by those signals, so it never saw them.
- **Violations added, net, by rule:** `scenarios-name-a-story-on-the-map` 406, `gwt-steps-trace-to-domain-operations`
  340, `then-observes-an-example` 238, `every-class-carries-ddd-stereotype` 225, `operation-has-a-proving-test` 213,
  `put-logic-on-the-owning-resource` 209. 306 cards added more violations than they removed.
- **Renumbered BDD ids:** 49,331 over the period (card `6e1e48157140`).
- **November cannot be joined to cards yet.** None of November's 405 commits carries a card id in its message (the
  convention began in December), and November's run records list no commits. So November's deltas count as measures
  and violations per commit, not per card. Joining them would need each run's files written and its time window
  matched to commits. That is a guess, so it is left out until a reading shows it is worth doing.

The graph history's build carries on from 11 December toward today, and the pass is run again over the new commits
when it finishes.

## The human pass (optional): your own open coding

The evaluator's notes are checked against yours, so your pass is what the evaluator is judged by. It is optional per
reading, and the evaluator alone tags only the failure modes where it already agrees with you.

**What you read, for each card:**
1. **The card:** its text and steps.
2. **The run log:** each run in order, with who ran it, why it stopped, seconds and tokens. Under each run, the
   transcript as a conversation:
   - your messages and the agent's replies in full;
   - tool calls folded to one line each, with errors shown;
   - the run's final report.

   The transcript is read from where Claude Code keeps it on this computer. It is never copied into the repository
   or published.
3. **The outcome:** the commits, with the graph nodes each added, removed or changed (each opens in the Content
   Viewer), violations added by rule, measures made worse, and which later cards reworked it.
4. **What the evaluator said:** shown only after you write your note, so it does not lead you.

**What you write:** a free note of what went wrong, or "fine". Then, if you want, you confirm or correct the failure
modes proposed for your note. Those choices become `Label`s. The note goes to `codes.jsonl`, the labels to
`labels.jsonl`.

**How it is offered, smallest first:**
- **A. A page served from this computer, now.** A small local server, like the draw.io viewer, serves one page from
  the run logs, the transcripts and `card-outcomes.jsonl`, and writes your notes beside the runs. It is about a card
  of work and can be used on the next reading.
- **B. A pane in the CDD app, later.** An "Evals" pane beside the Content Viewer and Knowledge Graph Explorer. It
  holds the card list, the trace and the outcome, and clicking a node opens it in the other panes. Notes are written
  through an MCP operation so an agent sees them too. This is the product version and needs stories first.

**What you are given to read:**
1. Cards where your own words appear.
2. Cards the delta pass flags with no signal from you, like the branch-ownership chain.
3. Cards the evaluator was least sure of.
4. A few clean cards at random.

You stop when 20 cards in a row add no new failure mode.

**Before any of this, keep the transcripts.** Every run log points at a Claude Code transcript under
`~/.claude/projects`: 791 transcripts, 9.7 GiB, all still there today. The oldest is from 17 November. Claude Code
deletes transcripts older than its cleanup period, 30 days unless `cleanupPeriodDays` is set in its settings. So the
November transcripts can go from tomorrow, and once gone they cannot be read again.

Going forward the 30 days are enough: each card's runs are read when the card closes, and what the reading keeps (the
open codes, labels and the quotes behind them) goes into `codes.jsonl`. Only the backlog, 17 November to 11 December,
was never read. So on 2026-12-16 the transcripts of the 250 cards the delta pass flagged with no signal from anyone
(85 transcripts, 3.7 GiB) were moved, compressed, into `~/.cdd/transcripts/` (526 MB), with `manifest.jsonl` naming
each one's source and cards. The originals were deleted once each copy read back at its full size, except one chat
still in use. Your Claude Code setting is unchanged. **Delete `~/.cdd/transcripts/` once those 250 cards have been open
coded**, the human pass included. The folder is outside git, because transcripts never leave this computer; run logs
are committed with each session (`queue-archive` is tracked), so transcripts must never be copied there.

## Sources

- Anthropic, *Demystifying evals for AI agents*, January 2026: https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
- Husain and Shankar on error analysis (open and axial coding): https://www.aakashg.com/hamel-shreya-ai-evals-step-by-step/ , https://agentengineering.org/articles/error-analysis-the-first-eval-you-should-run/
- Shankar et al., *Who Validates the Validators?*, UIST 2024: https://arxiv.org/abs/2404.12272
- Cemri, Pan, Yang et al., *Why Do Multi-Agent LLM Systems Fail?* (MAST), NeurIPS 2025: https://arxiv.org/abs/2503.13657
- SWE-agent, NeurIPS 2024: https://proceedings.neurips.cc/paper_files/paper/2024/file/5a7c947568c1b1328ccc5230172e1e7c-Paper-Conference.pdf
- SWE-Compass: https://arxiv.org/pdf/2511.05459 ; SWE-EVO: https://arxiv.org/abs/2512.18470
- LangChain, eval-driven development: https://www.langchain.com/blog/what-is-eval-driven-development
- Braintrust, production failures into regression tests: https://www.braintrust.dev/articles/turn-llm-production-failures-into-regression-tests
