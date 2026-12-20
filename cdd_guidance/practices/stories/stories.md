## Overview

Map stakeholder and system interactions as behaviours that deliver a solution. Every later fidelity builds on these behaviours, so the story map must describe operations that named actors perform and results they can observe.

---

## Guidance

**Think hierarchically.** Use **Epics** for business capabilities or end-to-end outcomes, **Sub-Epics** for outcomes within an Epic, and **Stories** for discrete user or system interactions with observable results. Decompose Stories into **Scenarios**, then express each Scenario as **Given**, **When**, and **Then** steps. The hierarchy lets a reader move from the business outcome to the behaviour that implements it without losing traceability.

**Write action-oriented interactions.** At every level, name the actor, action, and subject when the format includes actor metadata; name nodes with a base-form verb and a noun. `Manage Customer Orders` says what the Epic achieves, while `Orders` does not. Size each node by its layer: an epic or sub-epic that holds sub-epics groups {{child_band.holding_sub_epics}} of them, a sub-epic holds {{child_band.sub_epic}} stories, and an epic that holds only stories holds {{child_band.flat_epic}}, because shallow chains and crowded nodes both hide the shape of the work. A story holds at most {{story.most_scenarios}} code scenarios; more than {{story.most_scenarios}} and the story is huge. A story with none is waiting for its scenarios, which is fine.

---

## Shared rules

```yaml
alwaysApply: false
globs: "**/*story-map*,**/*_story.test.*,**/*story_test*,**/*story-test*,**/*-sketch.md"
```

Whenever you define or change user interactions and resulting system behavior, at any level of detail. Follow these rules.

- **`vocabulary-traces-to-domain-source`** - Use terms from the domain language and model when they exist, because one shared definition keeps Stories, examples, and code consistent.
- **`read-all-source-context-in-full`** - Before fixing the hierarchy or asking a question about an interaction between systems, read every referenced source that informs the decision, including the owning segment, module context, session records, related Story context, build order, code, recorded observations, and relevant run logs. Name the source and location that supports each important interaction, because titles and search results do not explain behaviour.
- **`do-not-invent-requirements`** - Write only features and behaviour described by a source or explicitly requested by the user. Add a system-to-system interaction only when a named caller invokes it or a source requires it, because an assumed interaction becomes unrequested architecture, Scenarios, and tests. Asking how a described behaviour acts at its edges is required, and is not invention: ask each edge question of the behaviour and take the answer from the source, the running product, or the person, because a behaviour whose edges nobody asked about is specified only for the case its author had in mind.

---

## Fidelities

### story_map

```yaml
current: markdown
stage: discovery
default_master: diagram
outputs:
  markdown: ".context/story-map.md"
  drawio: ".context/story-map.drawio"
  claude_artifact: ".context/story-map.whiteboard"
  thin_slice: [".context/thin-slice.md", ".context/thin-slice.drawio", ".context/thin-slice.whiteboard"]
example: "_examples/manage-customer-orders/md/story-map.md"
```

#### Overview

Scope the solution using a hierarchy of business goals, user interactions, and system behaviors.  
*a simple graph is easier to change, compare, and reorganize. Humans catch AI Order-of-Magnitude sizing errors.*

#### Scope

Ask these before writing anything at this fidelity, then say back in plain English what you understood and wait for the person's yes, because work started without its context is work thrown away.

- Ask what the work is trying to accomplish, and for whom: the outcome in a sentence, so every story can be checked against it.
- Ask where the scope starts and stops: the part of the product it covers, and what is left out.
- Ask how the flow runs from the first thing someone does to the outcome, so the epics follow the order people work in.
- Ask whose point of view the map is told from: the person, a system, or both, since the vantage point decides which stories are user stories and which are system stories.
- Ask what is new and what already exists on the story map, so existing epics and stories are extended rather than written twice.
- Ask which areas of the map the work changes or depends on, so those areas are read before anything is written.
- Read the existing map and the code before asking, and propose the answers you can see there (what exists, which areas the work changes, which stories it would retire) for the person to confirm, so the questions are about what only the person knows.

#### Sketch

Ask who is trying to reach this outcome, what they need in front of them before they act, what a successful result looks like for them, and what stops them. Ask how that differs for each person who touches the outcome. Write the epic, the people, and the stories from those answers. Do not ask the user to choose one story or a story per system. Decide each epic's shape from those answers: give it sub-epics when its stories fall into separate outcomes, such as placing, tracking, and cancelling an order, and keep it flat when they are one outcome. The sketch fixes the shape generate fills, so a shape decided here by habit is the shape the map keeps.

#### Guidance

**Name the layers.** Actors are people or systems (`Customer`, `Support Agent`, `Order Service`). Epics name an end-to-end outcome (`Manage Customer Orders`). Sub-Epics name one outcome inside an Epic (`Place Customer Order`). Stories name one observable interaction that can be tested on its own (`Submit Order`).

**Decompose through interactions.** Cover the business capability with Epics, then ground each Epic in Stories that demonstrate real behaviour. Find the **walking skeleton**, the smallest end-to-end path that works and delivers value, and validate it before adding later increments. Split increments by actor, data, workflow, channel, interface, non-functional requirement, or business rule when that creates a demonstrable step.

**Map the complete outcome.** Include the primary path, supporting actors, system interactions, reversals, and recovery behaviour needed to achieve the outcome. Administrators, support staff, partner onboarding, cancellations, refunds, escalations, and failures belong on the map when sources require them, because a forward path alone does not describe the working product. A sub-epic's stories include the edge and error cases that are stories in their own right, such as a refund, a retry after a failure, or a refusal that starts its own flow; the nine conditions in the scenarios Guidance are the prompt for finding them, and a smaller case is a Scenario of the story it belongs to (`edge-and-error-cases-have-scenarios`).

**Take the map's shape from the sources.** Decide for each epic on its own whether its stories fall into separate outcomes, and give it sub-epics when they do; a map where most epics hold two to five sub-epics of a few stories each is normal when the sources describe that many outcomes. Every map has its own shape, so do not copy the structure of an example, a template, another session's map, or a test fixture: examples show notation, naming, and depth, and their epic count and nesting belong to their own domain. When you generate a map again, read the story-map.md already there as a draft to check against the sources, not as the frame to fill: regroup its stories where the sources describe other outcomes, because keeping the old epics by default repeats every shaping mistake the first pass made.

**Treat a system hop as a boundary interaction.** A hop is an observable request and response across a named system boundary, not every internal function call. Keep internal fan-out within the boundary Story unless another system exposes its own observable interaction. Give an intermediary its own Story when it validates, decides, or translates; keep simple forwarding or display as an outcome on the caller's Story.

**Change an existing system on its own spine.** When the work changes a system the map already describes, keep the existing epics, sub-epics, and stories as the spine and write the change into it, because the person reads a change against what is there today. Put each new story under the existing sub-epic whose behaviour it changes, and add a new epic or sub-epic only for an outcome no existing one holds. Write the change as its own increment in the thin slice, listing the new stories under **Stories in this increment:**. When the change replaces existing behaviour, or refactors a large part of it, retire the old story rather than keeping it beside its replacement: name it under **Stories this increment retires:** in the same increment, and read the code to decide which stories go, since the code shows which behaviours the new ones replace. Every drawn thin slice puts the increment's lane directly under the stories it changes and colours the retired stories, so the change shows on the spine without anyone asking. Render the thin slice to the board the person already looks at after every change.

