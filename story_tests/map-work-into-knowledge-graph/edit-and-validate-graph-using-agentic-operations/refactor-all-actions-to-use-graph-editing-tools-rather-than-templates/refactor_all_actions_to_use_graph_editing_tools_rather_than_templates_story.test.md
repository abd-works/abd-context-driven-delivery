## Story: Refactor All Actions To Use Graph Editing Tools Rather Than Templates

### Domain terms

- ++generate++ — the action that writes a fidelity's artifact; after this story it changes a model through the fidelity's node tools instead of writing the file from the fidelity's template.
- ++story map++ — the Stories model the knowledge graph read from `.context/story-map.md`.

> Evidence: Intended (`.sessions/graph-fixes/model-editing-strategy.md`, sections 2 and 4). Generate today hands the agent the fidelity's template, and the agent writes the file with its Edit or Write tool.

## Examples

### story added

| node | type | parent |
| --- | --- | --- |
| ++Add Book To Cart++ | Story | Fill Cart |
| ++Fill Cart++ | Sub-epic | Sell Books |

### Behaviors

#### Scenario: Generate writes the story map through the node tools, not its template

*Given* the ++story map++ holds the sub-epic ++Fill Cart++ with no stories  
*When* the Agent generates ++Add Book To Cart++ under ++Fill Cart++ at the story map fidelity  
*Then* the session log shows epic.new_story for ++Add Book To Cart++  
  *And* the session log shows no Edit or Write of `.context/story-map.md`  
  *And* the ++story map++ holds ++Add Book To Cart++ under ++Fill Cart++
