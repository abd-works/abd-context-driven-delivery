# Ledger-3: ticket.fidelity_files and ticket.root_files disagree on which fidelity a file belongs to (domain code under DDD model in one, Clean Engineering in the other; CE model lists nothing)

- **Charter:** 5, The board reads the graph (card b541aa2bcfcd)
- **Tester:** Ledger
- **Story:** Work Fidelity Outputs On Board > Review Fidelity Outputs On Board, "List a fidelity's files with whether each exists" (But no file of another fidelity shows); coverage theme 5 "fidelity files ... read the graph's placement".
- **Module and class:** `space/kanban/ticket_choices.py` `TicketChoices.fidelity_files` (from `FidelitySessionOutput.files` / declared patterns) versus `TicketChoices.root_files` (from `SessionFiles.under_root` and `FidelitySessionOutput.held_among`, which reads the graph's placement); `space/session/practices/practice_session_output.py`.
- **Severity:** wrong result

## Steps

Same sandbox as Ledger-2 (ticket `ledger-shop`, workpath `pets`, a copy of the bookshop fixture).

1. `ticket.fidelity_files {"ticket":"ledger-shop","fidelities":["ddd-model","clean-engineering-model","clean-engineering-code","bdd-behavior","bdd-development"]}`
2. `ticket.root_files {"ticket":"ledger-shop"}`

## Expected

One placement: a file's `fidelities` in root_files names the same fidelities whose fidelity_files list it, as both docstrings say they describe "the files a person reviews for each fidelity" / "the fidelities whose files it is".

## Actual

| file | fidelity_files lists it under | root_files `fidelities` |
|---|---|---|
| pets/ordering/order/order.py (and order.ts) | ddd-model python / typescript | clean-engineering-model, clean-engineering-code (not ddd-model) |
| pets/ordering/order/checkout.py, order_factory.py, order_paid.py, src/bookshop/order.py ... (10 code files) | nothing: clean-engineering-model and clean-engineering-code list 0 files in every format | clean-engineering-model, clean-engineering-code |
| pets/.context/domain-model.md | ddd-model markdown | [] (no fidelity) |
| pets/story_tests/check-out/confirm-order/confirm-order.story.ui.spec.ts | bdd-development only (bdd-behavior lists domain and server specs only) | stories-acceptance-tests, bdd-behavior, bdd-realization, bdd-development |
| pets/story_tests/story-test.ts (the story-test runner helper, not a scenario) | stories-scenarios typescript and stories-acceptance-tests | stories-scenarios, stories-acceptance-tests |

So the board's fidelity panel for Clean Engineering model/code shows an empty list while the Files app's whole-root view tags ten files as theirs, and the domain model markdown belongs to DDD model in one view and to nothing in the other.

## Tier that should catch it

Unit/heavy: no spec compares the two answers for the same session; each is tested against its own seeded fixture. A story-tier example that seeds a workpath with domain code and asks both tools would catch it.

## Triage (Sparky, card 006b885bb9ac)

Reproduced on 834b670f4 with the same bookshop fixture as a session's folder, comparing, for every fidelity of every practice, the files `files()` lists (ticket.fidelity_files) with the files `held_among` gives over every file under the root (ticket.root_files), before and after the session's graph reads all five practices.

- **DDD model, `.context/domain-model.md`, `order.py`/`order.ts`, the story ui spec and story-test.ts: not reproduced.** Both answers agree for ddd-model and for every Stories, BDD and UX fidelity, before and after the graph read (ddd-model lists and holds `domain-model.md`; `order.py` is ddd-model's in both before the read and in neither after it). Ledger's ticket ran on a server session whose graph had read a whole board sandbox; the disagreement there may come from that graph's placement, which the report does not give enough to rebuild. A reproduction with the server's graph.json would let it be checked.
- **Clean Engineering model and code (and DDD tactics) listing nothing while All files tags the code: works as intended.** These fidelities declare their code as a folder per module (`{module}/`). The fidelity panel lists only the code the session's branch changed (*FidelitySessionOutput._worked_on_code*: "the code the ticket worked on, not every file of that language in the repository"), so a fresh ticket lists none; All files lists every file there with the fidelities that hold it (the person's correction of 2026-12-02 in filter_files_in_files_app_story.test.md: "All files shows a file in a format selected when it belongs to a fidelity listed"). Every difference found is of this kind and of these three fidelities.
- **Severity:** none confirmed. If the person wants a code fidelity's panel to list all its code, not only the ticket's changes, that is a change to the review rule, not a fix; it needs their word.

## Re-triage against the person's three values (Sparky, card 006b885bb9ac, 2026-12-05)

The person's definition: the Files app's file filter has three values. **All files** is every file under the session's root and its child folders, with no other filter. **Session files** is the files of every fidelity toggled on, for every practice the session has on. **Changed** is Session files narrowed to the files the branch changed. Practice, fidelity and format filters apply from Session files onwards, never to All files. This supersedes the 2026-12-02 correction ("all files should respect practice filters") quoted above.

Today's behaviour, value by value:

| value | today | gap |
|---|---|---|
| All files (`scope 'everything'`, `session.all_files`) | each file's `is_listed` follows the stage, practice and format selection (`FileListing.of_root`), and the bar shows only listed files | **Gap.** It must list every file under the roots whatever is selected. |
| Session files (`scope 'all'`, `ticket.root_files`) | files of the fidelities selected, in the formats chosen | Matches. |
| Session files, a code fidelity's panel (`ticket.fidelity_files`, Clean Engineering model and code, DDD tactics) | lists only the production code the branch changed (`FidelitySessionOutput._worked_on_code`), so a fresh ticket lists none | **Gap.** It must list all of the fidelity's production code under its roots, each file saying whether the branch changed it. This is the empty Clean Engineering panel in the table above. |
| Changed (`scope 'session'`) | Session files filtered by `is_session_work` (branch-changed) | Matches. |

Severity: medium. A code fidelity's panel is empty on every fresh ticket and All files hides files the person asked to see.

Fix: `_worked_on_code` searches every production code file under the fidelity's roots and marks the changed ones; `session.all_files` lists every file it finds (`FileListing.of_any`), with its fidelities and whether it is the session's work.