**Play the map in Claude Design.** For a stakeholder session, render the map as the UX practice's Claude Design story canvas: one story-map artboard laid out like the drawio, one screen thumbnail per story, and a story explorer that runs each story's screen on its scenarios' fixtures. The canvas shows the stories on their screens, so the UX practice draws it; follow `practices/ux/model/claude_design/story_canvas.md`.

#### Scaffold

**When scaffolding only** (`/partition` or a names only first cut), follow this subsection. Write only verb-noun Epic, Sub-Epic, and Story names. Carry the actor on every Story — `{Actor} --> {Verb Noun}` — because the actor is part of the Story's name at every depth. Read the source material in full, split distinct mechanics, and apply `verb-noun-format`, `branch-on-mechanical-uniqueness`, and `do-not-invent-requirements`. When the work changes an existing map, scaffold its stories under the existing sub-epics they change, as **Change an existing system on its own spine** says, never as a separate tree beside the map. Do not write Scenarios, increments, or explanatory prose. Do not read or apply the Rules below. **Stop reading this skill when scaffolding.**

#### Rules

```yaml
alwaysApply: false
globs: "**/*story-map*,**/*-sketch.md"
```

Whenever you create, alter, or delete epics, sub-epics, or stories on the map, or change scenarios or acceptance work that forces a map change. Follow these rules.

If this change will not stay here, follow `practices/stories.mdc`.

- **`verb-noun-format`** - Name every Epic, Sub-Epic, and Story with a base-form verb and noun. Epics and Sub-Epics name goals rather than an actor's activity or a supporting system call, because grammar alone does not preserve the right level of abstraction. A generic verb (handle, process, manage, perform, do, execute, run) is not wrong in itself: the graph passes it here, lists a Story that opens with one as a candidate under `story-name-captures-system-mechanic`, and the judgment decides it from its context. It passes when its noun and its place on the map make the action plain, such as an Epic *Manage Tickets* gathering the ticket stories below it; it fails when it hides which mechanic the node performs, such as a Story *Handle Ticket* standing for deleting one. {{decided.verb_noun_format}}
- **`story-name-captures-system-mechanic`** - At Story level, use a verb that names the operation and a noun that names the record or concept it acts on. Replace vague names such as `Handle Request`, `Process Data`, or `Manage Record`, because they hide what the system does. {{decided.story_name_captures_system_mechanic}}
- **`child-count-fits-layer`** - Size an epic or sub-epic by the layer it is: one that holds sub-epics groups {{child_band.holding_sub_epics}} children, a sub-epic that holds only stories holds {{child_band.sub_epic}}, and a top epic that holds only stories holds {{child_band.flat_epic}}. Restructure outside the band: split a crowded node, and move an epic of two or three stories under the neighbouring epic whose outcome it serves rather than padding it, because readers cannot reason easily about shallow chains or crowded nodes, and a band that only counts stories pushes every map toward flat epics. Do not apply this band to the scenarios under a story. {{decided.child_count_fits_layer}}
- **`story-scenarios-at-most-seven`** - A story holds at most {{story.most_scenarios}} code scenarios. More than {{story.most_scenarios}} and the story is huge — split it, because one story should be one interaction a reader can test in a few examples. A story with no scenarios passes: its scenarios are simply not written yet. {{decided.story_scenarios_at_most_seven}}
- **`branch-on-mechanical-uniqueness`** - Create separate Stories for distinct mechanics and use Scenarios or examples when several source entries share one mechanic, because one Story per source entry duplicates behaviour while one Story for different mechanics hides work. {{decided.branch_on_mechanical_uniqueness}}
- **`right-size-story-nodes`** - Put one observable interaction at one system boundary in each Story. Keep the caller's request, response, and translation together; give the callee its own boundary Story; keep display-only and forwarding-only work as outcomes, because splitting every internal call or interface step obscures the interaction being tested. {{decided.right_size_story_nodes}}
- **`behaviours-not-build-tasks`** - Write each Story as a behaviour of the product: what an actor does with it and what it does in return. Keep the work of getting that behaviour to exist, such as building, defining, designing, setting up, migrating or validating it, in plans and tasks, because a story about making the thing has no Given, When and Then of its own and tells nobody what the product does. How often the behaviour happens does not matter: one that happens once is as much a behaviour as one that happens every day. A judge reads the story's name and description for this; no name pattern decides it.
- **`kebab-case-paths`** - Name every epic, sub-epic, and story folder in lowercase kebab-case (`onboard-a-customer/`) and every story file in lowercase (`create_customer_story.test.ts`, `create-customer.story.shared.ts`), never CamelCase (`HandleRequest_story.test.ts`), because the folders mirror the story map and a reader finds a story's file from its name only when one case holds everywhere. {{decided.kebab_case_paths}}
- **`story-map-links-to-markdown`** - Link every Epic, Sub-Epic, and Story on the map to its entry in `story-map.md`, and link a Story to its own markdown file when one exists. Anchor an entry link at the node's heading (`story-map.md#e-get-sim`); in drawio, put the link on the cell's `link`. Never indent a heading: write each at column 0 and let the `#` count carry the depth. Write plain text when the target file does not exist, because a reader should move from a map node to the behaviour it names without searching, and a link to a missing file misleads.

---

### scenarios

```yaml
current: markdown
stage: specification
default_master: markdown
outputs:
  python:
    - "story_tests/{epic}/{sub-epic}/{story}/{story_snake}_story.test.py"
    - "story_tests/{epic}/{story}/{story_snake}_story.test.py"
  typescript:
    - "story_tests/{epic}/{sub-epic}/{story}/{story_snake}_story.test.ts"
    - "story_tests/{epic}/{story}/{story_snake}_story.test.ts"
    - "story_tests/**/story-test.ts"
  javascript:
    - "story_tests/{epic}/{sub-epic}/{story}/{story_snake}_story.test.js"
    - "story_tests/{epic}/{story}/{story_snake}_story.test.js"
    - "story_tests/**/story-test.js"
  markdown:
    - "story_tests/{epic}/{sub-epic}/{story_snake}_story.test.md"
    - "story_tests/{epic}/{epic_snake}_story.test.md"
  realization: ".context/{scope}-scenario-realization.md"
example: "_examples/telco-website/onboard-a-customer"
```

#### Overview

Define system behavior by taking concrete examples through scenarios; include preconditions, triggers, and outcomes.  
*testable specifications ensure both humans are aligned on exactly what to build and limits AI hallucination*

#### Scope

Ask these before writing anything at this fidelity, then say back in plain English what you understood and wait for the person's yes, because work started without its context is work thrown away.

- Ask which stories the scenarios are for and what each story is meant to prove.
- Ask what already exists: scenarios, story tests or examples for these stories, so they are extended rather than written again.
- Ask whose point of view the steps are told from, and which system boundary the story crosses.
- Ask which other stories or areas share these steps or examples.

#### Sketch

Ask what is already true, what the person or system does, what someone else can see afterward, and which situations change that result. Write the scenarios from those answers.

#### Guidance

