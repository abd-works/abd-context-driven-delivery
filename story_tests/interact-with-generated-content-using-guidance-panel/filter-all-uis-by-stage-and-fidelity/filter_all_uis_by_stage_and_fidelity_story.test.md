---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Filter All UIs By Stage And Fidelity

The guidance panel toggles the stages and the fidelities once, for every pane under it. Show Only Chosen Stages And Fidelities In Every Open UI keeps its scenarios in [its own folder](show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md).

### Domain terms

- [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) — the stages chosen, the practices and patterns on, the fidelities selected under them and the format groups chosen, which one session shows in every pane.
- [fidelity](../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) — one fidelity of one practice in the session, such as the story map, and whether it is selected.
- [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) — the session on the board, standing in the stage its work is in.

> In steps: ++example++ names a row of a table below. Italic values (*value*) are the concrete values the scenario uses.

## Examples

### fidelities of checkout-flow's practices

In every scenario, the session of the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow stands in Discovery, with Stories and DDD on.

| fidelity | practice | stage |
| --- | --- | --- |
| ++story map++ | Stories | Discovery |
| ++bounded context++ | DDD | Discovery |
| ++scenarios++ | Stories | Specification |
| ++domain model++ | DDD | Specification |

## Story: Toggle Fidelities

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Toggle Fidelities | replaces Select Fidelity and Select Several Fidelities, whose scenarios move here |
| `.context/story-map.md` before 5a3313a68, Select Fidelity | Observed: pressing a dot selects that fidelity; nothing is sent to the chat |
| `.context/story-map.md` before 5a3313a68, Select Several Fidelities | Observed (commit a585473e3): a press adds a fidelity to the selection or takes it out, and an action runs one command on every selected fidelity |
| `space/session/practices/.context/practices-model.md`, FidelitySessionOutput | `fidelity-session-output.select`: the fidelity shown in every window; selecting a fidelity of a stage not chosen chooses its stage too |
| `space/session/practices/guidance_selection.py` `commands_on` | one command for every fidelity selected, naming the session, so the chat works on them in one turn |

Intended: the guidance selection derives its fidelities from the stages and practices today; selecting a fidelity of its own is `FidelitySessionOutput.select`, which the panel model adds.

#### Scenario: Select a fidelity

*Given* checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen  
  *But* no [fidelity](../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) selected  
*When* the **Person** selects the fidelity ++story map++ in the guidance panel  
*Then* the guidance panel shows ++story map++ selected  
  *But* nothing is sent to the chat

#### Scenario: Select a second fidelity for one command on both

*Given* checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the [fidelity](../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) ++story map++ selected  
*When* the **Person** selects the fidelity ++bounded context++ too in the guidance panel  
*Then* the guidance panel shows ++story map++ and ++bounded context++ selected  
  *And* the generate command reads */actions-generate stories-story-map ddd-bounded-context session=.sessions/checkout-flow/session.json*, with the formats chosen

#### Scenario: Take a fidelity out of the selection

*Given* checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the [fidelities](../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) ++story map++ and ++bounded context++ selected  
*When* the **Person** takes ++bounded context++ out of the selection in the guidance panel  
*Then* the guidance panel shows only ++story map++ selected  
  *And* the generate command names *stories-story-map* alone

#### Scenario: Selecting a fidelity of a stage not chosen chooses its stage

*Given* checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has only the stage Discovery chosen  
*When* the **Person** selects the [fidelity](../../../space/session/practices/.context/practices-model.md#fidelitysessionoutput) ++scenarios++ in the guidance panel  
*Then* the guidance panel shows the stages Discovery and Specification chosen  
  *And* ++scenarios++ selected

#### Scenario Outline: Every open pane shows only the stages and fidelities chosen

Intended (the person, 2026-12-10, "huge miss: the toggles need to filter all UIs"): today the chat bar and the Files app filter, each on its own; the panel's choice notifies every pane, which reads the selection again from CDD (Show Only Chosen Stages And Fidelities In Every Open UI).

*Given* the File Explorer, the Knowledge Graph app, the Story UI and the Content Viewer are open under the guidance panel  
  *And* checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stages Discovery and Specification chosen  
*When* the **Person** turns the stage Specification off in the guidance panel  
*Then* within a second the {pane} shows {what it shows}  
  *But* it shows {what it hides}

##### Examples

| pane | what it shows | what it hides |
| --- | --- | --- |
| File Explorer | the story map's files, *.context/story-map.md* and *.context/thin-slice.md* | the scenario files and the domain model files |
| Knowledge Graph app | the epics, sub-epics, stories and increments | the scenarios, steps and domain classes |
| Story UI | the epics, sub-epics and stories of the story map | the scenarios and steps under the stories |
| Content Viewer | the rules of the story map as callouts beside *.context/story-map.md* | the callouts of other fidelities' rules |

#### Scenario: A stage turned off leaves every open pane

*Given* the File Explorer, the Knowledge Graph app and the Story UI are open under the guidance panel  
  *And* checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stages Discovery and Specification chosen  
*When* the **Person** turns Specification off in the guidance panel  
*Then* within a second none of the three panes shows a file, node or scenario of a Specification fidelity

#### Scenario: Offer a switch for each stage and practice and none for a fidelity

*Given* checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen, with Stories and DDD on  
*When* the **Person** opens the guidance page on checkout-flow  
*Then* the guidance panel draws a switch for each stage, Discovery, Specification, Implementation and Hardening, and one for each practice  
  *But* no switch for a fidelity, since a stage and a practice together name each fidelity  
  *And* the fidelities that count are ++story map++ and ++bounded context++, those Discovery names of Stories and DDD

#### Scenario: Choosing a stage adds its fidelities to every action

*Given* checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen, with Stories and DDD on  
*When* the **Person** chooses the stage Specification too in the guidance panel  
*Then* the fidelities that count are ++story map++, ++bounded context++, ++scenarios++ and ++domain model++  
  *And* the generate command reads */actions-generate stories-story-map ddd-bounded-context stories-scenarios ddd-model session=.sessions/checkout-flow/session.json*, with the formats chosen

#### Scenario: Turning a practice off takes its fidelities out of every action

*Given* checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stages Discovery and Specification chosen, with Stories and DDD on  
*When* the **Person** turns DDD off in the guidance panel  
*Then* the fidelities that count are ++story map++ and ++scenarios++  
  *And* the generate command names *stories-story-map stories-scenarios* alone

#### Scenario: Refuse a fidelity chosen on its own

*Given* checkout-flow's [guidance selection](../../../space/session/practices/.context/practices-model.md#guidanceselection) has the stage Discovery chosen, with Stories and DDD on  
*When* the **Person** has a chat choose the fidelity ++story map++ on its own in checkout-flow's guidance selection  
*Then* the guidance selection refuses it, naming the parts it takes: stage, practice, format, master, files, rules, rule, cross_file and rules_counted  
  *And* it still counts ++story map++ and ++bounded context++, its version unchanged
