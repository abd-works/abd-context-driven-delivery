# Ledger-2: ticket.fidelity_files and fidelity-progress.files list every scenarios and acceptance-test file twice

- **Charter:** 5, The board reads the graph (card b541aa2bcfcd)
- **Tester:** Ledger
- **Story:** Review Fidelity Outputs On Board > List Ticket Files, "List every file of the fidelity, changed or not" (Then the tabs show src/theirs_spec.py and src/mine_spec.py, once each).
- **Module and class:** `space/session/practices/practice_session_output.py` *FidelitySessionOutput.files* (`[entry for path in paths for entry in self._declared_files(label, path, changed, found)]` keeps one entry per declared pattern that finds a file, so two patterns finding one file give it twice); surfaced by `space/kanban/ticket_choices.py` `TicketChoices.fidelity_files` and `fidelity-progress.files`.
- **Severity:** wrong result

## Steps

Sandbox clone of 834b670f4, `C:\dev\_hardening\every-view\board\project`, with `pets/` a copy of `cdd_guidance/practices/stories/model/fixtures/bookshop` committed; own server on 48105, own CDD_HOME.

1. `ticket.create {"title":"Ledger Shop","scope":"feature","path":"pets"}`
2. `ticket.fidelity_files {"ticket":"ledger-shop","fidelities":["stories-scenarios","stories-acceptance-tests"]}`
3. `fidelity-progress.files {"ticket":"ledger-shop","fidelity":"stories-scenarios"}` gives the same duplicates.

## Expected

Each file once per format ("each file once" is what `files_to_review` promises for reviewed fidelities; the scenario lists each file as one tab).

## Actual

| fidelity / format | entries | unique paths |
|---|---|---|
| stories-scenarios markdown | 4 | 2 |
| stories-scenarios python | 6 | 3 |
| stories-scenarios typescript | 5 | 3 |
| stories-acceptance-tests python | 14 | 8 |
| stories-acceptance-tests typescript | 14 | 8 |

e.g. `pets/story_tests/fill-cart/add-books/add_book_to_cart_story.test.md` appears twice in stories-scenarios markdown. On the whole-repository ticket (`ledger-pet-visits`, no workpath) stories-scenarios markdown is 156 entries for 78 files and python 164 for 82. The Files app opened from the board gets two tabs for each.

## Tier that should catch it

Unit: the review-fidelity-outputs story tiers and kanban_tools_spec seed one file per fidelity, matched by one pattern; no example has a file two declared patterns of a fidelity both find.

## Triage (Sparky, card 0bab50de5441)

- **Status:** confirmed, reproduced from the report alone on 834b670f4 with the bookshop fixture as a session's folder: before the graph reads it, stories-scenarios lists each markdown and Python story test twice and each TypeScript one twice; after the read, the markdown ones still twice.
- **Severity:** wrong result (the Files app opens two tabs for each file; nothing is lost).
- **Cause:** *FidelitySessionOutput.files* lists the files of each declared pattern of a format one after the other, and two patterns of one format (such as `story_tests/{epic}/{sub-epic}/{story_snake}_story.test.md` and `story_tests/{epic}/{epic_snake}_story.test.md`) both find the same file.
- **Test:** `space/session/practices/fidelity_file_lists_spec.py`, "the story tests the Stories scenarios fidelity lists in a session", seen failing with the story test listed twice.
- **Fix:** 6d4106f4b on `hardening/apps-and-board`: *FidelitySessionOutput.files* keeps each file once per format, where it is first listed.
