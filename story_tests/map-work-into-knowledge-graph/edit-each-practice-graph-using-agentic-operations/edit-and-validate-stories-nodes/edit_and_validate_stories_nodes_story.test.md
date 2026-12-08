## Story: Edit And Validate Stories Nodes

### Domain terms

- ++story map++ — the Stories model the knowledge graph read from `.context/story-map.md`.
- ++violation++ — a rule a node breaks, with its practice, file and the lines it covers.

> Evidence: Intended (`.sessions/graph-fixes/model-editing-strategy.md`, section 1). An edit through a node tool keeps the file as read in the graph's manifest, so its check reads nothing again.

## Examples

### renamed story

| story | sub-epic | rule broken |
| --- | --- | --- |
| ++Process Cart++ | Fill Cart | story-name-captures-system-mechanic |
| ++Add Book To Cart++ | Fill Cart | |

### Behaviors

#### Scenario: An edited story is checked against the Stories rules

*Given* the ++story map++ holds ++Add Book To Cart++ under Fill Cart with no ++violation++  
*When* the Person renames ++Add Book To Cart++ to ++Process Cart++ through story.rename  
*Then* the ++story map++ holds ++Process Cart++ under Fill Cart  
  *And* the Person sees a story-name-captures-system-mechanic ++violation++ on ++Process Cart++'s line of `.context/story-map.md`  
  *And* no other Stories file is read again
