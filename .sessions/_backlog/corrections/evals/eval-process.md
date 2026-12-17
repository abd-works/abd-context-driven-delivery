# Eval process

How CDD's own build process is evaluated and improved: the AI building and testing CDD, never a CDD tool failing in
use. A robot or a chat working on evals follows these steps in order. The design behind them is in
`../evals-model.md`, the research in `../evals-review.md`, and the themes in `.context/failure-taxonomy.md`.

## Steps

1. **Gather the traces.** Over a set period, collect the cards the person raised, the cards a review sent back, the
   corrections (`corrections.log` files and the person's words in chat), the failures in the cdd server log, and the
   rule violations each card left in the graph history.
2. **Open code.** Write a free note on each card or chat in your own words before choosing any theme. Give it at least
   one piece of evidence someone can open: a transcript, card, commit or file, with line numbers and the words quoted.
   Count every card that shows the failure, but stop writing notes once about 20 in a row add nothing new
   (saturation).
3. **Axial code.** Group the notes into themes, each named in plain words of software building with one example, never
   in the words of one feature. The person settles them: confirm, merge or split. Weigh the person's own account of how
   often a failure happens, not only the counts, because a sample under-counts what the person corrects in nearly every
   chat.
4. **Rank the themes** by how often they happen and what they cost the person, and work one or two at a time.
5. **Build the cases of a theme.** Each case is a real card with the commits that called it done, the commits that
   fixed it, and a check that tells the two apart, preferring a check code can run. Give each the theme its cause fits;
   a case can fit two. Make about 20 independent cases active, keep the rest held out, and keep back with a reason any
   case that cannot be used yet (no fix commit, an area not refactored yet).
6. **Find the deterministic root cause first.** When a cause can be fixed in code, such as a check that never runs,
   its fix is the theme's first case and its first piece of work, never a blocker on the other cases.
7. **Prove each check.** A check is trusted only once it fails on the done commits and passes on the fix commits. Run
   code checks in a scratch worktree; heavy and e2e checks run only on the person's yes, batched.
8. **Fix where the failure comes from:** the practice guidance, the pattern, the robot brief, the node tools, or the
   checks themselves. Never in a note or a memory, which reach only the chat that reads them.
9. **Run trials.** Work each active case from its start commit in a fresh worktree, and grade the outcome by its check,
   never by the agent's report. Deterministic code needs one trial; guidance needs several, because it varies run to
   run.
10. **Promote and refill.** A case that passes three trials in a row moves to the regression suite, and a held-out case
    takes its active place. The regression suite must pass in full before a release.
11. **Measure the theme.** In the next period its count should fall and nothing else should get worse. Then take the
    next theme.

## Rules that hold throughout

- Held-out cases are never read while the guidance is changed, so they stay a fair test of the change.
- A case's status moves only forward, held out → active → check proven → passing → regression, and only by these
  steps, never by editing its file by hand.
- Transcripts stay on this computer: a case or note keeps their path, lines and a short quote, never the transcript.
- Nothing of the evals is written under `~/.claude`.

## Where things are

| What | Where |
|---|---|
| This process | `evals/eval-process.md` (this file) |
| The themes | `.context/failure-taxonomy.md` |
| One folder per theme: its cases, notes and scripts | `evals/<theme>/` (`cases.jsonl`, `codes.jsonl`, `README.md`) |
| The readings behind the themes | `research/reading/` |
| Failures from the cdd server, grouped by cause | `failures-<day>/triage.md` |

## Where each theme stands (2026-12-16)

| Theme | Cases | Next step |
|---|---|---|
| 1. Said done without the real outcome | 26 active (20 independent), 27 held out, 9 kept back | Prove the active checks (step 7) |
| 2. Ignored the guidance, the pattern and the rules | 20 active, 6 held out, 276 kept back | Fix the root cause, card c460f653434d (step 6), and prove the other checks |
| 3 to 5 | Not started | Wait until themes 1 and 2 are measured |