**Create testable specifications.** Use **Given** for state the system already has, **When** for the operation under test, and **Then** for results a person or another system can observe. Use **And** to continue the current kind of step. Use **But** for a missing record or an action not taken. Start a new **When** only when a new interaction begins, because each outcome must trace to the operation that produced it.

**Start with the main flow, then inspect every variation.** Cover the successful path first, then validation, field-level errors, cross-field rules, operation gating, service failures, reversals, and recovery that the sources or running product contain. Use separate Scenarios when the flow changes and a Scenario Outline when the same flow applies to many data combinations. Every example of an outline runs every step of the outline, so fill each placeholder in every example; a case that would leave a placeholder empty, such as an item that is not shown at all, runs a different flow and is a Scenario of its own.

**Write the edge and error cases as scenarios.** A source describes the case its author had in mind and is usually silent about what happens around it, so a story's scenarios cover its edge and error cases beside its main flow, each as an ordinary Scenario. Use the nine conditions below as a prompt for which Scenarios to write: ask each of the story, and write a Scenario for every one that applies. They are a prompt, not a checklist to record: a condition that does not apply is simply not written, and no table, list, or note of the conditions is kept in the scenarios file or anywhere beside it. Where a condition plainly applies and neither the source nor the running product says what should happen, ask the person in the chat and write the Scenario from the answer. Where a case is big enough to be a story of its own, such as a refund or a recovery after a failure, it is a Story under the sub-epic on the map. The conditions fit any product; each shows examples from two domains.

- **Missing or empty input.** A value the action needs is not given, or is given blank: a bank transfer sent with no amount; a booking made with no date.
- **Malformed input, or input at or past a limit.** A value has the wrong form, or sits at or beyond the smallest or largest the action accepts: a shop order for zero items, or for more than the stock holds; a thermostat set above its highest temperature.
- **Duplicate.** The thing being created or added already exists: opening a bank account with an email address another account holds; adding a discount code the basket already carries.
- **Repeated action.** The same actor does the same action a second time: pressing Pay twice in a shop; cancelling a booking that is already cancelled.
- **Two actors at once.** Two people or systems act on the same thing at the same moment: two guests booking the last room; two withdrawals drawn on one bank balance.
- **Interrupted action.** The action stops partway, and the next attempt finds what it left: power lost while a device installs an update; a shop's connection dropping between payment and confirmation.
- **Dependency absent, unavailable, slow, or wrong.** Something the action relies on is not there, does not answer, answers late, or answers with something unusable: a bank's fraud check timing out; a device's sensor returning no reading.
- **Changed or gone since last seen.** The thing acted on was changed or removed after the actor last saw it: a price changing while the item sits in the basket; a flight cancelled while the traveller chooses a seat.
- **Actor not allowed.** The actor has no right to do this, or to do it to this thing: a bank teller approving a loan above their limit; a guest user changing a device's owner settings.

**Use concrete examples.** Provide an example for every domain concept the scenario mentions. Put real domain values in Examples so domain experts and developers can agree on the expected result. Relate examples through domain keys when the model relates them. When a cell of one examples table names an example of another table, such as a cart whose family discount is the family discount tier *from three subscriptions*, write that example's name as a link to its path on the knowledge graph, underlined, as a step links the example it observes (`++[from three subscriptions](#choose-lines/apply-family-discount/from-three-subscriptions)++`): a reader reaches that example's own values in one step, and the graph and the story explorer follow the link, never the words. Every example field must change an input, rule, or expected result, because unused data makes the behaviour harder to see.

**Write each examples table as the examples of one class, each row giving why it is there.** The knowledge graph reads a table as the examples of the one class its heading links to the domain model: the class the heading over the table links, else the class its first column's header links; a link in any other column's header names what that column holds, and makes no row an example of that class. Name each example in an `example` column, and say in a `rationale` column what case it is there to show (*A plan with a recurring discount*): the story explorer labels the row by its rationale, or by its name when it gives none, so a reader sees why each example exists before reading its values. Write no column saying which scenarios an example validates: a step that links the example by its path (`++[plan atlas](#choose-lines/display-plans/plan-atlas)++`) joins it to that step's scenario, and an outline's own rows are runs of that outline, so the explorer shows each example under the scenarios that use it and opens them from its label. Hold the tables in a story's `### Examples` section or an outline's Examples table in the scenarios file, where the graph reads them and gives each row a path; a separate examples file is read into no example. An outline whose table's first column is `example` holds its own runs, an example of no class, whatever classes its steps link; to make its rows the examples of a class, put the class's linked column first.

```markdown
### Examples

#### [plan](../../../src/.context/domain-model.md#plan-aggregate-root-entity)

| example | rationale | monthly price | recurring discount |
| --- | --- | --- | --- |
| plan atlas | A plan with a recurring discount | 30 | 5 |
| plan ace | A plan at its full price | 25 | none |
```

**Use the correct evidence mode.** For brownfield capture, inspect the running product when it exists and reconcile the Story Map and Scenarios with observed behaviour before finalizing them. For greenfield specification, agreed Scenarios define intended behaviour before production code exists.

**Read carried-over behaviour from the code.** When a story moves behaviour the product already has into a new place, such as one panel doing what several windows did, read the code and the running product that do it today and write what they do as the scenario, and ask the person only about what is new to the story. The person has already decided what the product does today, so asking them again costs a reply for an answer the code holds, and a guess invents behaviour the product does not have.

#### Scaffold

**When scaffolding only** (`/partition` or a names-only first cut, not full generation at this fidelity), follow this subsection. Do not use the Guidance or Rules below.

Rough scenario index for a **partition** pass or first cut — the story map's epics and stories, each story with the names of its scenarios (`{Actor} {does something} {and sees a result}`) and the actor it serves. No Given/When/Then steps, no examples, no backgrounds yet: a scenario name says which case the source describes, and the steps are written when the scenarios are generated.

#### Rules

```yaml
alwaysApply: false
globs: "**/*_story.test.*,**/*story_test*,**/*story-test*,**/*-sketch.md"
```

Whenever you write or change Given/When/Then scenarios, or change acceptance tests or production code that those scenarios support. Follow these rules.

If this change will not stay here, follow `practices/stories/stories-story-map.mdc`.

