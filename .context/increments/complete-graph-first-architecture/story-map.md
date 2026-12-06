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
### (S) Person --> Convert DDD Practice Guideline To New Architecture
### (S) Person --> Convert UX Practice Guideline To New Architecture
### (S) Person --> Convert Clean Engineering Practice Guideline To New Architecture
### (S) Person --> Convert BDD Practice Guideline To New Architecture

# (E) Install Guideline
## (E) Install Base Guideline
### (S) Installer --> Publish Guidance Files
* the guideline's skills, action commands and rules files (`FileInstallation`: `SkillInstallation`, `CommandInstallation`, `RulesInstallation` in `harness/installation/files.py`), as Publish Guidance Files on the main map
### (S) Installer --> Publish MCP Manifest
* the guideline's operations recorded and published to MCP (`McpInstallation`, `harness/mcp/mcp_server.py`), as Record Mcp Operation and Publish Mcp Manifest on the main map
### (S) Installer --> Write Language Adapters
* typed code for a toolset annotated `@language_adapter` (`Installer.write_language_adapters`, `harness/installation/language_adapter.py`)
### (S) Installer --> Generate UI Components
### (S) Installer --> Generate Base UI Components For Stories Practice
### (S) Installer --> Generate Base UI Components For DDD Practice
### (S) Installer --> Generate Base UI Components For UX Practice
### (S) Installer --> Generate Base UI Components For Clean Engineering Practice
### (S) Installer --> Generate Base UI Components For BDD Practice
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
## (E) Edit And Validate Nodes
### (S) Guidance --> Add Edit Delete And Move Node
### (S) Guidance --> Browse Search And Filter Nodes
### (S) Guidance --> Get Rule Violations
### (S) Guidance --> Correct Violations
### (S) Action --> Generate Structure Using Node Tools
### (S) Person --> Edit And Validate Stories Nodes
### (S) Person --> Edit And Validate DDD Nodes
### (S) Person --> Edit And Validate UX Nodes
### (S) Person --> Edit And Validate Clean Engineering Nodes
### (S) Person --> Edit And Validate BDD Nodes

# (E) Interact With Knowledge Graph Nodes Using Skills And Commands
## (E) Generate And Validate Output
* the node tools change the structure, the AI writes only the content; one story for each practice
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
## (E) Improve Guideline With Examples
### (S) Person --> Generate Guideline Examples
### (S) Person --> Add Examples From Existing Work
### (S) Person --> Correct Guideline From Identified Errors
* the errors the examples show update the guideline's rules, examples and other content

# (E) Generate Output
* parked on the board, waiting for a place
## (E) Answer Board Comments
### (S) Person --> Answer Board Comment Through Node Tools

# (E) Interact With Nodes Using UI Component
## (E) Navigate Knowledge Tree In Explorer UI
### (S) Person --> Invoke Guideline Explorer UI
### (S) Person --> Show Nodes With Edges And Facts
### (S) Person --> Filter Nodes
### (S) Person --> Search Nodes
### (S) Person --> Expand And Collapse Nodes
### (S) Person --> Navigate Stories Nodes In Explorer UI
### (S) Person --> Navigate DDD Nodes In Explorer UI
### (S) Person --> Navigate UX Nodes In Explorer UI
### (S) Person --> Navigate Clean Engineering Nodes In Explorer UI
### (S) Person --> Navigate BDD Nodes In Explorer UI
## (E) Edit Knowledge Tree In Explorer UI
### (S) Person --> Add Remove Delete And Move Node In Knowledge Explorer
### (S) Person --> Edit Node In Knowledge Explorer
### (S) Person --> Edit Node Association Or Edge In Knowledge Explorer
### (S) Person --> Edit Stories Nodes In Knowledge Explorer
### (S) Person --> Edit DDD Nodes In Knowledge Explorer
### (S) Person --> Edit UX Nodes In Knowledge Explorer
### (S) Person --> Edit Clean Engineering Nodes In Knowledge Explorer
### (S) Person --> Edit BDD Nodes In Knowledge Explorer
## (E) Edit Node In Practice Explorer
### (S) Person --> Render Practice Graph In Practice Explorer
### (S) Person --> Edit Node In Practice Explorer
### (S) Person --> Display Node In Practice Explorer From Explorer Selection
### (S) Person --> Link To Other Nodes In Open Practice Explorer
### (S) Person --> Filter Node Children To Edges From Selected Node In Explorer UI
### (S) Person --> Sync Filters Across All UIs
### (S) Person --> Edit Stories Node In Practice Explorer
### (S) Person --> Edit DDD Node In Practice Explorer
### (S) Person --> Edit UX Node In Practice Explorer
### (S) Person --> Edit Clean Engineering Node In Practice Explorer
### (S) Person --> Edit BDD Node In Practice Explorer
## (E) Send Comments To Chat
* the comments the file viewer takes today (`file-comments` add, edit, remove, send), on a node, an edge or any other part of any UI
### (S) Person --> Add Comment To Node Or Edge In Any UI
### (S) Person --> Edit Comment On Node Or Edge
### (S) Person --> Delete Comment On Node Or Edge
### (S) Person --> Send Comments To Chat As Draft
## (E) Interact In File Explorer
### (S) Person --> Traverse Nodes In UI View
### (S) Person --> Show File In Content Viewer
* existing: the file's rendered page and its source (`file-view.tsx`, `file-source-view.tsx` in `harness/files_app/app/files`)
### (S) Person --> Interact With Story Nodes In Content Explorer
### (S) Person --> View Files And Folders Of Selected Node
* every file and folder that holds the selected node, or nodes related to it
### (S) Person --> Filter Details UI On Selected File Or Folder
### (S) Person --> View Stories Files And Folders In File Explorer
### (S) Person --> View DDD Files And Folders In File Explorer
### (S) Person --> View UX Files And Folders In File Explorer
### (S) Person --> View Clean Engineering Files And Folders In File Explorer
### (S) Person --> View BDD Files And Folders In File Explorer
## (E) Interact In Practice Explorer
* each practice's own explorer, drawing its nodes through their node kinds' components
### (S) Person --> Interact With Story Nodes In Practice Explorer
### (S) Person --> Interact With Class Nodes In Practice Explorer
### (S) Person --> Interact With DDD Nodes In Practice Explorer
### (S) Person --> Interact With UX Nodes In Practice Explorer
## (E) Interact In Knowledge Graph Explorer
* the same node kinds, for every practice, in the knowledge graph explorer
### (S) Person --> Interact With Story Nodes In Graph Viewer
### (S) Person --> Interact With Class Nodes In Graph Explorer
### (S) Person --> Interact With DDD Nodes In Graph Explorer
### (S) Person --> Interact With UX Nodes In Graph Explorer
## (E) Interact In Content Viewer
* the same node kinds again, in the content explorer
### (S) Person --> Display Violations In Content Viewer
### (S) Person --> Interact With Class Nodes In Content Viewer
### (S) Person --> Interact With DDD Nodes In Content Viewer
### (S) Person --> Interact With UX Nodes In Content Viewer
