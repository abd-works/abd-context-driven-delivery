## Story: Hand Actions The Node Tools Of Each Fidelity

### Domain terms

- ++action instructions++ — what generate, render, iterate, satisfy and repair install for each listed fidelity: its rules, and the node tools that change the node types the fidelity writes.
- ++node tool++ — an `@agent_tool` operation of a node toolset whose `practice_class` is the practice, read from its annotations, so the list cannot drift from the code.

> Evidence: every scenario here is Intended (`.sessions/graph-fixes/model-editing-strategy.md`, section 4). The actions gather each fidelity's rules into their instructions today, and no node tools.

## Examples

### fidelity node tools

| fidelity | node tools |
| --- | --- |
| ++story map tools++ | story-map.new_epic, epic.new_epic, epic.new_story, epic.rename, story.rename, epic.move_before, story.move_before, epic.remove, story.remove |
| ++scenarios tools++ | story.new_scenario, scenario.new_step, step.new_continuation, step.edit_text, scenario.rename, scenario.move_before, scenario.remove, example.edit_field, example.rename, example.remove |

### Behaviors

#### Scenario: Generate at the story map fidelity lists the story map's node tools

*Given* the Stories node toolsets hold the ++story map tools++  
*When* the installer writes the generate action's ++action instructions++ for the Stories story map fidelity  
*Then* the generate instructions list the ++story map tools++ as the way to change the story map  
  *And* the generate instructions list no scenario or step tool for the story map

#### Scenario: Generate at the scenarios fidelity lists the scenario, step and example tools

*Given* the Stories node toolsets hold the ++scenarios tools++  
*When* the installer writes the generate action's ++action instructions++ for the Stories scenarios fidelity  
*Then* the generate instructions list the ++scenarios tools++ as the way to change a scenarios file

#### Scenario: A practice with no node toolsets lists no node tools

*Given* no node toolset names Clean Engineering as its practice  
*When* the installer writes the generate action's ++action instructions++ for the Clean Engineering code fidelity  
*Then* the generate instructions hold the code fidelity's rules  
  *But* list no node tools