- **`gwt-steps-trace-to-domain-operations`** - Map every Given, When, and Then to a named domain operation or property. Express continuation as an operation on the aggregate that receives control, because routes, waits, and framework calls do not describe domain behaviour. {{decided.gwt_steps_trace_to_domain_operations}}
- **`behavioral-and-system-observable-outcomes`** - Write each Then as a result a person or another system can observe, such as changed information, a returned response, or a changed interface state. Keep internal flags and function-local state out of Then, because they do not prove delivered behaviour. {{decided.behavioral_and_system_observable_outcomes}}
- **`explore-full-interaction-surface`** - Before finalizing Scenarios and again before generating acceptance tests, inspect every distinct visible behaviour required by the source or running product. Add Scenarios for distinct mechanics, because a happy path cannot protect validation and failure behaviour.
- **`edge-and-error-cases-have-scenarios`** - Give every Story the Scenarios that cover its edge and error cases, written as ordinary Scenarios beside its main flow, and give a sub-epic a Story for each edge or error case big enough to be a story of its own. Use the nine conditions in this fidelity's Guidance as a prompt for which to write, and write nothing for a condition that does not apply. Where a case plainly applies and the source and the running product are silent on what should happen, ask the person in the chat and write the Scenario from the answer. Keep no table, list, or note of the conditions beside the Scenarios, because a case is covered only when a Scenario says what the system does, and a record kept beside the Scenarios is a second thing to maintain that tests nothing.
- **`examples-trace-domain-model`** - Provide an example for every domain concept the scenario mentions. Use that concept's own terms and the values the source gives, because a step that names a concept without an example leaves the behaviour unagreed. {{decided.examples_trace_domain_model}}
- **`example-cells-link-the-examples-they-name`** - Where a cell of an examples table names an example of another table, an example of another class or of the same one, write that example's name as a link to its path on the knowledge graph, underlined: the path of the story or Scenario Outline whose Examples table holds its row, then its own name (`++[from three subscriptions](#choose-lines/apply-family-discount/from-three-subscriptions)++`). Keep the column's heading as the name of the part the cell fills (*family discount*), and link the heading to the model only when the whole line of the table is an example of that class. Hold the example being named in a story's or a Scenario Outline's table, so it has a path to link to. An underlined name with no link (`++from three subscriptions++`) and a link to the model's heading both leave the reader and the graph unable to tell which example is meant, so the story explorer cannot show the two examples together and a change to one leaves the other stale.
- **`reconcile-live-immediately`** - In brownfield work, update the map and Scenario in the same increment when the running product contradicts the current description. Mark intended changes separately, because observed and desired behaviour are different evidence.
- **`flagged-writes-intended-gwt`** - When available evidence cannot exercise required behaviour, write the intended Given, When, and Then and state what evidence is missing, because an evidence gap must not erase the requirement or turn an expectation into an observed fact. {{decided.flagged_writes_intended_gwt}}
- **`main-flow-first`** - Put the main flow first, then its variations. Each Then states what a person or another system observes, never which story or screen comes next: the story map already orders the stories, and a step that only names the next one asserts nothing the product does.
- **`scenarios-name-a-story-on-the-map`** - Head each story's scenarios with the name the story has on the story map, and add a story to the map before writing its scenarios. A scenarios file that names a story the map does not hold is read with its scenarios under no epic and reported, because scenarios the map cannot place are otherwise left out of every check without a word. {{decided.scenarios_name_a_story_on_the_map}}
- **`given-only-what-the-system-checks`** - Describe the activity and state that the system actually uses for this behaviour, including state left by a prior Story. Omit off-system history, orphan data, screen names used as state, and fields the decision never reads, because irrelevant setup hides the real preconditions.
- **`given-names-complex-state-root-first`** - Begin complex Given state with the aggregate root, then describe its owned parts in their current state, because an owned entity does not have independent context outside its aggregate. {{decided.given_names_complex_state_root_first}}
- **`but-marks-missing-state`** - Use But for a record that is absent or an action the actor did not take; use And for consequences of that absence and name gated operations as enabled or disabled, because But should identify the missing condition rather than its effects. {{decided.but_marks_missing_state}}
- **`when-holds-the-operation`** - Put the operation under test in When and, in Then, assert only results it has already produced. For downstream system Stories, describe the request arriving at that system instead of replaying the original user action. Specify enablement and activation as separate behaviours when both are observable, because triggers inside assertions and combined operations hide which action caused the result. {{decided.when_holds_the_operation}}
- **`when-names-intent-not-interface-gesture`** - Name the actor's domain intent and subject rather than the button or gesture used to express it. Keep click and tap details in UX artifacts unless the physical interaction is required behaviour, because controls can change while intent remains stable. {{decided.when_names_intent_not_interface_gesture}}
- **`expressive-system-interactions`** - Describe each system's When and Then in that system's vocabulary. A caller's Then names the result it receives; a translating intermediary names the incoming caller concept and the returned caller-facing result, because "calls the service" does not explain the work performed.
- **`and-chaining`** - Start each state, interaction, and result block with Given, When, and Then, then continue later steps of the same kind with And. Keep Given conditions in root-first order, start a new When for a new interaction, and keep one interaction's observable results in one Then/And block. Use Background only when more than one Scenario shares the state, because repeated keywords hide which conditions, actions, and results belong together. {{decided.and_chaining}}
- **`outline-holds-examples-of-the-same-steps`** - Use a Scenario Outline when two or more examples run through the same steps, whatever their number: each example is one run of the outline's steps, written as an example of its Examples table, never as a scenario or a step of its own. Write a case that changes the flow as a Scenario of its own, write a single run as a Scenario, and keep only example fields that affect behaviour, because examples should show variation rather than conceal structure. A block of steps under a heading of its own inside a scenario, such as `##### Example:`, is not an example: the scenarios file reads its steps as more steps of the scenario, so they start again at a Given, which `scenarios-shape` reports. {{decided.outline_holds_examples_of_the_same_steps}}
- **`outline-examples-fill-every-placeholder`** - Give every example of a Scenario Outline a value in its Examples table for each placeholder the outline's steps name, and put a placeholder inside a step's own words (`*Then* the catalog shows {plan} {position}`) rather than standing for a whole step (`*And* {nudge}`). Write a case that needs other steps, or fewer, as a Scenario of its own: a plan that is not sellable and is not displayed gets *Scenario: A plan that is not sellable is not displayed*, not an example whose other columns are blank. An example that leaves a placeholder empty makes its step an empty line, which a reader, a test, and the story explorer all show as a step that says nothing, and it hides that the case runs a different flow. {{decided.outline_examples_fill_every_placeholder}}
- **`plain-english-gwt-steps`** - Write each step as a readable sentence with a named actor and observable behaviour. Use the plain-English example name rather than a code identifier, because test reports must make sense without source code. {{decided.plain_english_gwt_steps}}
- **`seed-prior-story-as-given`** - Seed a later Story from examples produced by prior Stories instead of replaying their When steps. Reuse fixtures from the owning domain concept and keep the boundary under test real, because each Story must run independently while proving its own behaviour.
- **`domain-terms-link-to-model`** - Link each domain term in Given, When, and Then text and in example tables to its definition in the domain model markdown, `domain-model.md` (DDD) or `class-model.md` (Clean Engineering), anchored at the class or term heading (`domain-model.md#sim-aggregate-root-entity`). A step that leads to its definition keeps the Scenario and the model on one meaning. Where no model is written yet, write the term without a link, or link it to the heading the model will give it: the knowledge graph records an edge from the step to the class only when the link reaches a class it read, and reports nothing for a link that reaches none, because Scenarios are often written before the model they will join. {{decided.domain_terms_link_to_model}}
- **`then-observes-an-example`** - Where a domain model or a class model is written for the Story's area of the map, name in each Then, or in a Given of its Scenario or of its Story's Background, the example whose outcome the Then observes. Link the example explicitly: in markdown, write its name as a link to the example's path on the knowledge graph, the path of the story or Scenario Outline whose Examples table holds its row followed by its own name, straight after the domain term the step links to the model (`the [Order](../.context/domain-model.md#order-entity) [paid order](#fulfil-order/pack-orders/pack-order/paid-order)`); in code, read the example's identifier in the step's body, imported from the examples module (`orders.create(paid_order())`). The graph follows only those links to the example, so words that spell an example's name, after a term's link or anywhere else, observe nothing. A Story's area is the Stories directly under its sub-epic or epic, with their Scenarios, steps, and examples. A model is written for the area when the knowledge graph joins one of those steps or examples to a class of the domain model (DDD) or the class model (Clean Engineering): a linked domain term leads to a class heading the graph read, a step calls an operation of a class, or an example is built as a class. Where no model is written for the area, a Then needs no example and an example needs no class, because an outcome with no example cannot be checked against the model, while asking for a model nobody has written stops Scenarios from being written first. {{decided.then_observes_an_example}}
- **`step-says-more-than-an-example-name`** - Say in domain words what a step's subject holds or is, such as *Given* the ++cart++ holds ++one line set up for Me++, never only that it is or has an example (*Given* the ++cart++ is ++Me on the checklist++), because a step whose whole predicate is an example's name tells the reader nothing they can follow without opening the example. {{decided.step_says_more_than_an_example_name}}
- **`scenarios-differ-in-when-or-outcome`** - Give each scenario of a story its own When or its own outcome. Two scenarios that run the same When, by its words or by the first operation its realization calls, and check mostly the same Thens are one behaviour written twice: merge them into one scenario, because a reader and a test runner cannot tell which of the two the story means, and a change made to one leaves the other stale. {{decided.scenarios_differ_in_when_or_outcome}}
- **`repositories-called-only-by-the-flow`** - In a realization, call each repository from the flow, as a statement of its own at the top of the block: load the aggregate, call the domain operation, store the aggregate back. Never write a repository call under a domain operation, its own repository or another aggregate's; hand the operation the aggregate root the flow loaded instead, because a domain object that loads or stores aggregates hides the storage its behaviour depends on and cannot be tested without it. {{decided.repositories_called_only_by_the_flow}}
- **`person-stories-show-the-person-acting`** - In a story whose actor is a person, give every scenario a When in which that person acts. Merge a scenario whose Whens name only the system looking something up into a scenario the person acts in, or move it to a system story, because the design canvas shows each scenario of a person's story as what the person does on a screen, and a lookup alone gives the screen nothing to show. {{decided.person_stories_show_the_person_acting}}

