## Story: Refuse Hand Edit Of Practice Model File

### Domain terms

- ++model file++ — a file a practice's fidelity declares as its output and a node tool writes: the story map (`.context/story-map.md`) and each scenarios file (`*_story.test.md`) for Stories.
- ++node tool++ — an `@agent_tool` operation of a node toolset whose `practice_class` is the practice, such as `epic.new_story` or `scenario.new_step`, which changes one node and its own lines in its file.
- ++refusal++ — the answer the edit hook gives an agent's Edit or Write of a model file: the file, that it is the practice's model, and the node tools that change it.
- ++edit hook++ — the one refusal operation on `PracticeGuidance`, published as `@hook("preToolUse")` for Cursor and asked by the cdd mod's `tool.call` for Claude Code.

> Evidence: every scenario here is Intended. On 2026-12-07 an agent hand-edited `.context/story-map.md` although `epic.new_story` and `story.rename` were there, and the read of every Stories file again took about 100 seconds (`.sessions/graph-fixes/model-editing-strategy.md`).

## Examples

### model files

| model file | fidelity | node tools named |
| --- | --- | --- |
| ++story map++ | story map | epic.new_story, story.rename, story.move_before, story.remove |
| ++refuse hand edit scenarios++ | scenarios | story.new_scenario, scenario.new_step, step.new_continuation, step.edit_text, scenario.rename, scenario.remove |

The story map is `.context/story-map.md`. The refuse hand edit scenarios file is `story_tests/map-work-into-knowledge-graph/edit-and-validate-graph-using-agentic-operations/refuse-hand-edit-of-practice-model-file/refuse_hand_edit_of_practice_model_file_story.test.md`.

### files no node tool writes

| file | why it stays open |
| --- | --- |
| ++README++ | `README.md`, which no practice declares |
| ++refuse hand edit story test++ | `refuse_hand_edit_of_practice_model_file_story.test.py`, a story test whose bodies are code written by hand |

### Behaviors

#### Scenario: The agent's hand edit of the story map is refused

*Given* the Stories practice declares the ++story map++ as the output of its story map fidelity  
  *And* the Stories node toolsets hold epic.new_story, story.rename, story.move_before and story.remove  
*When* the Agent edits the ++story map++ with its Edit tool  
*Then* the Agent receives a ++refusal++ naming `.context/story-map.md` as the Stories practice's model  
  *And* the ++refusal++ lists epic.new_story, story.rename, story.move_before and story.remove as the tools that change it  
  *And* the ++story map++ holds the same lines it held before the edit

#### Scenario Outline: Each IDE refuses the hand edit through its own hook

*Given* the Agent works in {ide}  
*When* the Agent writes the ++story map++ with its Write tool  
*Then* {hook} answers deny with the same ++refusal++ the ++edit hook++ gives  
  *And* the ++story map++ holds the same lines it held before the write

| ide | hook |
| --- | --- |
| Claude Code | the cdd mod's tool.call, which asks the edit hook's MCP tool |
| Cursor | the preToolUse hook the installer writes into hooks.json |

#### Scenario: An edit of a file no practice declares goes ahead

*Given* no practice declares ++README++ as an output  
*When* the Agent edits ++README++ with its Edit tool  
*Then* ++README++ holds the Agent's change  
  *And* the Agent receives no ++refusal++

#### Scenario: A hand edit of a scenarios file is refused, naming the scenario tools

*Given* the Stories scenarios fidelity declares each `*_story.test.md` under story_tests as its output  
*When* the Agent edits ++refuse hand edit scenarios++ with its Edit tool  
*Then* the Agent receives a ++refusal++ naming the file as the Stories practice's model  
  *And* the ++refusal++ lists story.new_scenario, scenario.new_step, step.new_continuation, step.edit_text, scenario.rename and scenario.remove  
  *And* ++refuse hand edit scenarios++ holds the same lines it held before the edit

#### Scenario: A story test's code stays open to hand edits

*Given* the Stories acceptance tests fidelity declares ++refuse hand edit story test++, whose test bodies no node tool writes  
*When* the Agent edits a test body in ++refuse hand edit story test++  
*Then* ++refuse hand edit story test++ holds the Agent's change  
  *And* the Agent receives no ++refusal++

#### Scenario: An edit through a node tool still writes the story map

*Given* the ++story map++ holds the sub-epic Edit And Validate Graph Using Agentic Operations  
*When* the Agent adds the story Refuse Hand Edit Of Practice Model File under that sub-epic through epic.new_story  
*Then* the ++story map++ holds Refuse Hand Edit Of Practice Model File under Edit And Validate Graph Using Agentic Operations  
  *And* the Agent receives no ++refusal++
