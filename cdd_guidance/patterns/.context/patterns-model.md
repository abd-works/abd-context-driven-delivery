# cdd_guidance/patterns

Each pattern is a *Pattern*, a *PracticeGuidance* named by its folder, that adds rules for one kind of solution, and its *GraphOverlay*, kept as `graph_overlay`, adds the nodes and facts those rules read; *DomainDrivenStack* is the base for a domain-organized TypeScript stack such as *LernDomainDriven* and *MernDomainDriven*. Importing the package registers the patterns with harness/graph's *PatternOverlays*, after registering the practices they build on.

- **Purpose:** Add the guidance and the graph rules one kind of solution needs on top of the practices, without changing a practice.
- **Seam (terms):** Pattern, FactFile, DomainDrivenStack, LernDomainDriven, MernDomainDriven, CddArchitecture, CddClaudeMod, LernOverlay, CddArchitectureOverlay
- **Dependencies (one-way):** harness/agent_tools, harness/guidance, harness/graph, cdd_guidance/practices (the package, which registers the practices), cdd_guidance/practices/stories, cdd_guidance/practices/ddd, cdd_guidance/practices/bdd, cdd_guidance/practices/clean_engineering (*SourceText*, to read facts)

## Pattern : PracticeGuidance

A pattern's guidance, written in TypeScript unless the pattern names another language (default_format), named by the folder it is defined in, the name a graph applies it by.

------
+ pattern: str
+ default_format: str
	// typescript; CddArchitecture works in python
	// its folder's name; a class only patterns share names itself none
+ << composition >> graph_overlay: GraphOverlay
	// the base overlay, which gives the pattern's rules; a pattern that reads nodes makes its own
+ builds_on: tuple[str, ...] = ()
	// The patterns it builds on, by name, such as ("cdd_tool",) for the CDD guidance pattern: a graph applies each before it, so its schema's is: names one of their node types by its key (is: cddDomainClass) and its reading refines the nodes theirs typed.
----

## FactFile

A file a pattern's overlay reads once: the node type it becomes and the facts it carries on it, so a rule never opens a file.

+ FactFile(relative: str, text: str)
------
+ relative: str
+ node_type: str
+ facts: dict
----
+ FactFile.at(root: Path, path: Path, *held): FactFile

## DomainDrivenStack : Pattern

Implementation fidelity for a domain-module-organized TypeScript stack on an already-designed vertical slice: acceptance tests first, with Stories at acceptance_tests in TypeScript, then the production code they drive. Shared by the stack patterns; itself no pattern.

------
----

## LernDomainDriven : DomainDrivenStack

The LERN stack: lowdb JSON files, Express, React, and Node, in TypeScript, organized by domain module.

------
+ << composition >> graph_overlay: LernOverlay
----
+ test_setup_text(root: Path): str
---<<creates>>--> LernOverlay

## LernOverlay : GraphOverlay

Reads the LERN tiers of a working copy onto the practices the graph holds: behavior files on BDD, tier files on DDD's aggregates, and story files on Stories.

------
+ direct_kinds: frozenset[str]
----
+ read(graph: Graph): None
---<<finds a practice with>>--> Ddd
---<<finds a practice with>>--> Stories
---<<finds a practice with>>--> Bdd
---<<reads facts with>>--> SourceText

## MernDomainDriven : DomainDrivenStack

The MERN stack: MongoDB, Express, React, and Node, in TypeScript, organized by domain module.

------
----

## CddArchitecture : Pattern

The CDD architecture: a practice's class, document, node schema, formats, and graph reading; one way to load, save, and render a model; and the MCP tools and language adapters through which views and other languages reach it. Works in Python (default_format).

------
+ << composition >> graph_overlay: CddArchitectureOverlay
----
---<<creates>>--> CddArchitectureOverlay

## CddArchitectureOverlay : GraphOverlay

Adds to Clean Engineering's part of the graph each practice of a working copy, linked to its document, formats, graph reading, and node schema; each file that reads a model's text outside the readings; and each access tier file, with the facts its rules read.

------
----
+ read(graph: Graph): None
---<<finds a practice with>>--> CleanEngineering
---<<reads facts with>>--> SourceText

## CddClaudeMod : Pattern

A Claude Code mod that is a view of the CDD domain: each component runs view, client, MCP tool, domain.

------
+ << composition >> graph_overlay: GraphOverlay
----
