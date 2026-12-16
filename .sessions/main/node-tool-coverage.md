# Node tool coverage: every fact and relation of every node

Card c3e6fcc7646b. Pass 1 read each node type's facts and relations from its practice's `model/schema.yaml` and from the
model class's `graph_facts` and fields. Pass 2 read each node toolset's `@agent_tool` operations (listed through
`ToolsetMembers`, as `PracticeNodeTools` lists them) and asked each node class's `writes_edit_in` how every format the
practice declares writes each tool's edit. Pass 3, on a throwaway project, is still to come.

**Verdict: about a third of what a person edits has a node tool.** Names, descriptions, adding and removing children, and
moving before a sibling are covered in every practice. Missing in every practice: changing most facts other than the
name, moving a node under another parent, and linking or unlinking a relation. Clean Engineering has no tool for a
member's signature (parameters, types, return type, visibility, decorators), for a class's file or module, or for imports.

**What is missing now is read from the code, not from this table.** `NodeToolCoverage(practice).missing()`
(`harness/guidance/node_tool_coverage.py`, card beaf0683a530) names each edit no tool makes: a fact changed; a link added,
changed and removed; a child added, moved under another parent and removed.
`cdd_guidance/patterns/cdd_architecture/node_tools_cover_the_schema_spec.py` is red with that list until it is empty. The
tables below are pass 2's reading of 2026-12-14, with UX's tools as they are since ce8fde004; they also name what no schema
says, such as a class's file, an operation's visibility and the formats an edit is not written in, which the check does not ask.

How to read the cells:

- a tool name: the tool that makes that change.
- **MISSING**: no tool; today the change is a hand edit.
- *derived*: the graph computes it from the source (metrics, line numbers, links read from a call); nobody edits it
  directly, so it needs no tool.
- *-*: the operation does not apply to that fact.

Formats: md markdown, dio drawio, wb whiteboard (claude_artifact), py Python, ts TypeScript, json, html.
"Formats not written" lists the formats `writes_edit_in` answers `not_yet` for: the change waits in the change log and
that format is not written. Only a format that holds the node is listed: a format holds the nodes of the fidelities that
declare it in their outputs, the fidelity creating the node's type and each one after it
(`NodeToolCoverage.formats_of`). Stories' drawing and whiteboard are declared by the story map fidelity alone, so they
hold epics, stories and the thin slice's increments, and no scenario, step or example; those live in the scenarios
file and the story test code. No tool is built to write a node into a format that does not hold it.

## Clean Engineering (formats: md model and module cards, dio, wb, py, ts, js)

