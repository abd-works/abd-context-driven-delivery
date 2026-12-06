# Story Map — Complete Graph-First Architecture

# (E) Build Guideline
## (E) Define Guideline Content
* each Convert story moves that part of an existing guideline onto the new graph-first structure
### (S) Person --> Organise Context Into Guideline
### (S) Person --> Convert Existing Context Into Guideline
### (S) Person --> Define Guideline Schema
### (S) Person --> Convert Existing Guideline Schema
### (S) Person --> Generate Rule Markdown
### (S) Person --> Convert Existing Rule Markdown
### (S) Person --> Declare Guideline Formats
### (S) Person --> Convert Existing Guideline Formats
## (E) Write Guideline Code
### (S) Person --> Write Rule Code
### (S) Person --> Convert Existing Rule Code
### (S) Person --> Write Guideline Code
### (S) Person --> Convert Existing Guideline Code
### (S) Person --> Write Model Code
### (S) Person --> Convert Existing Model Code
## (E) Define Practice Guideline Content
### (S) Person --> Define Practice Guideline Schema
### (S) Person --> Convert Existing Practice Guideline Schema
### (S) Person --> Add Fidelities To Practice
### (S) Person --> Nest Rules And Guidelines Under Fidelity
### (S) Person --> Convert Stories Practice Guideline To New Architecture

# (E) Install Guideline
## (E) Install Base Guideline
### (S) Installer --> Publish Guidance Files
* the guideline's skills, action commands and rules files (`FileInstallation`: `SkillInstallation`, `CommandInstallation`, `RulesInstallation` in `harness/installation/files.py`), as Publish Guidance Files on the main map
### (S) Installer --> Publish MCP Manifest
* the guideline's operations recorded and published to MCP (`McpInstallation`, `harness/mcp/mcp_server.py`), as Record Mcp Operation and Publish Mcp Manifest on the main map
### (S) Installer --> Write Language Adapters
* typed code for a toolset annotated `@language_adapter` (`Installer.write_language_adapters`, `harness/installation/language_adapter.py`)
### (S) Installer --> Generate UI Components
## (E) Install Practice Guideline
### (S) Installer --> Publish Fidelity Rules Files
* the practice's shared rules and each fidelity's rules, scoped by paths, such as `rules/practices/stories/stories-story-map.md` (`RulesInstallation`)
### (S) Installer --> Publish Fidelity MCP Tools
* one MCP tool for each fidelity, such as `stories-story-map` (`McpInstallation`)
### (S) Installer --> Publish Fidelity Skills
* one skill for the practice that lists each fidelity, and one skill for each fidelity, such as `practices-stories-stories-story-map` (`FileInstallation`, `harness/installation/files.py`)
### (S) Installer --> Generate And Install Stories Practice
### (S) Installer --> Publish Stories Practice Skills
* the Stories practice's own skills: the practice skill and one skill for each of its fidelities, `practices-stories-stories-story-map` and the rest
* the basic case: the same edits for a node of any kind

# (E) Interact With Knowledge Graph Nodes Using MCP And Python Tools
## (E) Edit Nodes
### (S) Guidance --> Add Edit Delete And Move Node
### (S) Guidance --> Browse Search And Filter Nodes
### (S) Person --> Invoke Guideline UI
## (E) Validate Nodes
### (S) Guidance --> Get Rule Violations
### (S) Guidance --> Correct Violations
### (S) Person --> Edit And Validate Stories Nodes
### (S) Person --> Edit And Validate DDD Nodes
### (S) Person --> Edit And Validate UX Nodes
### (S) Person --> Edit And Validate Clean Engineering Nodes
### (S) Person --> Edit And Validate BDD Nodes

# (E) Interact With Knowledge Graph Nodes Using Skills And Commands
## (E) Generate And Validate Output
* the node tools change the structure, the AI writes only the content; one story for each practice
### (S) Action --> Generate Structure Using Node Tools
### (S) Action --> Generate Content With AI
### (S) Person --> Validate Output Using Node Facts
### (S) Person --> Judge Content Nodes With AI
### (S) Person --> Fix Structure Using Node Tools
### (S) Person --> Rewrite Violating Content With AI
### (S) Person --> Generate And Validate Stories Practice Content
### (S) Person --> Generate And Validate DDD Practice Content
### (S) Person --> Generate And Validate UX Practice Content
### (S) Person --> Generate And Validate Clean Engineering Practice Content
### (S) Person --> Generate And Validate BDD Practice Content
## (E) Sketch And Iterate Output
### (S) Person --> Sketch Shell As Nodes
### (S) Person --> Iterate Structure And Content On Nodes
### (S) Person --> Record Grill Answer On Node
## (E) Render And Document Output
### (S) Person --> Render Formats From Nodes
### (S) Person --> Document Existing Files Into Nodes

# (E) Generate Output
* parked on the board, waiting for a place
## (E) Improve Guideline With Examples
### (S) Person --> Generate Guideline Examples
### (S) Person --> Add Examples From Existing Work
### (S) Person --> Correct Guideline From Identified Errors
* the errors the examples show update the guideline's rules, examples and other content
## (E) Answer Board Comments
### (S) Person --> Answer Board Comment Through Node Tools

# (E) Interact With Nodes Using UI Component
## (E) Navigate Knowledge Tree
### (S) Person --> Show Nodes With Edges And Facts
### (S) Person --> Filter Nodes
### (S) Person --> Search Nodes
### (S) Person --> Expand And Collapse Nodes
## (E) Edit In Knowledge Tree
### (S) Person --> Add Node Under Node
### (S) Person --> Move Node
* move it before another node, or under another parent, as the graph tools' `move_before` and `nest_under` do
### (S) Person --> Edit Fact
### (S) Person --> Rename Node
### (S) Person --> Remove Node
## (E) Follow Edges From Node
### (S) Person --> Filter Graph To Edges From Selected Node
* approx one story for each edge kind, such as a story's scenarios, classes and examples
## (E) Coordinate Selection Across Views
### (S) Person --> Select Node From Other Node Selection
### (S) Person --> Render Node From Other Node Selection
### (S) Person --> Sync Filters Across Views
## (E) Interact In File Explorer
### (S) Person --> Show File In Content Viewer
* existing: the file's rendered page and its source (`file-view.tsx`, `file-source-view.tsx` in `harness/files_app/app/files`)
### (S) Person --> Show File's Nodes In UI View
* new: the file's nodes drawn by the UI component, beside the content viewer
## (E) Interact In Practice Explorer
* each practice's own explorer, drawing its nodes through their node kinds' components
### (S) Person --> Interact With Story Nodes In Practice Explorer
### (S) Person --> Interact With Class Nodes In Practice Explorer
### (S) Person --> Interact With DDD Nodes In Practice Explorer
### (S) Person --> Interact With UX Nodes In Practice Explorer
## (E) Interact In Knowledge Graph Explorer
* the same node kinds, for every practice, in the knowledge graph explorer
### (S) Person --> Interact With Story Nodes In Graph Explorer
### (S) Person --> Interact With Class Nodes In Graph Explorer
### (S) Person --> Interact With DDD Nodes In Graph Explorer
### (S) Person --> Interact With UX Nodes In Graph Explorer
## (E) Interact In Content Explorer
* the same node kinds again, in the content explorer
### (S) Person --> Interact With Story Nodes In Content Explorer
### (S) Person --> Interact With Class Nodes In Content Explorer
### (S) Person --> Interact With DDD Nodes In Content Explorer
### (S) Person --> Interact With UX Nodes In Content Explorer
