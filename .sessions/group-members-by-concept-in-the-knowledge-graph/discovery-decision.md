# Discovery decision — group members by concept in the knowledge graph

Decided 2026-12-02 with the person, in the ticket's chat. This is Discovery: it settles the shape and leaves names of fields and the exact rule wording to Specification.

## Where things stand today (read from the code on this branch)

- A member's concept is a **fact** on each *Property* and *Operation* (`graph_facts` holds `concept`; `property.py`, `operation.py`), a plain string.
- Every format already writes and reads it: the class card's `// Lines` line (`markdown/class_card.py`), a `concept: Lines` comment in draw.io, whiteboard, JSON, and in **code** too — Python reads `# concept:` (`python_class_model.py`), TypeScript, JavaScript and Java read `// concept:` (`c_family_parse.py`), and `code_class_model.py` writes them (`concepts.py` *ConceptComments*). The ticket's "code formats do not yet" is out of date.
- The story explorer's class boxes group members by the fact (`class_cards.py` reads `get_fact("concept")`; `explorer.dc.html` folds each concept).
- The Files app's graph view and the Graph app show no concepts: their explorer trees (`harness/graph/explorer.py`) put every member straight under its class.
- No rule reads concepts. Grouping by concept is already a paragraph of the Clean Engineering **model** fidelity's Guidance ("Gather a class's members by the concept they serve, when it has more than one").

## Scope — a Clean Engineering concern

Concepts belong to Clean Engineering's class model (the person, 2026-12-02: "this is a CE thing"). DDD inherits them without work of its own: every building block is a *DomainClass*, which subclasses *OoadClass* (`ddd/model/building_blocks.py`), so an Entity or Aggregate Root gathers its members by concept as any class does. BDD does not take part ("BDD doesn't care about concepts"): its specs describe behaviour, not how a class's members are grouped. The work runs through the Stories fidelities and Clean Engineering's modules, model and code.

## Decision 1 — a concept is a node in the knowledge graph

A **Concept** node sits between a class and the members that serve it, named as the class's responsibility bullet names it.

- **One model, not two.** The Concept node replaces the string fact: a member refers to its Concept rather than holding its name a second time (`do-not-invent-parallel-object-models`). Formats keep writing and reading the name as they do now; the class makes its Concept nodes from the names read, in the order each first comes.
- **Members stay the class's members.** A property's and an operation's owner, its node id (`clean_engineering:Operation:add`), and the edges that reach it — a step that `invokes` it, an example that names it — stay as they are. The Concept *groups* members; it does not own them, so a lookup by class and member name never goes through a concept.
- **Members under no concept** (the class's own identity, which the guidance keeps first) sit directly under the class, as they do now.
- **The graph mirrors the source.** A class whose card writes a single concept line gets one Concept node, so the rule below can find it; a render writes no heading for it, as today.
- **What it gives the viewers:** the explorer tree reads Class → Concept → member from the graph itself, so the Files app's graph view and the Graph app (which shares `explorer.py` and is retiring into the Files app) show concepts without grouping members on their own; the story explorer's class boxes read the Concept nodes instead of the fact. Rules attach a violation to the Concept it is about, at the line of its heading.
- **Why a node, not a fact:** the person chose it. It is the place each viewer and rule finds a concept without repeating the grouping, and the place a concept's description (its responsibility bullet) and later its links to stories can live. Its cost is in the readers: every format's reader makes Concept nodes instead of setting a string, and `class_cards.py` changes how it reads sections.

## Decision 2 — grouping by concept is a rule of the model fidelity

The existing Guidance paragraph stays, and the model fidelity gains a rule, working name `gather-members-by-concept`:

- **Checked by the graph:** no class writes exactly one Concept, since one heading over every member tells a reader nothing; no Concept is empty. Members before the first concept are the class's identity, which the guidance keeps first under no concept, so they are not a violation.
- **Judged:** each Concept's name matches one of the class's responsibility bullets.

Specification decides whether the code fidelity checks the same rule on code's `concept:` comments.

## What the next fidelities do

- **Specification:** add *Concept* to the class model (`model/.context/ooad-model.md`): *OoadClass* `concepts`, each member's `concept` as a *Concept*. Write the scenarios for the Files app's graph view, the graph's reading of concepts, and the rule; update the class box scenarios to read Concept nodes. Write the rule into `clean_engineering.md` with its failing and repaired examples (`rules/rule_examples.py`).
- **Implementation:** the graph tree, every format's reader, `class_cards.py`, the explorer tree, and the rule's check — Flow A for the graph tree in the Files app (a viewer that has not shown concepts before), Flow B for the formats, whose round trip specs already run.

## Roots set for this session

Practice roots at the project root (`.context`); Stories scenarios and acceptance tests, and BDD, in `story_tests/explore-stories-in-story-ui/read-classes-in-class-boxes`; UX front-end code in `ux/model/claude_design`, `harness/files_app/app/files`, `harness/graph/app/graph`, `harness/graph/app/explorer`; Clean Engineering model and code in `clean_engineering/model`, `clean_engineering/reading`, `ux/model/claude_design`, `harness/files_app/app/files`, `harness/graph/explorer.py`, `harness/graph/model_node.py` (code also `harness/graph/app/graph` and `app/explorer`). Specification will need to add the story_tests sub-epics of the new stories (read-practice-trees-from-source, explore-graph-in-files-app) and `clean_engineering/rules`.
