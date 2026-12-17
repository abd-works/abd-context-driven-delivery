---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Toggle Stages

### Domain terms

- [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) — the stages chosen, the practices and patterns on, the fidelities selected under them and the format groups chosen, which one session shows in every pane.
- [stage](../../../../space/session/practices/.context/practices-model.md#stageselection) — one stage of the CDD approach in the session, such as Discovery or Specification, and whether it is chosen; choosing a stage shows the fidelities of every practice at that stage.

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Toggle Stages | Requested 2026-12-07, "toggle stages (select multiple if desired)"; replaces Display Stage Strip and Display Stage Fidelities, whose scenarios move here |
| `.context/story-map.md` before 5a3313a68, Display Stage Fidelities | Observed: pressing a stage shows that stage's fidelities, tinted while it is not the stage in progress |
| `space/session/practices/guidance_selection.py` `GuidanceSelection.toggle`, `fidelities` | a stage toggles beside those chosen; before anyone chose stages, it toggles beside the one the session's ticket stands in; no stage chosen means every stage; a press another chat or page makes at the same moment is kept beside this one |
| `space/session/practices/.context/practices-model.md`, StageSelection | `stage-selection.toggle`: several stages may be chosen at once |

#### Scenario: Choose a second stage beside the first

*Given* checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has the [stage](../../../../space/session/practices/.context/practices-model.md#stageselection) Discovery chosen  
*When* the **Person** chooses the stage Specification too in the guidance panel  
*Then* the guidance panel shows Discovery and Specification chosen  
  *And* the chat bar shows the fidelities ++story map++, ++bounded context++, ++scenarios++ and ++domain model++  
  *And* ++scenarios++ and ++domain model++ are tinted, since checkout-flow stands in Discovery

#### Scenario: Turn a stage off

*Given* checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stages Discovery and Specification chosen  
*When* the **Person** turns the stage Discovery off in the guidance panel  
*Then* the guidance panel shows only Specification chosen  
  *And* the chat bar shows the fidelities ++scenarios++ and ++domain model++  
  *But* not ++story map++ or ++bounded context++

#### Scenario: Choose a stage beside the one the ticket stands in before any stage was chosen

*Given* checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has no stage chosen yet  
*When* the **Person** chooses the stage Specification in the guidance panel  
*Then* the guidance panel shows Discovery and Specification chosen

#### Scenario: Turn the last stage off to show every stage

*Given* checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has only the stage Specification chosen  
*When* the **Person** turns the stage Specification off in the guidance panel  
*Then* the guidance panel shows no stage chosen  
  *And* the chat bar shows the fidelities of every stage: ++story map++, ++bounded context++, ++scenarios++ and ++domain model++, and those of Implementation and Hardening

#### Scenario: Keep two stage presses made at the same moment

*Given* checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen  
*When* the **Person** chooses the stage Specification in the guidance panel while another chat chooses the stage Implementation on the same session  
*Then* the guidance panel shows Discovery, Specification and Implementation chosen

#### Scenario: A stage turned off no longer counts the violations of its fidelities' rules

*Given* checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stages Discovery and Specification chosen, with Stories on  
  *And* checkout-flow's live graph holds 2 violations of the story map's rules, two epics that each hold a single child, and 1 of the scenarios' rules, a When no Then answers  
  *And* the Stories chip in the guidance panel counts 3 violations  
*When* the **Person** turns the stage Specification off in the guidance panel  
*Then* the Stories chip counts 2 violations, those of the story map's rules alone  
  *And* every pane leaves out the scenarios' rules, so none shows a callout of them  
*When* the **Person** chooses the stage Specification again  
*Then* the Stories chip counts 3 violations again, with no validate run

#### Scenario: Show every stage in the guidance panel, the chosen ones pressed

*Given* checkout-flow's [guidance selection](../../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Specification chosen  
*When* the **Person** opens the guidance page on checkout-flow  
*Then* the guidance panel draws the stages Discovery, Specification, Implementation and Hardening in that order, each with its mark  
  *And* only Specification is drawn pressed, filled orange  
*When* the **Person** chooses the stage Implementation too in the guidance panel  
*Then* Specification and Implementation are drawn pressed, as the session answers the press