| Node | Fact or relation | Add | Change | Move | Remove | Formats not written |
|---|---|---|---|---|---|---|
| Module | name | - | module.rename | - | - | code keeps the folder's old name (warned, not renamed) |
| Module | description (purpose) | - | module.edit_description | - | - | |
| Module | dependencies (one-way) | - | module.set_dependencies | - | - | |
| Module | seam, constraint, seam terms | - | **MISSING** | - | - | |
| Module | language | - | **MISSING** | - | - | |
| Module | the module itself | **MISSING** (new_module) | - | **MISSING** (under another module) | **MISSING** | |
| Module | its files (a new file in the module) | **MISSING** | **MISSING** (rename file) | **MISSING** | **MISSING** | |
| Module | imported classes (imports) | *derived* from code, but a moved or renamed class needs its imports rewritten: **MISSING** | | | | |
| Package | the package (a folder inside a module) | **MISSING** | **MISSING** | **MISSING** | **MISSING** | |
| Class | name | - | ooad-class.rename | - | - | callers and imports in other files are not rewritten (pass 3 to confirm) |
| Class | description | - | ooad-class.edit_description | - | - | |
| Class | stereotypes | - | ooad-class.set_stereotypes | - | - | |
| Class | bases | - | ooad-class.set_bases | - | - | |
| Class | the class itself | ooad-class.new_class_after (beside an existing class only; the first class of a module or file: **MISSING**) | - | ooad-class.move_before (card order only; code keeps no order) | ooad-class.remove | new_class_after on a class named by its code: md not written |
| Class | its file | **MISSING** | **MISSING** | **MISSING** (to another file) | - | |
| Class | its module (belongsTo) | - | - | **MISSING** (to another module) | - | |
| Class | relationships (composition, aggregation, association, cardinality) | **MISSING** | **MISSING** | - | **MISSING** | |
| Class | dependsOn (card arrows) | **MISSING** on the card; *derived* in code | | | | |
| Class | concepts (responsibility bullets grouping members) | **MISSING** | **MISSING** | **MISSING** | **MISSING** | |
| Class | demonstratedThrough, usedBy | *derived* from links in story tests and specs | | | | |
| Class | measures (method count, complexity, coupling...) | *derived* | | | | |
| Operation, Property | the member itself | ooad-class.new_member | - | **MISSING** (before another member, to another class) | ooad-class.remove_member | |
| Operation, Property | name | - | ooad-class.rename_member | - | - | callers in other files not rewritten (pass 3 to confirm) |
| Operation | parameters (add, rename, retype, reorder, remove) | **MISSING** | **MISSING** | **MISSING** | **MISSING** | today: remove_member then new_member, which loses the body |
| Operation | return type | - | **MISSING** | - | - | |
| Property | type, value (default) | - | **MISSING** | - | - | |
| Operation, Property | visibility (private, protected) | - | **MISSING** (Python's leading `_` through rename_member only; TS `private` not at all) | - | - | |
| Operation, Property | static, class method, property, setter (decorators) | - | **MISSING** | - | - | |
| Operation | other decorators (`@agent_tool`, `@mcp`, `@persisted`) | **MISSING** | - | **MISSING** | **MISSING** | |
| Operation, Property | description (doc comment, card notes) | - | **MISSING** | - | - | |
| Operation, Property | invariants | **MISSING** | **MISSING** | **MISSING** | **MISSING** | |
| Operation | body, flow control | hand edit, by design (card 89dfd44e949c) | | | | |
| Operation | invokes, callees, invokedBy, measures | *derived* | | | | |
| Parameter | name, type | (see Operation parameters) **MISSING** | | | | |
| Concept | name, members grouped | **MISSING** | **MISSING** | **MISSING** | **MISSING** | |
| Relationship | kind, target, cardinality | **MISSING** | **MISSING** | - | **MISSING** | |
| Invariant | text | **MISSING** | **MISSING** | **MISSING** | **MISSING** | |

## DDD (formats: md context map and domain model, dio, wb, py, ts; DDD's nodes are Clean Engineering's, so every row above also applies to a domain class)

| Node | Fact or relation | Add | Change | Move | Remove | Formats not written |
|---|---|---|---|---|---|---|
| Bounded context | name | - | bounded-context.rename | - | - | |
| Bounded context | description | - | bounded-context.edit_description | - | - | |
| Bounded context | the context itself, nested contexts | **MISSING** | - | **MISSING** | **MISSING** | |
| Bounded context | aggregates | bounded-context.new_aggregate | - | - | (aggregate.remove) | new_aggregate on a context named by its code: md not written |
| Bounded context | mappedTo (context mapping: local, remote, pattern) | **MISSING** | **MISSING** | - | **MISSING** | |
| Bounded context, Aggregate | dependencies | - | **MISSING** (Module's set_dependencies is not a tool on them) | - | - | |
| Aggregate | name, description | - | aggregate.rename, aggregate.edit_description | aggregate.move_before | aggregate.remove | |
| Aggregate | root (entityRoot) | - | **MISSING** | - | - | |
| Aggregate | participants (a first class in an empty aggregate) | **MISSING** (domain-class.new_class_after needs a sibling) | - | **MISSING** (class to another aggregate) | domain-class.remove | |
| Domain class | kind (entity, value object, repository, factory, service, specification) | - | domain-class.set_stereotypes | - | - | |
| Entity, root | associates, identity | **MISSING** | **MISSING** | - | **MISSING** | |
| Repository | accesses (its root) | - | **MISSING** | - | - | |
| Domain event | the event (a property) | domain-class.new_member | domain-class.rename_member | **MISSING** | domain-class.remove_member | |
| Domain class | members, bases, description, name | as Clean Engineering's class above (domain-class.*) | | | | |

## Stories (formats: md story map, thin slice and scenarios files; dio and wb of the story map and thin slice only, so epics, stories and increments; py and ts story tests)

| Node | Fact or relation | Add | Change | Move | Remove | Formats not written |
|---|---|---|---|---|---|---|
| Story map | name, description | - | story-map.rename, story-map.edit_description | - | - | |
| Story map | epics, increments | story-map.new_epic, story-map.new_increment | - | - | - | |
| Epic, sub-epic | name, description | - | epic.rename, epic.edit_description | - | - | |
| Epic, sub-epic | the node itself | epic.new_epic, epic.new_story | - | epic.move_before, epic.move_under | epic.remove | |
| Epic | estimate | - | **MISSING** | - | - | |
| Epic | story tests folder | - | - | epic.move_story_tests | - | |
| Epic | uses (modules) | *derived* | | | | |
| Story | name, description | - | story.rename, story.edit_description | - | - | |
| Story | kind (user, system, technical) | - | story.change_kind | - | - | |
| Story | actors | - | story.change_actor (one actor only; several: **MISSING**) | - | - | |
| Story | domain terms, evidence, notes, front matter | - | **MISSING** | - | - | |
| Story | the story itself | (epic.new_story) | - | story.move_before (before a sibling anywhere); to an empty sub-epic or last place: **MISSING** | story.remove | |
| Story | background (shared givens) | **MISSING** | **MISSING** | **MISSING** | **MISSING** | |
| Story | its story test file (path, tier files) | **MISSING** (create the file for a story with none) | - | (epic.move_story_tests, a whole epic only) | **MISSING** | |
| Story | shownOn (screens) | (screen.add_shown, UX) | | | | |
| Story | invokes | *derived* from its steps | | | | |
| Scenario | name, description | - | scenario.rename, scenario.edit_description | - | - | |
| Scenario | outline | - | scenario.make_outline; back to a plain scenario: **MISSING** | - | - | code |
| Scenario | the scenario itself | (story.new_scenario) | - | scenario.move_before; to a story with no scenarios: **MISSING** | scenario.remove | |
| Scenario | steps, examples | scenario.new_step, scenario.new_example | | | | |
| Scenario | background | **MISSING** | **MISSING** | - | **MISSING** | |
| Scenario | specifiedBy (BDD observation) | **MISSING** | - | - | **MISSING** | |
| Step | text, keyword, description | - | step.rename, step.edit_keyword, step.edit_description | - | - | edit_keyword: code |
| Step | And, But continuations | step.new_continuation | - | step.move_before | step.remove | |
| Step | actor | - | **MISSING** | - | - | |
| Step | names (domain term links in its text) | written in its text through step.rename; no tool links a term without retyping the step: **MISSING** | | | | |
| Step | observes (examples), invokes | *derived* | | | | |
| Step | pairedOn (UX interaction) | (screen/control.set_interaction_pair, UX) | | | | |
| Example | row values, name | (scenario.new_example) | example.edit_field, example.rename | example.move_before | example.remove | edit_field: code |
| Example | columns of the table | **MISSING** | **MISSING** | **MISSING** | **MISSING** | |
| Example | demonstrates, retrievedUsing, refersTo (links in the table) | **MISSING** | **MISSING** | - | **MISSING** | |
| Increment | name, description | (story-map.new_increment) | increment.rename, increment.edit_description | increment.move_before | increment.remove | |
| Increment | stories | increment.add_story | - | **MISSING** (order within the increment) | increment.remove_story | |
| Increment | retires | **MISSING** | - | - | **MISSING** | |

## UX (formats: json or md UX map, dio, wb, html prototype, ts views)

| Node | Fact or relation | Add | Change | Move | Remove | Formats not written |
|---|---|---|---|---|---|---|
| UX map | name | - | ux-map.rename | - | - | |
| UX map | scope, theme, theme tokens, prototype screen, production views | - | ux-map.edit_field | - | - | |
| UX map | position settings, story and object references | - | **MISSING** | - | - | |
| UX map | screens | ux-map.new_screen (last, or before another) | - | - | - | md when the map is json, json when it is md |
| UX map | transitions, content types, nav components, UX context | **MISSING** (no toolsets for these four kinds) | **MISSING** | **MISSING** | **MISSING** | |
| Screen | name, description | - | screen.rename, screen.edit_description | - | - | |
| Screen | slug, layout, image, prototype, view, state | - | screen.edit_field | - | - | html |
| Screen | inactive tabs, domain concepts, domainTerms, chromeOf | - | **MISSING** | - | - | |
| Screen | the screen itself | (ux-map.new_screen) | - | screen.move_before | screen.remove | html |
| Screen, Control | shows, showsScenarios, showsSteps | screen.link, control.link | screen.relink, control.relink | screen.move_shown_to | screen.unlink, control.unlink | the twin md or json, html |
| Screen, Control | steps served alone | - | relink_step_served_alone | - | remove_step(s)_served_alone | |
| Screen | regions | screen.new_region (last, or before another) | | | | |
| Region | name, area, view | - | region.rename, region.edit_field | region.move_before, region.move_under | region.remove | |
| Region | controls | region.new_control (last, or before another) | | | | |
| Control | name, control type, label, bound field, bound property | - | control.rename, control.edit_field | control.move_before, control.move_under | control.remove | |
| Control | states | - | **MISSING** | - | - | |
| Story demo control | set input, item value, item label | - | **MISSING** | - | - | |
| Interaction | the interaction | screen/control.new_interaction | - | **MISSING** | screen/control.remove_interaction | remove_interaction: dio, wb |
| Interaction | its When and Thens (step pair) | - | set_interaction_pair | - | - | dio, wb |
| Interaction | example states | - | set_interaction_example_states | - | - | dio, wb |
| Interaction | name, trigger, effect, destination, state | - | **MISSING** | - | - | |
| Transition, content type, nav component, UX context | every fact | **MISSING** | **MISSING** | **MISSING** | **MISSING** | |

## BDD (formats: py and ts specs, md realization)

| Node | Fact or relation | Add | Change | Move | Remove | Formats not written |
|---|---|---|---|---|---|---|
| Spec (file) | name | - | spec.rename | - | - | |
| Spec (file) | the spec file, its top describe | **MISSING** | - | **MISSING** (to another folder) | **MISSING** | |
| Describe | name | - | description.rename | - | - | |
| Describe | a sibling or nested describe | **MISSING** | - | description.move_before; under another describe: **MISSING** | description.remove | |
| Describe | contexts, observations | description.new_context, description.new_observation | | | | md realization |
| Describe | alignsWith (the class it describes) | **MISSING** | **MISSING** | - | **MISSING** | |
| Context (that, with) | name | - | context.rename | - | - | |
| Context | nested contexts, observations | context.new_context, context.new_observation | - | context.move_before; under another context: **MISSING** | context.remove | md realization |
| Context | its setup (before each) | hand edit, as a body | | | | |
| Observation (it) | name | - | observation.rename | observation.move_before; under another context: **MISSING** | observation.remove | |
| Observation | specifies (the scenario it makes executable) | **MISSING** | **MISSING** | - | **MISSING** | |
| Observation | demonstrates, invokes | *derived* from its body | | | | |
| Observation | body | hand edit, by design | | | | |

## Overlays and supplements

- **cdd_architecture, cdd_claude_mod, lern_domain_driven, oss_portal_domain_driven**: most of their node types
  (`ArchPractice`, `AccessRoute`, ...) are a practice's type by their schema's `is:`, such as a Clean Engineering class, a
  DDD aggregate, a story or a spec, so that practice's tools edit them, with the gaps above. `NodeToolCoverage` reads only
  the practices' own schemas, so it does not check what an overlay's schema adds: relations such as a client root's
  `calls`, an aggregate's `route` or an architecture practice's `reading`, and the types its schema says are no
  practice's type (`jsonStore`, `service`, `proxy`, `migration`). Whether each relation is read from the code, and so
  needs no tool, has not been checked one by one.
- **TDD**: reads tiers and coverage from Clean Engineering and Stories; it holds no node a person edits.

## What pass 2 added to pass 1

1. Stories' drawings (drawio, whiteboard) were listed as not written for a story's kind or actor, or an increment's
   stories, from `writes_edit_in` answering `not_yet`; the drawings were written all along (`StoryNode.drawn_in`), and
   since card c74e2b8bd3a3 `StoryNode.writes_edit_in` answers how they are (drawn again, renamed, removal, nothing). An outline, a step's keyword
   and an example's value are not written to the story test code. The drawings hold no scenario, step or example, so
   nothing is asked of them there (corrected 2026-12-14: pass 2 first listed those as drawings to write).
2. A UX map written in one of json and markdown never gets the other written; the html prototype is written by no tool;
   interaction edits are not drawn again.
3. A class or aggregate added beside one named by its code (`new_class_after`, `new_aggregate`) is not written to the model
   document (markdown), so the card a person reads misses it.
4. A BDD context or observation added is not written to the realization markdown.
5. `SectionNode.set_dependencies` hides `Module.set_dependencies` from DDD's bounded contexts and aggregates, so neither has
   that tool.
6. Every `move_before` moves only before a sibling that exists: no node can be moved into an empty parent or to the last
   place, except an epic (`move_under`), a region and a control.

## Building the missing operations

Generic first, the way UX's `edit_field` already works (a kind lists its `editable_fields`; one tool edits any of them
through the format's adapter), so one operation per kind covers every fact the schema names:

1. A coverage spec that fails for every schema fact and relation with no tool and no *derived* mark: the table above,
   checked by code (`node-tools-cover-the-schema` in the CDD architecture pattern).
   Done (dabd9f44e).
2. Done (3e8105552), with one add of a child, each tool made from what a kind declares. On the base node: `edit_field(field, text)` driven by the schema's facts, `move_under(parent, before="")` for every
   kind, and `link(relation, target)` / `unlink(relation, target)` for relations.
3. Per practice, the kinds and formats above wired to those operations, one card each.