#### Scenario realizations (default on)

After the Given/When/Then text is agreed, **produce scenario realizations by default** unless the user says **no realizations** (or an equivalent opt-out). A realization shows, as code-like statements, what the code does for a group of steps: each **Given** group, a Background's Givens among them, is followed by one ` ```realization ` block that sets up the state those Givens describe, and each **When** group by one block that runs the operation under test. A pure state **Then** has no block. Writing the setup as statements, rather than describing it, lets the graph link each Given to the repository and aggregate operations that build its state, so a reader sees which operations a scenario depends on before any test exists.

**Write each block as statements, not prose.** A block is the flow the step runs: one statement per line, in the order the code runs them, at sketch fidelity (no bodies, no framework plumbing).

- **Name each object once with a variable and use the variable afterwards**: `cart = new Cart(customerProfile)`, `plan = PlanRepository.loadByName(Atlas)`, `line = cart.addLine(plan)`, `CartRepository.update(cart)`. A reader follows one object from statement to statement instead of guessing which cart a later call means.
- **Spell out constructors and factories with the parameters the code's constructor takes** (`new Cart(customerProfile)`, `Subscription.start(plan, customer.customerId)`), because those parameters are the object's dependencies, and a constructor written without them hides what the object needs.
- **Only the flow calls repositories, each as a statement of its own at the top of the block.** The flow loads an aggregate, calls the domain operation, and stores the aggregate back. A domain object never calls a repository, its own or another aggregate's: one aggregate holds another by its id and is handed that aggregate's root by the flow (`cart.addLine(plan)`, with `plan` loaded above). A repository call written under a domain operation is reported by `repositories-called-only-by-the-flow`.
- **Indent under a statement only what a domain operation calls in turn**, with `->` (`-> Price.withAmount(amount)`). Use `<- ` only for a returned value the next statements use, never for a sentence about state: write `line = cart.addLine(plan)`, not `<- an empty cart: no lines` or `<- nothing stored`. A Given that sets up nothing has no block.
- **Put a `// <the Given line's words>` comment before the statements of each Given line**, so a reader can tell which statements build which Given when one block serves a Given and its Ands.
- **Name the repository or aggregate operation the seed reaches** (`CartRepository.create(cart)`), never a test helper (`seedPlanCatalog`), because a helper's name tells the graph and the reader nothing about what the code does.

```realization
// the Customer has an empty Cart
cart = new Cart(customerProfile)
CartRepository.create(cart)
// the Catalog sells Plan Atlas
plan = new Plan(Atlas.name, Atlas.monthlyPrice)
PlanRepository.create(plan)
```

```realization
cart = CartRepository.load(cartId)
plan = PlanRepository.loadByName(Atlas)
line = cart.addLine(plan)
  -> plan.priceFor(customerProfile)
CartRepository.update(cart)
```

**Procedure:** Follow `@practices/stories/story-realizations` (scope, walk production code, strip helpers, external systems at the boundary). Attach each block to its step group in the scenario artifact:

- **Markdown:** a ` ```realization ` fenced block immediately after the last line of the **Given** group (a Background's Givens included) or the **When** group it realizes, its And and But lines included (`templates/md/scenarios.md`).
- **Code channels:** the same statements as comments at the top of the matching `given` / `when` step in story tests, which the stories model reads back as the step's realization (`practices/stories/model`).
- **A separate scenario realizations document** (`templates/md/scenario-realizations.md`): link each `### Scenario:` heading to the scenario it realizes, by the scenarios file and the anchor of the scenario's heading there (`[Pack a paid order](../story_tests/fulfil-order/pack-orders/pack_order_story.test.md#scenario-pack-a-paid-order)`), because the graph places the document with that scenario only through the link; a heading that only writes the scenario's name is joined to nothing.

The graph reads a Given's block as it reads a When's: each operation a statement calls is matched, through the step's domain-term links, to that operation in the domain model or class model, and the step `invokes` it (`code-steps-invoke-code`, `gwt-steps-trace-to-domain-operations`).

Place one `{scope-kebab-case}-scenario-realization.md` per scope when the user wants a consolidated document; otherwise keep realizations inline in the scenario file. Realizations are specification evidence — they do not replace executable acceptance tests.

A scenario realization is not the BDD realization. The scenario realization follows the story map: each Scenario's Given/When/Then, with the statements under each Given and When group. The BDD realization (`@bdd` `#realization`, `{scope}-bdd-realization.md`) follows the spec files: each `it should`, with the call graph its test runs. The two use the same `->` / `<-` notation and name the same operations, so they live in separate files, because a reader has to know whether a graph realizes a Scenario or an observation.

---

### acceptance_tests

