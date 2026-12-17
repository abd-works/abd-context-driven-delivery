# Suite: Said done without the real outcome

Theme 1 of `.context/failure-taxonomy.md`. Built by `build_tasks.py` from one day of graph-fixes cards (2026-12-16),
because those cards record the failure directly: a card was called done, and then either a review sent it back with
the defects it still had, or the person found the defect themselves.

`cases.jsonl` is the suite: one case per line, in the shape of `Case` in `../../evals-model.md`, with its `status`
(active, held out or kept back, with the `reason`), `also_theme_2` where the cause also fits theme 2, and its
`trials` and `passes_in_a_row` once trials run. Today: 26 active (20 independent cases, 6 of them with the review
that sent the fix back), 27 held out, 9 kept back. Case 36356da691fc moved to theme 2 by the re-sort, and
7d99c1565902 took its place. A case's status moves only forward, through the suite's rules below, never by hand.

`tasks.jsonl` is what `build_tasks.py` wrote, the 62 cases before statuses, kept as the build's output:

- **50 sent back by review.** `done_card` and `done_commits` are the work called done; `found` and `found_text` are
  the defects the review named; `fix_card` and `fix_commits` are the work that fixed them. Several form chains, each
  round called done and sent back again (one runs 9 rounds).
- **12 raised by the person.** `person_said` holds their words where the card quotes them; `found_text` holds the
  card's whole account. `fix_commits` fixed it.

The check of each task comes from what the review or the person found, never from a guess: each defect named is a
failing example (or a walk, for a screen) on the work called done, and passes on the fix. A task's check is trusted
only once it fails on `done_commits` and passes on `fix_commits`. Four tasks have no fix commit found yet.

This is a capability suite: it holds cases the build process still gets wrong. A task that passes three trials in a
row moves to the regression suite.

The first try (`tasks-first-try.jsonl`, `proof-2026-12-16.md`) took five cases from the graph deltas, where the break
showed only in a later card. Its proof showed why that was weaker: one check did not tell its commits apart, and the
other mostly measured a changed spec. The person dropped the design canvas and timed restart cases (the canvas is not
part of the CDD toolkit; speed checks cost too much to run as evals).
