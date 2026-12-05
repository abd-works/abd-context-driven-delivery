# Ledger-1: a fresh ticket's story map markdown and drawio are not listed, "hidden by code", while the story map's own chips say markdown and diagram are chosen

- **Charter:** 5, The board reads the graph (card b541aa2bcfcd)
- **Tester:** Ledger
- **Story:** Move Work Forward On Session Board > Work Fidelity Outputs On Board > Review Fidelity Outputs On Board > List Ticket Files, scenario "List a fidelity's files with whether each exists" (Then the Files app shows a .context/story-map.md tab). Also View Fidelity Files, "Open one tab per format, colored by its practice, generated or not".
- **Module and class:** `space/session/practices/file_listing.py` *FileListing* (`formats`, `_chosen_groups`, `of_fidelity`), fed by `space/session/practices/guidance_selection.py` *GuidanceSelection.format_groups_with* and *FormatGroup.is_chosen*; surfaced by `space/kanban/ticket_choices.py` `TicketChoices.fidelity_files`.
- **Severity:** wrong result

## Steps

Sandbox clone of 834b670f4 at `C:\dev\_hardening\every-view\board\project`, own server `python -m harness.mcp --port 48105` with `CDD_HOME=C:\dev\_hardening\every-view\board\cdd-home`, client sends `X-CDD-Project` (script `C:\dev\_hardening\every-view\board\call.py`).

1. `ticket.create {"title":"Ledger Pet Visits","scope":"feature"}` (fresh ticket, Discovery, nothing selected or chosen by anyone).
2. `ticket.format_choices {"ticket":"ledger-pet-visits","fidelities":["stories-story-map"]}`
3. `ticket.fidelity_files {"ticket":"ledger-pet-visits","fidelities":["stories-story-map"]}`
4. `session.guidance_selection {"session":".sessions/ledger-pet-visits/session.json"}`

## Expected

The story map's `.context/story-map.md` and `.context/story-map.drawio` are listed (`is_listed: true`): the story map chose markdown and diagram (step 2), and the scenario says the Files app shows the `.context/story-map.md` tab. The selection docstring also says "A filter with nothing selected filters nothing".

## Actual

Step 2: `[{"label": "diagram", ..., "is_chosen": true}, {"label": "markdown", ..., "is_chosen": true}]`.

Step 3: every markdown, drawio and thin-slice file of the story map has `"is_listed": false, "hidden_by_formats": ["code"]`; only `.context/story-map.whiteboard` is listed (because it has a link). The same holds for stories-scenarios markdown (0 of 156 listed) and UX IA's files.

Step 4: the session's selection, which nobody touched, reports formats `diagram is_chosen false` (offered 4), `markdown is_chosen false` (offered 4), `code is_chosen true` (offered 1). A group counts as chosen only when every covered Discovery fidelity chose it; UX IA chose neither markdown nor diagram, so those groups are "not chosen", and the one group chosen, code (BDD behavior's python), becomes the filter. The story map's files are then hidden by a format the story map does not even offer.

So the board's format chips (story map: markdown and diagram chosen) and the Files app listing of the same fidelity disagree on a brand-new ticket.

## Tier that should catch it

Unit: `space/session/practices/file_listing_spec.py` builds its selection with one fidelity or matching choices; no example covers a stage whose fidelities chose different groups (one fidelity choosing code alone), which is the default state of every new ticket in Discovery. The review-fidelity-outputs story tiers seed a selection where markdown is chosen.

## Also seen by

- Ledger (second route, ticket `ledger-shop` with workpath `pets`, where every story map file was listed at first): `ticket.choose_formats {"ticket":"ledger-shop","fidelities":["stories-story-map"],"label":"markdown","is_chosen":false}` answers diagram `is_chosen: true`, markdown false. Then `ticket.fidelity_files` for stories-story-map hides **every** file, the drawio and whiteboard too, with `hidden_by_formats: ["code"]`, although the diagram chip is still chosen and the generate command reads `format=drawio,whiteboard`. Turning one chip off for one fidelity removes the whole Discovery markdown group from the filter and leaves "code" as the only format listed.
