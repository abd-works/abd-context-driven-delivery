---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

### Domain terms

- ++overlay++ — a pattern the session has chosen on the chat bar; its graph applies it, and Generate follows its shared rules.
- ++overlays word++ — the `overlays=` word a command names the overlays in, comma separated, beside its `format=` word.

> In steps: ++example++ names a row of a table below.

## Examples

### overlays

| overlay | shared rules open with |
| --- | --- |
| ++lern_domain_driven++ | Whenever you create, alter, or delete a LERN domain module under `src/` |
| ++mern_domain_driven++ | Whenever you create, alter, or delete a domain-module feature package |

## Story: Toggle Formats

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/hooks/chat-bar/guidance-client.ts` | a format chip's press calls `session.toggle_guidance` with part format and the chip's group, such as markdown |
| `space/session/practices/guidance_selection.py` `GuidanceSelection.toggle` | the press selects the format group beside those selected, or no longer, saved in session.json |
| `.sessions/ui-fixes-as-i-use-it/exploratory-testing/defects/pip-1-two-format-toggles-at-once-lose-one.md` | Reported 2026-11-26: two presses on different chips at the same moment kept only one |

#### Scenario: Keep two format presses made at the same moment

*Given* checkout-flow's session works on Stories in Discovery, with the markdown chip chosen and the diagram chip not  
*When* the Person presses the markdown chip on the guidance panel while another chat presses the diagram chip on the same session  
*Then* checkout-flow's format chips show diagram chosen and markdown not  
  *And* the guidance selection's version is raised once for each press

#### Scenario: Refuse a format press no chip stands for

*Given* checkout-flow's session works on Stories in Discovery, whose chips are diagram and markdown  
*When* Claude Code presses the format drawio on checkout-flow's guidance selection  
*Then* the press is refused, naming drawio and the chips diagram and markdown  
  *But* checkout-flow's guidance selection and its version are not changed

Intended (pip-2, 2026-11-26): as `ticket.choose_formats` refuses a label no chip has; a stage pressed by its title (Discovery) or a practice by any name but its key (Stories) is refused the same way.

#### Scenario: Turn off a format chip that holds a fidelity's only format

*Given* checkout-flow's session works on Stories in Discovery, with markdown the only format chosen for the story map  
*When* the Person presses the markdown chip off on the chat bar  
*Then* the markdown chip shows not chosen, the story map keeps markdown chosen, and the generate command the play button runs names no markdown  
  *And* pressing the markdown chip again shows it chosen, and the generate command names markdown again

Intended (issue #144, 2026-12-06; issue #146, 2026-12-07): a chat bar chip, stage or practice always switches when pressed. The session records the chip as pressed, and the play button's command runs on the chips that are on. Each fidelity's formats then follow the chip where they can: a fidelity whose only format is in the group keeps it, since a fidelity always writes in at least one format, and a failure to change a fidelity's formats is logged in session.err and never undoes the press. Leaving out one fidelity's last format by itself, through `FidelitySessionOutput.choose_format` or a board tile's chip, is still refused (*LastFormatLeftOut*).

#### Scenario: Make one chosen format the master

*Given* checkout-flow's session works on Stories in Discovery, with the diagram and markdown chips chosen and the diagram the master, Discovery's own  
*When* the Person presses the markdown chip on the guidance panel  
*Then* the markdown chip shows Master and the diagram chip shows On

#### Scenario: Set off the master that a chosen stage does not offer

*Given* checkout-flow's session works on Stories in Discovery and Implementation, with the markdown and code chips chosen and code made the master, which Discovery's story map does not offer  
  *And* the code chip shows Master  
*When* the Person presses the code chip on the guidance panel  
*Then* the code chip shows Off

#### Scenario: Start a format chosen by its chip where the change log stands

*Given* checkout-flow's scenarios are chosen in markdown alone and its story tests in Python, and a scenario was renamed since  
*When* the Person presses the code chip on the guidance panel  
*Then* the scenarios' Python starts where the change log stands, owed none of the edits made before  
  *And* the next synch writes no story test

#### Scenario: Pass the edits another fidelity wrote in the same story test

*Given* checkout-flow's scenarios' Python stands behind a scenario removed and added again, which the story tests' Python wrote in the same story test  
*When* graph.synch writes what each chosen format waits for  
*Then* the scenarios' Python passes the removal and the addition, telling no failure  
  *And* the story test keeps the scenario
