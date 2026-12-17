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

#### Scenario: One written Python story test is checked

*Given* the graph holds the Stories of a project the size of this repository, one Python story test of it written since the graph read it  
*When* the Person checks that one story test against the Stories rules  
*Then* the Person sees each violation in that story test as it is written now (target: speed at most 5 s on dataset cdd-stories-one-python-story-test)

#### Scenario: Five written files are checked together

*Given* the graph holds the Stories of a project the size of this repository, five scenarios files and story tests of it written since the graph read them  
*When* the Person checks those five files together against the Stories rules  
*Then* the Person sees each violation in the five files as they are written now (target: speed at most 9 s on dataset cdd-stories-five-written-files)

#### Scenario: The written story map is checked

*Given* the graph holds the Stories of a project the size of this repository, its story map written since the graph read it  
*When* the Person checks the story map against the Stories rules  
*Then* the Person sees each violation on the story map as it is written now (target: speed at most 2 s on dataset cdd-story-map)

#### Scenario: The story map with one story renamed by hand is checked

*Given* the graph holds the Stories of a project the size of this repository, one story renamed in the story map's file since the graph read it  
*When* the Person checks the story map against the Stories rules  
*Then* the Person sees each violation of that story under its new name (target: speed at most 5 s on dataset cdd-story-map-one-story-renamed)

#### Scenario: A description given to a scenario before its first step stays above its steps

*Given* a scenario with no steps yet  
*When* the **Agent** gives the scenario a description, then adds its first step, in one batch  
*Then* the scenarios file writes the description just under the scenario's heading and the step under the description

#### Scenario: A note above a scenario in its story test moves with the scenario

*Given* a Python story test with a comment note on the line above one of its scenarios  
*When* the **Agent** moves the scenarios of the story before its last scenario, one by one  
*Then* the note stays on the line above its own scenario in the story test