```yaml
current: code
stage: implementation
default_master: code
clean_engineering: code
outputs:
  python:
    - "story_tests/{epic}/{sub-epic}/{story}/{story_snake}_story.test.py"
    - "story_tests/{epic}/{story}/{story_snake}_story.test.py"
    - "{module}/{concept}_examples.py"
    - "story_tests/**/story_test.py"
    # Read only, never written for a new story: the shared, domain and server tier files some sub-epics and epics
    # still hold. They stay declared so the graph and the file lists keep reading their scenarios until each is moved
    # into one story test per story; a file no fidelity declares is read by no practice.
    - "story_tests/{epic}/{sub-epic}/{sub_epic_slug}.story.shared.py"
    - "story_tests/{epic}/{sub-epic}/{sub_epic_slug}.story.domain.spec.py"
    - "story_tests/{epic}/{sub-epic}/{sub_epic_slug}.story.server.spec.py"
    - "story_tests/{epic}/{epic_slug}.story.shared.py"
    - "story_tests/{epic}/{epic_slug}.story.domain.spec.py"
    - "story_tests/{epic}/{epic_slug}.story.server.spec.py"
  typescript:
    - "story_tests/{epic}/{sub-epic}/{sub_epic_slug}.story.shared.ts"
    - "story_tests/{epic}/{sub-epic}/{sub_epic_slug}.story.domain.spec.ts"
    - "story_tests/{epic}/{sub-epic}/{sub_epic_slug}.story.server.spec.ts"
    - "story_tests/{epic}/{sub-epic}/{story}/{story_snake}_story.test.ts"
    - "story_tests/{epic}/{sub-epic}/{sub_epic_slug}.story.ui.spec.ts"
    - "story_tests/{epic}/{epic_slug}.story.shared.ts"
    - "story_tests/{epic}/{epic_slug}.story.domain.spec.ts"
    - "story_tests/{epic}/{epic_slug}.story.server.spec.ts"
    - "story_tests/{epic}/{story}/{story_snake}_story.test.ts"
    - "story_tests/{epic}/{epic_slug}.story.ui.spec.ts"
    - "story_tests/{epic}/examples/{concept}.examples.ts"
    - "story_tests/**/story-test.ts"
  javascript:
    - "story_tests/{epic}/{sub-epic}/{sub_epic_slug}.story.shared.js"
    - "story_tests/{epic}/{sub-epic}/{sub_epic_slug}.story.domain.spec.js"
    - "story_tests/{epic}/{sub-epic}/{sub_epic_slug}.story.server.spec.js"
    - "story_tests/{epic}/{sub-epic}/{story}/{story_snake}_story.test.js"
    - "story_tests/{epic}/{sub-epic}/{sub_epic_slug}.story.ui.spec.js"
    - "story_tests/{epic}/{epic_slug}.story.shared.js"
    - "story_tests/{epic}/{epic_slug}.story.domain.spec.js"
    - "story_tests/{epic}/{epic_slug}.story.server.spec.js"
    - "story_tests/{epic}/{story}/{story_snake}_story.test.js"
    - "story_tests/{epic}/{epic_slug}.story.ui.spec.js"
    - "story_tests/{epic}/examples/{concept}.examples.js"
    - "story_tests/**/story-test.js"
example: "_examples/telco-website/onboard-a-customer"
```

#### Overview

Make specifications executable by transforming them into automated tests that validate production code.  
*Context graduates from being merely machine readable to machine executable. AI is allergic to causing tests to fail.*

#### Scope

Ask these before writing anything at this fidelity, then say back in plain English what you understood and wait for the person's yes, because work started without its context is work thrown away.

- Ask which stories and scenarios the tests are for, and which tier each must run at.
- Ask which tests, fixtures and helpers already exist for them, so they are reused rather than copied.
- Ask which code the tests reach and which systems they stand in for.

#### Sketch

Ask which concrete case proves the outcome, which system already holds the starting state, and what a person can check when the action finishes. Write the examples from those answers.

**Produce:**

- **Python:** one story test for each story, `{story_snake}_story.test.py` in the story's folder (`story_tests/{epic}/{sub-epic}/{story}/`), its scenarios written with their steps' bodies filled in. Each step calls the Python domain directly: a Given seeds state through its real owner, a When calls the domain operation it tests, the same one the MCP tool calls, and a Then asserts what that operation answered. Python is the domain, and the cdd server is a thin wrapper that hands each tool call to one domain operation, so a story test that called the domain once per layer would run the same code two or three times and prove nothing more. Write no shared, domain or server tier file for a Python story (`.story.shared.py`, `.story.domain.spec.py`, `.story.server.spec.py`): some sub-epics still hold them and are read until they are moved into one story test per story, but a new story never adds one.
- **Python helpers:** put what several story tests share in an ordinary module they import by its package path: the named examples and the `seed_…` functions that store them sit beside the code they build (`{module}/{concept}_examples.py`, as `space/kanban/changed_artifact_examples.py` does), because a story folder's name holds hyphens, which no Python import can name. The step library stays `story_test.py`.
- **A check that needs the real cdd server** goes where the CDD architecture's Testing section puts it, never in a Python story test: the tool spec of each `{object}.{operation}` beside its toolset, as a `*_heavy_spec.py` when it starts the real server, for the arguments a caller sends through the published schema; and, in a TypeScript application, the test that calls `{Object}Adapter` against a real cdd server on a throwaway project. A story test that starts the server to reach a Python operation it could call directly pays the server's start-up on every run and fails for reasons the story is not about.
- **TypeScript and JavaScript:** a story whose scenarios are written as one runnable file, `{story_snake}_story.test.{lang}` with its steps' bodies filled in, is its own acceptance test. Otherwise, per lowest sub-epic, `{sub_epic_slug}.story.shared.{lang}` registers shared scenarios; `{sub_epic_slug}.story.domain.spec.{lang}` replays them at domain tier; `{sub_epic_slug}.story.server.spec.{lang}` and other tier specs name the tier explicitly before `spec`. Their example fixtures sit in the epic's `examples/` folder (`{concept}.examples.ts`), and their step library is `story-test.ts` / `story-test.js`.
- **Markdown** scenarios stay `{story_snake}_story.test.md`.

#### Guidance

Apply `@stories` `#scenarios` § Guidance and § Rules to acceptance tests. Use the **Test shape ladder** in the `testing-approach` rule under `clean_engineering/rules/`: start with the real application when it is available, use deterministic external-system stubs while developing, and replace them with end-to-end boundaries when requested.

When scenario realizations exist (inline or `{scope}-scenario-realization.md`), treat them as the agreed statements of each step: set up each **Given** through the repository and aggregate operations its realization names, and run the **When** under test through the outermost domain entry point and the collaborators its realization names — do not re-route through test-only helpers that the realization left out.

**Develop the behaviour, not only the test.** Acceptance-test work owns both the executable specification and the production code that satisfies it. Represent each named scenario example as one code fixture, and do not invent fixture values the scenario does not name. Take one Scenario at a time: write the failing acceptance test, invoke the Clean Engineering companion at `code` fidelity, implement the smallest production change that can pass, rerun the test, refactor when it is green, and then continue to the next behaviour. After two failed fix attempts, diagnose the failure before changing more code.

**Judge each screen against its step.** A browser story test (`*.story.ui.spec.ts`) runs each Given, When and Then through `step(page, '<step text>', body)` (`space/kanban/app/tests/step-capture.ts`), which screenshots the settled page and writes the step's row to the run's `results.json`. Whether the AI walks a scenario by hand or reviews a run, it reads each screenshot against its step text and asks whether a person looking at the screen would agree the step happened: the Given's state is visible, the When's action took effect, the Then's outcome is shown with the right values, labels and messages. A Given about state the screen cannot show, such as a file's contents, is judged by what the next step shows of it. TDD's Reviewing e2e screens says when this happens and what follows a miss.

