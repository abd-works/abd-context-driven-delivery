## Story: Generate Structure Using Node Tools

### Domain terms

- ++generate++ — the action that writes a fidelity's artifact from its rules; at the story map fidelity it writes each node through the node tools.
- ++story map++ — the Stories model the knowledge graph read from `.context/story-map.md`.

> Evidence: every scenario here is Intended (`.sessions/graph-fixes/model-editing-strategy.md`, sections 2 and 4).

## Examples

### bookshop map asked for

| node | type | parent |
| --- | --- | --- |
| ++Sell Books++ | Epic | |
| ++Fill Cart++ | Sub-epic | Sell Books |
| ++Add Book To Cart++ | Story | Fill Cart |

### Behaviors

#### Scenario: Generate adds each epic and story through the node tools

*Given* the ++story map++ holds no epic  
*When* the Agent generates the story map for ++Sell Books++, ++Fill Cart++ and ++Add Book To Cart++  
*Then* the session log shows story-map.new_epic, epic.new_epic and epic.new_story, one for each node  
  *And* the ++story map++ holds ++Add Book To Cart++ under ++Fill Cart++ under ++Sell Books++  
  *And* the session log shows no Edit or Write of `.context/story-map.md`

#### Scenario: A duplicate name in a generated structure is refused

*Given* the ++story map++ holds ++Add Book To Cart++ under ++Fill Cart++  
*When* the Agent generates the story Add Book To Cart under ++Fill Cart++ again  
*Then* the Agent receives a refusal saying ++Fill Cart++ already holds Add Book To Cart  
  *And* the ++story map++ holds one ++Add Book To Cart++ under ++Fill Cart++
