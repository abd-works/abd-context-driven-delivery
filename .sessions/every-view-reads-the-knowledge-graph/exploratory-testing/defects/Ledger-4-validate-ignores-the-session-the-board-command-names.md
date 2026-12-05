# Ledger-4: validate ignores the `session=` the board's validate command names, validates main's whole repository instead (20 minutes), and saves the report where the ticket never sees it

- **Charter:** 5, The board reads the graph (card b541aa2bcfcd)
- **Tester:** Ledger
- **Story:** Work Fidelity Outputs On Board > Validate Fidelity Outputs On Board (`story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate_fidelity_outputs_on_board_story.test.md`); no scenario covers a validate called with a session other than the chat's open one.
- **Module and class:** `cdd_guidance/actions/validate/validate.py` *Validate.validate* (`self._work_on(guidance)` works on the call's open session); `harness/agent_tools/agent_tools.py` `AgentToolSet.session_for` promises "the session whose session.json the call names in ``session``, as a board command names its ticket's". The published schema of `validate.validate` has no `session` property, so the argument is accepted and dropped.
- **Severity:** wrong result

## Steps

Sandbox clone of 834b670f4 (`C:\dev\_hardening\every-view\board\project`), own server on 48105, own CDD_HOME, client with no chat id (`X-CDD-Project` only), ticket `ledger-shop` with workpath `pets` (30 files).

1. `ticket.show {"ticket":"ledger-shop"}`: stories-scenarios' validate command reads `/actions-validate stories-scenarios session=.sessions/ledger-shop/session.json`.
2. Call it as that command says: `validate.validate {"guidance":"stories-scenarios","session":".sessions/ledger-shop/session.json"}`, and call again while it answers "still running".
3. `ticket.show {"ticket":"ledger-shop"}` and `ticket.show {"ticket":"main"}`; `ls .sessions/ledger-shop`.

## Expected

The validate runs on ledger-shop's session: its root `pets`, its report under `.sessions/ledger-shop/validation-reports/`, and ledger-shop's stories-scenarios progress shows the report (state, `report_file`, violation count, stage head report link).

## Actual

- The run took 20 minutes (17:24 to 17:44 UTC), its graph worker reaching 1.4 GB, because it read the whole repository: the answer ends "Validation report for these artifacts: ...\.sessions\main\validation-reports\stories-scenarios-20261204T172512.md", "Session main ... The session's root is C:/dev/_hardening/every-view/board/project".
- `.sessions/ledger-shop/` has no `validation-reports` folder; ledger-shop's stories-scenarios stays `not_started`, `validate: to_do`, `report_file: ""`.
- main's stories-scenarios is now `violations`, 376 violations, `report_file: .sessions/main/validation-reports/stories-scenarios-20261204T172512.md`; the validate line is logged in main's `session.log`, not ledger-shop's.
- It also wrote 30 MB into main's session (graph.json 11 MB, report json 3.6 MB, violation-history.jsonl now 15.7 MB) while the disk was running out.

A lead who pastes a ticket's stage-head validate command into a chat that has another session open (main, or another ticket) gets that session validated, and the ticket's board shows nothing.

## Tier that should catch it

Unit/story tier for validate-fidelity-outputs-on-board: the specs call validate in a chat whose open session is already the ticket's, so the `session=` argument is never the deciding one. An example where the call's open session differs from the named one would catch it.

## Triage and fix (Bolt, card 5cd3b1359942)

- **Status:** confirmed. **Severity:** wrong result.
- **Root cause:** `GuidanceAction.for_call` (`harness/guidance_actions/guidance_actions.py`) took the session only from a `session=` inside the guidance text, which is how the board's command passes it. A call that passed the same session.json as an argument of its own, `"session": ".sessions/ledger-shop/session.json"`, fell through to the chat's open session (main). `AgentToolSet.session_for` honours that argument, but GuidanceAction overrides it to return the session the action was made for, so it never applied to guidance actions.
- **Fix:** `for_call` now works in the session the guidance text names, else the session whose session.json the call names in `session` (`_session_file_argument`), else the chat's open session. A named session that is not there fails the call, as the board command's does.
- **Test:** `harness/guidance_actions/guidance_actions_spec.py`, "with a ticket's session that a board command names" > "should work in that session when the call names its session.json beside the guidance" (red before: worked in `main`).
- **Not changed:** the published schema of the guidance actions still lists no `session` property (its `additionalProperties` is false); the server accepts the argument anyway, as this run showed. The board's own command keeps `session=` inside the guidance text, which already worked.

## Follow-up (Bolt, card 95c9434b40a7, commit a9d16a2a6)

- The guidance actions' published schema now lists `session` (not required): a toolset's `call_parameters` join every tool's published schema without being handed to the tool, and `GuidanceAction` declares `session`. Test: `guidance_actions_spec.py` "a guidance action's tool that takes the call it serves" (3 examples).