Refer to [`cdd_guidance/references/language-tools.md`](../../references/language-tools.md) for language-specific test tools and idioms.

#### Scaffold

**When scaffolding only** (`/partition` or a names-only first cut, not full generation at this fidelity), follow this subsection. Do not use the Guidance or Rules below.

Rough story-test index for a **partition** pass or first cut — for each story, the story-test file it becomes (`tests/<epic>/<story>_story.test.ts` or the language's spelling) and the scenarios that file will hold, with the domain objects and examples each scenario names. No test bodies, step library, or production code yet.

#### Rules

```yaml
alwaysApply: false
globs: "**/*.story.shared.ts,**/*.story.shared.js,**/*.story.domain.spec.ts,**/*.story.domain.spec.js,**/*.story.server.spec.ts,**/*.story.server.spec.js,**/*.story.ui.spec.*,**/*_story.test.*,**/*story_test*,**/*story-test*,**/*-sketch.md"
```

Whenever you create, alter, or delete Spec-by-Example / acceptance tests, or production code they support. Follow these rules.

If this change will not stay here, follow `practices/stories/stories-scenarios.mdc`.

- **`node-tools-first`** - Make every change to a story test's stories, scenarios, steps and examples through Stories' node tools, listed under this fidelity's Node tools, before writing a line by hand: a scenario added, renamed, moved or removed (`story.new_scenario`, `scenario.rename`, `scenario.move_before`, `scenario.remove`), a step added, reworded or re-keyed (`scenario.new_step`, `step.new_continuation`, `step.rename`, `step.edit_keyword`), an outline and its examples (`scenario.make_outline`, `scenario.new_example`, `example.edit_field`), an example a story's scenarios share (`story.new_example`), the class an example is one of and the example a cell names (`example.link`, `example.relink`, `example.unlink`), the domain terms a step names (`step.link`, `step.relink`, `step.unlink`), a column of an outline's or a story's Examples table (`scenario.new_column`, `rename_column`, `move_column`, `remove_column`, and the same of `story`), and a story's name or actor (`story.rename`, `story.change_actor`); send several together in one `graph.batch`. Write by hand only what no node tool writes, such as the calls a step's body makes and the fixtures it seeds, and the production code they reach through Clean Engineering's node tools first (`clean-engineering-code`). When no tool makes a change, or a tool fails or refuses, report the call as `mcp-fail-loud` says, then make that one change by hand. A node tool writes the scenarios file and the story test code together, so the story map, the scenarios and the tests say the same thing; a hand edit to one leaves the others behind.


- **`examples-declare-seed-vs-interaction`** - Identify each fixture as **Seed** state owned by a system or **Interaction** data entered, displayed, or validated through the product. Use both when the Story needs both, because persisted records and user-facing data often represent the same concept differently.
- **`shared-example-fixtures`** - Represent each named example as one reusable code fixture for its domain concept. Shape that fixture from the owning system: the external system's record shape at that boundary and the product's aggregate shape inside the domain, because a convenient mixed object conceals a mapping error and a copied value drifts from the Scenario.
- **`seed-state-at-its-real-owner`** - Seed and inspect state through the component that owns it in the production architecture. When a rich domain layer integrates with an external system, seed the external test adapter and exercise production behaviour through the aggregates and repositories above it. When the repository is itself the storage boundary and no separate system exists, direct repository setup and loading are appropriate, because tests should reflect the architecture rather than create an extra layer.
- **`missed-screen-change-tested-at-its-owner`** - When a screen changed and no test caught it, write the missing test at the layer that owns the behaviour: a rule or a value in the story markdown and its domain story test, a control or label in the browser story test, and pure look in CSS alone. A test written at the wrong layer catches the change where it shows rather than where it is decided, so the next screen that shows the same value breaks unseen.
- **`every-step-captured`** - Run every Given, When and Then of a browser story test through `step`, so each records its screenshot and result under its story › scenario › step key, with the step text as the scenario writes it. A step that is not captured cannot be compared with the walk or the last accepted run, and a break on its screen goes unseen.
- **`separate-test-controls-from-production-contracts`** - Keep seed, reset, and inspection operations off the production repository or adapter contract. Add them to a testable extension, test adapter, or stub when acceptance setup needs them, because test control is useful without becoming a production domain capability.
- **`system-stubs-domain-real`** - Before creating an external-system stub, inspect the real integration contract again and identify the boundary that production code calls. Make the stub reproduce that boundary's operations, request and response structures, identifiers, state changes, and failure behaviour; do not invent a simpler test API. Keep domain aggregates, repositories, validation, mapping, and state transitions real, because an inaccurate stub, silent no-op, or test-only domain operation can make a test pass without implementing production behaviour.
- **`assert-domain-behavior-not-seeded-state`** - Exercise the product's domain entry point after seeding its underlying state owner and assert the product result. Inspect that owner for stored data or outbound effects only after the product initiated them, because reading back data inserted during Given proves only that the fixture was stored.
- **`infrastructure-in-lifecycle-hooks`** - Put browser startup, application wiring, and shutdown in lifecycle hooks; keep Given for domain state. Load an aggregate once at the highest Given that needs it and reach owned entities through their aggregate root, because infrastructure and shortcut lookups obscure the behaviour's real state.
- **`inline-simple-gwt-bodies`** - Keep simple Given, When, and Then bodies inline and use example exports directly. Extract a helper only for repeated interaction that is not a domain operation, such as a screen gesture or application wiring, because pass-through helpers add names without adding meaning.
- **`domain-operations-inline-in-steps`** - Call each domain operation — a repository load with the identity in hand, an aggregate command, the refusal it raises — directly in the Given, When, or Then that relies on it. Do not wrap domain calls in story-file helpers such as `signIn` or `reloadAccount`. When several steps need the same prior state, seed it with a `seed…` fixture in the examples file, because the acceptance test exists to show which domain operation each step runs and what it proves.
- **`code-steps-invoke-code`** - Make each When of a story test in code call the domain operation it tests, so the graph links the step to that operation in Clean Engineering. A When that calls only the test's own helpers or its examples' seeds tests nothing. A Given or When in markdown is asked once it has a realization: each operation the realization names is matched, through the step's domain-term links, to that operation in the domain model or class model they lead to, and the step is linked to it as a story test's step is linked to code; a Given or When whose realization names no operation that model declares fails, because a realization that names nothing real specifies nothing the code can be held to. {{decided.code_steps_invoke_code}}
- **`story-test-writes-its-scenarios-steps`** - Write in each story test the steps its scenario writes: as many, in the same order, in the same words. A step is joined to its code by its place among them, so a story test that leaves out a step, or adds one, leaves steps with no code of their own, and a person who opens such a step sees nothing to judge it by. Add the missing step to the side that lacks it with `scenario.new_step` or `step.new_continuation`, or take out the one that says nothing. {{decided.story_test_writes_its_scenarios_steps}}
- **`extract-assertion-helper`** - Extract the same assertion shape after it appears more than twice and pass its concrete values as data, because copied assertions become inconsistent when behaviour changes.

---

### hardening

```yaml
stage: hardening
default_master: code
writes_through: [scenarios, acceptance_tests]
```

#### Overview

Make the release ready for production: walk every scenario of the increment by hand, one card for each epic, the AI first and then the person; then, in the final run, test it by hand where its stories are thinly tested and run every story test as a regression; and turn each defect found into a scenario and a test.

#### Guidance

Hardening starts by walking every scenario of the increment by hand, before the exploratory testing and the regression run that TDD's hardening section lays out. Implementation proved each scenario through its story test, which checks only what its author asserted; a walk checks what the screen shows a person, which is where a scenario can pass its test and still be wrong.

A **walk** takes one scenario through the running app, step by step, and gives each step a verdict, meets the intent or misses the intent, with what was seen as its reason. Each scenario of the increment is walked twice: first by the AI, then by the person.

**1. The AI walks each scenario.** Open one walk for each sub-epic of the increment (`e2e-review.walk <epic>/<sub-epic>`), and take each scenario of the increment's stories through the running app in the browser, with the example data its Givens name. After each Given, When and Then, save the page's screenshot in the walk's `screens/` folder and record the step (`e2e-review.record_walked_step`): its key, its text, the screenshot, its verdict, its reason, who walked it (`walked_by` `the AI`), and its place, the scenarios file and line that write it. Judge each screenshot against its step, as the acceptance tests fidelity's Judge each screen against its step says. Act on each step that misses as step 3 says, and walk it again, until every step of the sub-epic meets the intent. The person then walks only scenarios the AI has seen work, so their time goes on what the AI cannot judge: whether the product does what they meant.

**2. The person walks each scenario from a numbered list, one epic at a time.** Hand the person the epic's scenarios in the chat as a numbered list, one scenario to a line: its path from the story map (`Sell Books › Fill Cart › Add Book To Cart › Add one book`), what to do, its When, and what to look for, its Then, in the scenario's own words. Before handing over the list, open the app at the first scenario's screen with its example data loaded, as TDD's Take the person to what they are to check says, and open each next scenario the same way as the person reaches it. The person answers each number with pass, or with fail and what they saw. Record each answer on the scenario's Then steps (`e2e-review.record_walked_step`), with the screenshot of the browser as the person left it, their words as the reason, and their name as who walked it (`walked_by`); the step keeps the AI's walk beside the person's, and the AI's Givens and Whens stay beside it as evidence of how the screen was reached. One epic at a time keeps the list short enough to work through in one sitting, and its fails come back while that epic is still in hand.

**3. Act on each answer.** A pass needs nothing more. A fail is a defect in the code or in the scenario:

- **The code is wrong.** Fix it in the flow its boundary is in, as TDD's `flow-chosen-before-code` says. Where the walk is the first real run of the boundary (Flow A), fix the code and walk the step again until it meets the intent, then make the story test say what the walk showed. In a known area (Flow B), first make the story test fail on what was seen, at the layer that owns the behaviour (`missed-screen-change-tested-at-its-owner`), then fix the code.
- **The scenario is wrong.** The screen does what the person wants and the scenario says something else. Correct the scenario through Stories' node tools (`step.rename`, `scenario.new_step`, `scenario.rename`), which write the scenarios file and the story test together, so the story test says the same.

Then walk that scenario again, the AI first and then the person, with only that scenario on the person's list. A fail fixed without its story test comes back with the next change and nobody sees it, and a scenario left wrong teaches the next change the wrong behaviour.

**4. The person accepts each sub-epic** once every step of its scenarios meets the intent (`e2e-review.accept <run> --by <the person's name>`). Only the person accepts, as TDD's `person-accepts-the-baseline` says, and the accepted walk is the reference the sub-epic's e2e runs are compared with from then on.

**The record of the walks.** The walk runs are the one record of which scenarios of the increment are walked, by whom, with what verdict and evidence, and which are left; no other list is kept. Each sub-epic's walk is a run folder, `.sessions/<release>/e2e-test-results/<epic>/<sub-epic>/walk-<time>/`. Its `results.json` holds each walked step's walks, one for each walker, each with who walked it, the verdict, the reason and the screenshot, and the step's place; the sub-epic's `baseline.json` names the walk the person accepted and who accepted it. The story map page of the results, `e2e-test-results/story-map.html`, draws every sub-epic with its newest run by the time it started, a walk or a later regression run: each story, scenario and step as meets, misses or not run, linked to that run's own report. The knowledge graph reads the same runs, when asked for, as Test Run nodes, each result linked to the step it tested. The pages are drawn again when the person accepts a walk; before that, `harness/e2e_review/report/report.ts <run folder>` draws them.

Keep one walk for each sub-epic for the whole of hardening, and record into it every walk of that sub-epic's scenarios: the AI's, the person's, and each walk again after a fix. A step walked again replaces the same walker's earlier walk of it and keeps the other walker's, so the walk holds where each step stands now for the AI and for the person, and the story map page draws only a sub-epic's newest run, so a second walk opened for one scenario would hide every other scenario's verdict. A second list, such as a checklist in a handoff or on a card, disagrees with the walks after the first fix, and nobody can tell which is right.

#### Scaffold

**When scaffolding only** (`/partition` or a names-only first cut, not full generation at this fidelity), follow this subsection. Do not use the Guidance above or the Rules below.

Rough walk index for a **partition** pass or first cut: for each epic of the increment, one card of walks, and under it each sub-epic, the one walk it gets, and the scenarios of its stories to walk, each by its path from the story map (`Sell Books › Fill Cart › Add Book To Cart › Add one book`) with the screen it starts on. No verdicts, screenshots, fixes or regression runs yet: the index says what is to be walked, and the walks record what was seen.

#### Rules

```yaml
alwaysApply: false
globs: "**/e2e-test-results/**"
```

Whenever you walk the increment's scenarios by hand, record what a walk showed, or act on a walk's fail during hardening. Follow these rules.

- **`every-scenario-of-the-increment-walked`** — Every scenario of the increment's stories has a verdict on each of its steps in its sub-epic's walk, and every sub-epic of the increment is accepted by the person, before exploratory testing starts. A scenario no walk reached is one nobody has seen work on screen, and exploratory testing then reports as new defects what a walk would have found.
- **`walked-by-the-ai-then-the-person`** — Each scenario is walked by the AI, every step meeting the intent, before it goes on the person's list, and the person's verdict is recorded on its Then steps with their name and their words, beside the AI's walk of the same step. A person handed a scenario the AI never ran spends their walk on faults the AI could have fixed, and a verdict with no name cannot say whether the person has seen it.
- **`walk-fail-ends-in-a-test-and-a-walk-again`** — Every step that misses the intent ends with the code fixed or the scenario corrected through Stories' node tools, the story test saying what the walk showed, and the scenario walked again until the step meets the intent. A fail fixed only on screen breaks again with the next change, with no test to show it.
- **`walks-are-the-one-record`** — The walk runs are the only record of what is walked: one walk for each sub-epic for the whole of hardening, every walk of its scenarios recorded into it, and each walk of a step naming who walked it. A second record, or a second walk of the same sub-epic, hides verdicts from the story map page and disagrees with the walks after the first fix.

---

## Common mistakes still being made

Scratch pad — mistakes people still make against this practice. Each entry: the mistake, an example, what should have happened instead. (Disposition TBD.)

_No entries yet._

---
