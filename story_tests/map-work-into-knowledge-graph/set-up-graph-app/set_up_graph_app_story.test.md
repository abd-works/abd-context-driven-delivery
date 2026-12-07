---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Review Violations In Graph App <!-- id:ep-7duaqg -->

### Domain terms

- ++drawio file++ — a diagram file; the Inspector shows it as its diagram, with a Source tab for its XML.
- ++shape++ — a cell in the diagram, tied to the lines of its source.

> In steps: ${field} is a column of the scenario's Examples.

## Examples

### information-architecture.drawio shapes

| shape | source lines | violation |
| --- | --- | --- |
| Ticket details | 8 to 10 | screen-story-budget: the screen shows 7 stories, about 4 fit |
| CDD Kanban | 4 | none |
| Chat Bar | 3 | none |

## Story: Display Drawio File As Diagram <!-- id:st-g9d8mq -->

### Evidence

| Source | Note |
|--------|------|
| artifact comment, 2026-11-06 | "inspector doesn't support drawio → add as explicit story; must support drawio" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: The drawio file shows as its diagram with the violating shape in red <!-- id:sc-o0jebe -->

*Given* checkout-flow's latest graph holds the screen-story-budget violation on information-architecture.drawio <!-- id:st-6b34at -->  
*When* the Person opens information-architecture.drawio in the Inspector <!-- id:st-d0lj9t -->  
*Then* it shows as its diagram <!-- id:st-bqisbc -->  
  *And* the Ticket details shape is red with screen-story-budget <!-- id:st-18pfe6 -->

#### Scenario Outline: Picking a shape opens its lines in Source <!-- id:sc-54v3gl -->

*Given* information-architecture.drawio shows as its diagram in the Inspector <!-- id:st-rxo3iy -->  
*When* the Person picks the ${shape} shape <!-- id:st-ka13qz -->  
*Then* the Source tab opens at lines ${source lines} <!-- id:st-q3ywzp -->

##### Examples

| shape | source lines |
| --- | --- |
| Ticket details | 8 to 10 |
| CDD Kanban | 4 |
| Chat Bar | 3 |

#### Scenario: With violations hidden the diagram shows no red shape <!-- id:sc-non2ty -->

*Given* information-architecture.drawio shows as its diagram <!-- id:st-n21auz -->  
  *But* Show violations is off in the Inspector <!-- id:st-tq81l9 -->  
*When* the Person looks at the diagram <!-- id:st-zdaws2 -->  
*Then* no shape is red <!-- id:st-b9cvzs -->

## Story: Test Knowledge Graph Explorer On Session Files <!-- id:st-jp9l9n -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md` | Requested 2026-11-06: the Graph app loads a CDD session's files and its specs run against them |

#### Scenario: Each gap a spec finds becomes an Intended story <!-- id:sc-yec0iw -->

*Given* checkout-flow's session folder holds its story map, model and code <!-- id:st-2wy67w -->  
*When* the Agent runs the Graph app's specs on checkout-flow's files <!-- id:st-8we38d -->  
*Then* every spec that fails names its gap <!-- id:st-yfye55 -->  
  *And* each gap is added to the Graph app's story map as an Intended story <!-- id:st-5kyyjg -->
