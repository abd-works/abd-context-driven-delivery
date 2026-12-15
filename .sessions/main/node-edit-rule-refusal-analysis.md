# Node edits: which rules refuse the edit, which only report

## What refuse and report mean

A node tool (`story.rename`, `epic.new_story`, `scenario.new_step`, `domain-class.new_member`, `screen.rename`, and the rest) changes one node and writes it in every format of its practice. After the edit, the tool checks the rules that apply to the node it changed.

- **Refuse** means the tool makes no change. Every format stays as it was, and the answer says which rule or constraint stopped the edit and why.
- **Report** means the tool makes the edit and answers with the violations it leaves. The agent fixes them, or accepts them as not applicable through `fidelity-progress.accept_violation`.
- **Validate only** means the node tool does not check the rule. Validate checks it later, because the rule needs the whole file, several files, a test run or the code, or because it is Judged and a judge has to read it.

## The principles used

1. **Every schema and overlay constraint refuses.** The person set this principle. A practice's schema (`cdd_guidance/practices/{practice}/model/schema.yaml`) and a pattern overlay's schema (`cdd_guidance/patterns/{pattern}/practices/{practice}/model/schema.yaml`) set the hard architecture: the kinds of node, which kind sits under which, the relationships each kind must have, the allowed values, and the path and identity forms. Breaking any of these is a hard fail. A node of the wrong kind, under the wrong parent, missing a required relationship, or with a path the reader cannot rebuild breaks the knowledge graph's joins. Another format then reads it differently or drops it without telling anyone.
2. **Identity and link integrity refuse**, even when it is written as a rule rather than in a schema. This covers duplicate paths, links to nothing, cycles, names that cannot become a path, keywords of the wrong kind, and edits a format cannot read back. Each of these leaves content that cannot be read, joined or written in every format.
3. **Quality and shape rules report.** These are counts, naming grammar, step wording and the like. A person may knowingly break one for a while, or judge it not applicable.
4. **Whole-file, cross-file, code-run and Judged rules are validate only.**

Some `where:` lines are prose that only a judge can weigh, such as "one job" or "name uses a domain term". These cannot refuse mechanically, so they are listed as validate only. Some `where:` lines repeat a quality rule as a hard constraint, such as child counts and the parameter limit. Principle 1 makes these refuse. Open choice 1 says why that is a problem.

## Constraints that can only be judged after several edits

A refusal must not stop an agent who is still building a node up. An aggregate under the LERN overlay needs nine parts. A scenario needs a Given, a When and a Then. Under the rule above, the first `new_*` call that makes either of them would be refused, because its required children do not exist yet. Recommendations:

- **Check a required relationship or child at the end of the call that makes the node, and for `graph.batch`, at the end of the batch.** Check the nodes the call touched and their parents. A node that must be made with its required parts is made in one `graph.batch`: the parent and each required part. The refusal names what the batch still lacks, such as "aggregate Cart has no nodeRepository, which the lern_domain_driven schema requires: add it in the same batch". Each edit's own structural checks still run at once: parent kind, duplicate identity, cycle, enumeration, link target. Only the "required and missing" checks wait for the end of the batch.
- **Make `graph.batch` all or nothing.** Today a failed edit stops the batch, but the edits before it are kept (`harness/graph/node_batch.py:88`, `EditsAnswered.failed`: "the edits before it kept"). So a refusal at the end of a batch would leave a half-built aggregate on disk. The batch has to hold its writes until it ends (it already writes each file once, `node_batch.py:1`) and drop them all when a refusal is raised.
- **Require only what the current fidelity creates.** `conforms-to-schema` already does this (`RequiredRelationship.required_at`, `harness/graph/schema_conformance.py:45`). A relationship whose target a later fidelity creates is not refused yet. The same gate applies to edits.
- **Refuse removals at once.** Removing a required child, such as an aggregate's root or a scenario's only When, is refused unless the same batch removes the parent or adds a replacement.
- **Refuse order now, but wait on completeness.** For the scenario grammar `given+ (when then+)+`, an edit that puts a Given after a When, or a Then before any When, is refused at once. A scenario that has no When or Then yet is checked at the end of the batch (see open choice 2).

## Refused today

| Refusal | Where | Covers |
|---|---|---|
| Two stories of one name under one epic or file | `cdd_guidance/practices/stories/model/story_map.py:2325` (`refuse_story_named`, called from `story.rename` at `:1795` and `epic.new_story` at `:1916`); any save while two exist, `story_map.py:2216` | identity is unique on the map (stories only) |
| Move before a node of another kind, or before a node under itself | `story_map.py:384`, `:386` | parent kind, cycle |
| Move under a non-epic, or under its own descendant | `story_map.py:1932`, `:1934`; story map moved under nothing, `:412` | parent kind, cycle |
| Keyword of the wrong kind (And/But on a chained line, Given/When/Then on a step) | `story_map.py:1032` | ands continue the step they follow |
| Example moved (its table gives its place) | `story_map.py:1403` | example identity |
| Field that is not a column; row edited as text; description on a table row; rename of a node named by its place | `story_map.py:726`, `:730`, `:751`, `:779` | row holds each column's value |
| Increment on a file that keeps none | `story_map.py:2253` | increment belongs to a markdown map |
| Edit to a story test file (read, never edited) | `cdd_guidance/practices/stories/model/opened_story_map.py:108` | formats that are read only |
| Edit that the file's format does not read back as written | `opened_story_map.py:938` | identity the same in every format |
| Edit another edit changed underneath | `opened_story_map.py:855` | lost work |
| Edit no file's own lines can write yet | `opened_story_map.py:115`; `harness/graph/opened_model.py:121`; `OwnLinesNotWritten`, `harness/graph/persistent_node.py:123` (moves across parents `:350`, adds under a parent from another file `:545`) | lost work in a format |
| DDD: rename or edit a section or building block whose lines do not write it; `set_dependencies` on a context | `cdd_guidance/practices/ddd/model/nodes.py:220`, `:244`, `:252`, `:256`; `building_blocks.py:191`, `:222`, `:306`; no building block of that name, `building_blocks.py:334` | lost work, wrong kind |
| Clean Engineering: member not on the class | `cdd_guidance/practices/clean_engineering/model/base_class_model.py:241`, `:289` | member identity |
| UX: field the kind does not edit; screen not on the map; story link with no target; step place out of range | `cdd_guidance/practices/ux/model/ux_node.py:62`; `ux_map.py:416`, `:423`; `story_link.py:93`, `:126` | link identity |
| BDD: rename not written on own lines; spec bodies not kept | `cdd_guidance/practices/bdd/model/bdd_model.py:109`, `:207` | lost work |

No tool refuses on a schema relationship or an overlay today. The framework rule `conforms-to-schema` (`harness/graph/schema_conformance.py:82`) finds missing required relationships, overlays included, only when the graph is built and validated.

## Stories

### Schema (`cdd_guidance/practices/stories/model/schema.yaml`)

| Rule or constraint | Node tools it applies to | Refuse / report / validate only | Why | Refused today? |
|---|---|---|---|---|
| storyNode: identity is unique on the map | `*.rename`, `epic.new_story`, `story-map.new_epic`, `epic.new_epic`, `story.new_scenario`, `epic.move_under` | refuse | Two nodes at one path are read as one, and the second cannot be reached | stories only, `story_map.py:2325`; not epics, sub-epics, scenarios or examples |
| storyNode: identity is minted once, kept through every rename, the same in every format | every rename and move | refuse | A format that keeps the old identity breaks every link to the node | partly, `opened_story_map.py:938` (read back) |
| belongsTo kinds: subEpic under epic, story under subEpic or epic, step under scenario, background under story or scenario | `move_before`, `move_under`, every `new_*` | refuse | A node under the wrong kind is not read as that kind by another format | yes, `story_map.py:384`, `:1932` |
| decomposedInto has no cycle | `move_under`, `move_before` | refuse | A node under itself cannot be written as a tree | yes, `story_map.py:386`, `:1934` |
| epic decomposedInto count 2..6 when it holds a subEpic, else 4..9; subEpic 2..9 | `new_story`, `new_epic`, `remove`, `move_*` | refuse by principle 1; recommended report (open choice 1) | A map is built one story at a time, so the band is broken while it grows | no |
| story scenarios count 0..7 | `story.new_scenario`, `scenario.remove` | refuse by principle 1; recommended report (open choice 1) | Same as the child band | no |
| story_type is user, system, or technical | `story.change_actor`, any edit setting `story_type` | refuse | A value no format writes is dropped | no |
| background only when scenarios share its given | Background edits, `scenario.remove` | report | Becomes true or false as scenarios come and go | no |
| one observable interaction at one system boundary | none mechanically | validate only | A judge decides it | no |
| invokes is the union of its steps' invokes | none (derived by the reader) | validate only | The edit never writes it directly | n/a |
| increment: a story is delivered by one increment at most | `increment.add_story` | refuse | The thin slice would list one story in two increments, and the join is ambiguous | no |
| increment: stories and retires stay on the map under their own epic | `story.remove`, `story.move_before`, `epic.move_under` on a story an increment names | refuse | The increment would name a path that no longer exists | no |
| scenario steps match `given+ (when then+)+` | `scenario.new_step`, `step.new_continuation`, `step.move_before`, `step.edit_keyword`, `step.remove` | refuse wrong order at once; refuse a missing When or Then at the end of the batch (open choice 2) | Story tests and realizations read the steps by that grammar | no |
| scenario: outline when examples count > 2 | example edits, `scenario.rename` | refuse by principle 1; recommended report (open choice 1) | It repeats `outline-requires-many-permutations`, a quality rule | no |
| scenario: examples cover every domain concept the steps name | none mechanically | validate only | Needs the domain model and a judge | no |
| scenario or step shownOn is the screen whose showsScenarios or showsSteps holds it | `scenario.rename`, `scenario.remove`, `step.remove`, moves | refuse when a screen's link would point at nothing | The UX map's link would dangle | the links followed by `LinksFollowed` on move and rename |
| step: ands continue the step they follow | `step.edit_keyword`, `step.new_continuation` | refuse | And/But outside a chain changes which step it continues | yes, `story_map.py:1032` |
| step: names is the class each linked domain term names | `step.rename`, `step.edit_description` | refuse a link to a class that does not exist; report an unlinked term | A link to nothing breaks the join to the domain model | no |
| step: but marks a missing state | none mechanically | validate only | Judged | no |
| then observes examples (required where a model is written) | `step.rename`, `example.remove`, `example.rename` | refuse at the end of the batch, at the stage `conforms-to-schema` requires it | It is a required relationship | no (validate only, `schema_conformance.py:82`) |
| example: row holds each column's value by name | `example.edit_field` | refuse | A column the table does not have is dropped | yes, `story_map.py:726`, `:730` |
| example: demonstrates and retrievedUsing (required where a model is written) | `example.rename`, `example.remove`, class renames | refuse at the end of the batch, staged | Required relationship | no |
| example: refersTo is each example a cell links by path | `example.edit_field`, `example.rename`, `example.remove` | refuse a link to a missing example | A link to nothing | no |
| example keeps the place its table gives it | `example.move_before` | refuse | The table fixes the order | yes, `story_map.py:1403` |

### story_map rules

| Rule or constraint | Node tools it applies to | Refuse / report / validate only | Why | Refused today? |
|---|---|---|---|---|
| `kebab-case-paths` (Checked) | every rename and `new_*` | refuse a name with no letters or digits, or one whose kebab path equals a sibling's; report other path style | A name that cannot become a unique path breaks graph identity and story test folders | stories only (by name) |
| `verb-noun-format` (Checked) | `epic.rename`, `story.rename`, `new_*` | report | Naming quality a person may defer | no |
| `child-count-fits-layer` (Checked) | `new_*`, `remove`, `move_*` | report (see open choice 1) | Broken while a map grows | no |
| `story-scenarios-at-most-seven` (Checked) | `story.new_scenario`, `scenario.remove` | report (see open choice 1) | A signal to split, not a broken join | no |
| `story-name-captures-system-mechanic`, `branch-on-mechanical-uniqueness`, `right-size-story-nodes` (Judged) | none | validate only | A judge reads them | no |
| `behaviours-not-build-tasks`, `story-map-links-to-markdown` | none | validate only | Need the whole map or file | no |
| Shared: `vocabulary-traces-to-domain-source`, `read-all-source-context-in-full`, `do-not-invent-requirements` | none | validate only | Need sources a judge reads | no |

### scenarios rules

| Rule or constraint | Node tools it applies to | Refuse / report / validate only | Why | Refused today? |
|---|---|---|---|---|
| `scenarios-name-a-story-on-the-map` (Checked) | `story.rename`, `story.remove`, `scenario.move_before` | refuse | A scenarios file heading that names no story breaks the join between fidelities | no; rename writes both files |
| `domain-terms-link-to-model` (Checked) | `step.rename`, `step.edit_description` | refuse a link to nothing; report a term with no link | Link integrity, then quality | no |
| `example-cells-link-the-examples-they-name` | `example.edit_field` | refuse a link to nothing; report an unlinked name | Link integrity, then quality | no |
| `behavioral-and-system-observable-outcomes`, `examples-trace-domain-model`, `flagged-writes-intended-gwt`, `given-names-complex-state-root-first`, `when-holds-the-operation`, `and-chaining`, `outline-requires-many-permutations`, `plain-english-gwt-steps`, `then-observes-an-example`, `step-says-more-than-an-example-name`, `scenarios-differ-in-when-or-outcome`, `repositories-called-only-by-the-flow`, `person-stories-show-the-person-acting` (Checked) | `step.*`, `scenario.*`, `example.*` | report | Wording and shape a person may defer or judge not applicable | no |
| `outline-examples-fill-every-placeholder` | `step.rename`, `example.edit_field` | report | The agent adds the missing column in the next edit | no |
| `gwt-steps-trace-to-domain-operations`, `but-marks-missing-state`, `when-names-intent-not-interface-gesture` (Judged) | none | validate only | A judge reads them | no |
| `explore-full-interaction-surface`, `edge-and-error-cases-have-scenarios`, `reconcile-live-immediately`, `main-flow-first`, `given-only-what-the-system-checks`, `expressive-system-interactions`, `seed-prior-story-as-given` | none | validate only | Need the whole story, its sources or a judge | no |

### acceptance_tests and hardening

| Rule or constraint | Node tools it applies to | Refuse / report / validate only | Why | Refused today? |
|---|---|---|---|---|
| `code-steps-invoke-code` (Checked) and all twelve other acceptance_tests rules | none: node tools do not edit story test code | validate only | The story test is read, never edited by a node tool | edits refused, `opened_story_map.py:108` |
| hardening | none | validate only | Run and judged | n/a |

## Domain-Driven Design

### Schema (`cdd_guidance/practices/ddd/model/schema.yaml`; the Clean Engineering schema below also applies through `is:`)

| Rule or constraint | Node tools it applies to | Refuse / report / validate only | Why | Refused today? |
|---|---|---|---|---|
| boundedContext holds boundedContext or aggregate; aggregate holds only its participants (entityRoot, entity, valueObject, class, repository, domainEvent, domainService, factory, specification) | `bounded-context.new_aggregate`, `domain-class.new_class_after`, `aggregate.move_before`, `domain-class.move_before` | refuse | A node under the wrong kind is not read as that kind | partly, `OwnLinesNotWritten`, `persistent_node.py:350`, `:545` |
| aggregate root: entityRoot required (model fidelity) | `domain-class.remove`, `domain-class.set_stereotypes`, `bounded-context.new_aggregate` | refuse at the end of the batch; create the root in the same batch | An aggregate with no root has no way in, and the model cannot be read | no |
| repository accesses entityRoot | `domain-class.set_stereotypes` (to Repository), `domain-class.remove` (of the root) | refuse at the end of the batch | Required relationship | no |
| every class is a DDD type (`every-class-carries-ddd-stereotype`, Checked) | `domain-class.set_stereotypes`, `new_class_after` | refuse an unknown stereotype; recommended refuse a missing one at the end of the batch (open choice 3) | A class with no DDD type has no schema kind | no |
| contextMapping pattern is one of the five named patterns; local and remote are aggregates | mapping edits | refuse | A value no format writes, or a link to nothing | no |
| fidelity: domainEvent, domainService, factory, specification only at tactics | `set_stereotypes`, `new_class_after` | refuse below tactics | A node of a later fidelity has no file to live in yet | no |
| name unique within its aggregate or context | `aggregate.rename`, `domain-class.rename`, `bounded-context.rename`, `new_*` | refuse | Two nodes at one path | no |
| `set_dependencies` on a context | `module.set_dependencies` on a DDD section | refuse | DDD relates contexts by mappings, not module dependencies | yes, `ddd/model/nodes.py:220` |

### Rules

| Rule or constraint | Node tools it applies to | Refuse / report / validate only | Why | Refused today? |
|---|---|---|---|---|
| `context-tree-bc-aggregate-concept`, `bc-above-aggregate` | moves and `new_*` | refuse (they restate the schema's parent kinds) | Wrong parent kind | partly |
| `link-arrow-target`, `context-file-links-its-aggregates` | renames, removals | refuse a link to nothing; report a missing link | Link integrity, then quality | renames follow links |
| `domain-operations-call-no-repository`, `flaccid-data-object-no-behavior`, `no-orphaned-objects`, `service-is-homeless`, `load-with-identity-in-hand`, `private-method-naming` (Checked) | `domain-class.*` | report | Shape rules; a new class is an orphan until it is linked | no |
| `repository-is-collection-lifecycle`, `screen-interface-not-a-domain-object`, `domain-concepts-not-technical-names` (Judged) | none | validate only | A judge reads them | no |
| `root-card-carries-repository`, `members-composed-by-root`, `aggregate-root-identity-and-entry`, `cross-aggregate-dependency-drawn` | `domain-class.*` | report | Shape of the model a person completes over several edits | no |
| All other bounded_context, model and tactics rules (`experts-words-preferred`, `one-meaning-per-context`, `model-mirrors-code`, `one-pattern-per-building-block`, `ports-behind-adapters`, and the rest) and the shared rules | none | validate only | Need sources, code or a judge | no |

## UX

### Schema (`cdd_guidance/practices/ux/model/schema.yaml`)

| Rule or constraint | Node tools it applies to | Refuse / report / validate only | Why | Refused today? |
|---|---|---|---|---|
| screen belongsTo map; region belongsTo screen; control belongsTo region | `ux-map.new_screen`, `screen.new_region`, `region.new_control`, moves | refuse | Wrong parent kind | `OwnLinesNotWritten`, `ux_node.py:68` |
| controls appear from mockup onward | `region.new_control` while at ia | refuse | A node of a later fidelity | no |
| transition from and to are screens on this map | `screen.rename`, `screen.remove` | refuse a removal that leaves a transition pointing at nothing (or remove it in the same batch); a rename follows | Link to nothing | `ScreenNotOnMap`, `ux_map.py:416`, `:423` |
| nav_type and control_type are allowed values | `screen.edit_field`, `control.edit_field` | refuse | A value no format writes | `FieldNotEditable` covers fields, not values, `ux_node.py:62` |
| shows, showsScenarios, showsSteps each record shownOn this screen or control; story_keys, scenario_keys, step_keys are the same links as each format writes them | `screen.edit_field`, `control.edit_field`, story, scenario and step renames and removals | refuse a link to nothing | Both ends of the link must agree in every format | yes, `story_link.py:93`, `:126` |
| storyDemoControl storySteps match the story step text; a When is the step Interactive runs | `control.edit_field`, `step.rename` | refuse a step that does not exist | Link to nothing | yes, `story_link.py:126` |
| bound_property links a class heading; boundField is that property | `control.edit_field`, class renames | refuse a link to nothing | Link to nothing | no |
| step_states keyed by a step's key | `screen.edit_field`, step renames | refuse a key that names no step | Link to nothing | no |
| about 4 stories | `screen.edit_field` (shows) | refuse by principle 1; recommended report (open choice 1) | Repeats `screen-story-budget` | no |
| a tab or alternate state is its own screen; name uses a domain term; regions are named areas at ia; screens come from in-scope epics | none mechanically | validate only | A judge decides them | no |

### Rules

| Rule or constraint | Node tools it applies to | Refuse / report / validate only | Why | Refused today? |
|---|---|---|---|---|
| `scenario-listed-once` (Checked) | `screen.edit_field`, `control.edit_field` | refuse | A scenario shown by two screens breaks its single shownOn | no |
| `screen-story-budget`, `screen-follows-scenario`, `every-scenario-has-a-state`, `positions-hold-no-data` (Checked) | screen and control edits | report | Shape a person completes over several edits | no |
| `screen-is-a-prototype`, `screen-files-from-production` (Checked) | none | validate only | Need the screen's files | no |
| `screen-names-use-domain-terms` (Judged) | none | validate only | A judge reads it | no |
| All ia, mockup and front_end_code rules not listed above | none | validate only | Need files, runs or a judge | no |

## Clean Engineering

### Schema (`cdd_guidance/practices/clean_engineering/model/schema.yaml`)

| Rule or constraint | Node tools it applies to | Refuse / report / validate only | Why | Refused today? |
|---|---|---|---|---|
| id is the dotted path of names (module, package, class, member, relationship, parameter, invariant) | every rename and `new_*` | refuse a name that cannot be a path segment (empty, holds a dot) or that collides with a sibling's id | Two nodes at one id, or an id the reader cannot rebuild | member missing only, `base_class_model.py:241`, `:289` |
| dependencies flow one way, with no cycle (`one-way-deps`, Checked) | `module.set_dependencies` | refuse | A cycle breaks the module order every reading and render relies on | no |
| class bases have no cycle | `ooad-class.set_bases`, `domain-class.set_bases` | refuse | A class that extends itself cannot be read or written as code | no, `base_class_model.py:205` renders without a check |
| relationship kind is composition, aggregation or association; target is a class | `new_member`, `set_stereotypes` on a relationship property | refuse | A value or target no format writes | no |
| one canonical link per participant | `new_member` | refuse a second edge with the same id | Two edges at one id | no |
| interactions call a named public operation on a collaborator | `rename_member`, `remove_member` | refuse a call to an operation that no longer exists; report a call to a private one | Link to nothing, then quality | no |
| 0..3 parameters on a domain operation | `new_member`, `rename_member` | refuse by principle 1; recommended report (open choice 1) | Repeats `limit-operation-parameters` | no |
| at most 40% of classes public | `new_class_after`, `set_stereotypes` | refuse by principle 1; recommended report (open choice 1) | A ratio that moves with every class added | no |
| body under 20 statements | none (bodies are code) | validate only | Needs code | no |
| one job; one reason to change; name is a domain noun; seam terms are what a caller types; collaborators through the constructor; subtype works wherever the base is used; state change returns a record or a named failure; parameter name says what the caller supplies; invariant wording | none mechanically | validate only | A judge decides them | no |

### Rules

| Rule or constraint | Node tools it applies to | Refuse / report / validate only | Why | Refused today? |
|---|---|---|---|---|
| `one-way-deps` (Checked, modules) | `module.set_dependencies` | refuse | Cycle | no |
| `source-parses` (Checked, code) | `ooad-class.rename`, `domain-class.rename`, `new_member`, `rename_member` where code is a format | refuse | An edit that leaves code that does not parse loses the class in the code format | partly, `OwnLinesNotWritten` where code cannot take the edit |
| `named-seam-and-constraint`, `deep-module`, `public-seam-only`, `use-typed-signatures`, `seam-names-current-code`, `low-coupling` (Checked, modules) | `module.*` | report | Shape rules | no |
| `gather-members-by-concept`, `use-property-not-accessor`, `limit-operation-parameters`, `refuse-unreadable-input`, `domain-exception-carries-context`, `write-interactions` (Checked, model) | `*-class.new_member`, `rename_member`, `set_stereotypes` | report | Shape rules a person completes over edits | no |
| `delete-unused-classes`, `delete-unused-operations`, `eliminate-duplication` (Checked, model) | none | validate only | Need the whole graph; a class is unused until callers exist | no |
| Code metrics (`keep-operations-small-focused`, `limit-function-lines`, `limit-class-complexity`, `limit-copied-code-blocks`, `limit-modules-importing`, and the other Checked code rules) | none | validate only | Need code bodies or whole files | no |
| All Judged rules of modules, model and code, and the unmarked ones (`high-cohesion`, `model-modules-follow-the-partition`, `no-legacy-api-after-refactor`, and the rest) | none | validate only | A judge reads them | no |

## Behaviour-Driven Development

### Schema (`cdd_guidance/practices/bdd/model/schema.yaml`)

| Rule or constraint | Node tools it applies to | Refuse / report / validate only | Why | Refused today? |
|---|---|---|---|---|
| spec holds descriptions; context belongsTo description or context; observation belongsTo context or description | `description.new_context`, `description.new_observation`, `context.*`, `observation.move_before` | refuse | Wrong parent kind | partly, `OwnLinesNotWritten` |
| identity unique among siblings | `spec.rename`, `description.rename`, `context.rename`, `observation.rename` | refuse | Two describes or its at one path | no |
| observation specifies a scenario; demonstrates a class; invokes an operation | `observation.rename`, scenario and class renames and removals | refuse a link to nothing | Link to nothing | no |
| context name opens with `that` or `with` | `context.rename`, `description.new_context` | refuse by principle 1; recommended report (open choice 1) | Repeats `state-not-when` | no |
| behavior fidelity is a signature with no assertion body | none (bodies are code) | validate only | Needs code | spec bodies kept, `bdd_model.py:207` |
| outermost describe is the subject; order follows the usage story; sibling describes mutually exclusive; describe reads as one sentence; one observable outcome | none mechanically | validate only | A judge decides them | no |

### Rules

| Rule or constraint | Node tools it applies to | Refuse / report / validate only | Why | Refused today? |
|---|---|---|---|---|
| `framework-syntax` (Checked) | every rename | refuse | Text the test framework cannot read loses the node in code | partly, `bdd_model.py:109` |
| `observable-behavior`, `describe-is-plain-english`, `shared-describe-subject`, `state-not-when`, `no-implementation` (Checked) | renames, `new_*` | report | Wording and shape | no |
| `one-assertion-per-test`, `layer-isolation` (Checked) | none | validate only | Need test bodies | no |
| `describe-is-subject-not-internal` (Judged) and the unmarked shared, realization and development rules | none | validate only | Need code, runs or a judge | no |

## Test-driven development supplement

No node tool changes what these rules check. Every rule in `cdd_guidance/practices/tdd/tdd.md` (tiers, speed budgets, proving tests, hardening) is about test files and runs. All of them are **validate only**.

## Pattern overlays

Overlays add node kinds, required relationships and path templates on top of the practices. A session's overlays are listed by `PatternOverlays` (`harness/graph/pattern_overlays.py:141`). Today `conforms-to-schema` checks them only at validate. Under principle 1, every row below refuses. The "required" rows are checked at the end of the call or batch, as set out above.

| Overlay constraint | Node tools it applies to | Refuse / report / validate only | Why | Refused today? |
|---|---|---|---|---|
| lern_domain_driven (DDD): an aggregate requires route, view, nodeRoot, nodeRepository, clientRoot, entityRoot, entities, repository and jsonStore. These types name no fidelity, so they are required at every stage | `bounded-context.new_aggregate`, `domain-class.remove`, `domain-class.set_stereotypes` | refuse at the end of the batch; create the aggregate with all nine parts in one `graph.batch` | The stack's architecture is broken, and code generation and story tests lose a tier | no |
| lern_domain_driven: path templates (`{boundedContext}/{sub-boundedContext}?/{aggregate}/`, `{aggregate}-node`, `{aggregate}-client`, `{aggregate}.json`) | `aggregate.rename`, `domain-class.rename`, `aggregate.move_before` | refuse unless the edit renames every file and class the template derives | A node whose path no longer fits its template is no longer read as its kind | no |
| lern_domain_driven: nodeRepository writes jsonStore; jsonStore is written by repositoryNode and stores entityRoot; clientRoot calls route; route holds nodeRoot; view holds clientRoot and nodeRepository | removals, renames, `set_bases`, `set_stereotypes` | refuse at the end of the batch | Required relationships | no |
| lern_domain_driven: `is:` typing (nodeRoot and clientRoot are entityRoots, nodeRepository is a repository) | `set_stereotypes`, `set_bases` | refuse a change that removes the type | A wrong type drops the node out of its overlay kind | no |
| lern_domain_driven (stories and bdd): share, domain, server and playwright tests state or execute the shared spec (acceptance_tests and development) | none: node tools do not edit test code | validate only | Code is read, never edited by a node tool | n/a |
| cdd_claude_mod (DDD): domainComponent at `harness/{domain}/` requires tool, entityRoot, entities, clientRoot and view; tool belongs to the component; clientRoot at `pane/hooks/{domain}/{object}-client` calls tool; view holds clientRoot | `new_aggregate`, removals, renames, `set_stereotypes` | refuse (required parts at the end of the batch) | Same as LERN | no |
| cdd_architecture (Clean Engineering): archPractice requires describedBy, formats, reading, declares and buildsOn; each `arch*` and `access*` class sits at its path template | `ooad-class.rename`, `new_class_after`, `remove`, `set_bases` | refuse (required parts at the end of the batch) | The practice can no longer be read or installed | no |
| Forbidden relationships, such as a repository that must not associate with another repository | `new_member`, `set_bases`, `set_stereotypes` | refuse, once an overlay can say it | The schema language has no way to say "must not" today. `conforms-to-schema` reads only required relationships (`schema_conformance.py:32`), and no overlay writes a forbidden one | no |

## Open choices

1. **Count bands and naming forms written as `where:` lines.** These are: epic and sub-epic child counts, story scenarios 0..7, outline when examples > 2, screen about 4 stories, 0..3 parameters, at most 40% public classes, and context names opening with `that` or `with`. Under principle 1 they refuse, but each repeats a quality rule a person may knowingly break, and a map or model breaks them while it is being built. *Recommendation:* take them out of `where:` and leave them to their rules (`child-count-fits-layer`, `story-scenarios-at-most-seven`, `outline-requires-many-permutations`, `screen-story-budget`, `limit-operation-parameters`, `public-seam-only`, `state-not-when`), which report. That way `where:` holds only hard architecture, and every `where:` line can refuse without exception.
2. **Incomplete scenarios.** A scenario is refused when its steps fall out of order. Should a scenario that has no When or Then yet also be refused at the end of the batch? *Recommendation:* refuse at the end of the batch, and have `story.new_scenario` take its first Given, When and Then in one `graph.batch`, as an aggregate takes its parts.
3. **A class with no DDD stereotype.** *Recommendation:* refuse at the end of the batch, because without a stereotype the class has no schema kind. Let `domain-class.new_class_after` take its stereotype in the same call.
4. **`graph.batch` is not all or nothing today** (`node_batch.py:88`). *Recommendation:* make it all or nothing before any end-of-batch refusal ships. Otherwise a refusal leaves the edits made before it on disk, which breaks the promise that a refusal leaves every format unchanged.
5. **Content that already breaks a refusing constraint.** Many existing maps have the same story name under two epics, or links to nothing. *Recommendation:* refuse only what the edit makes worse, by comparing the nodes the call touched before and after. Report what was already broken, so that old violations never block an unrelated edit.
6. **Overlay schema defects found while reading.** `cdd_architecture` makes `buildsOn` required, yet a base practice builds on nothing, so it should be `buildsOn?`. The LERN `jsonStore.writtenBy: repositoryNode` names a type no schema defines, which looks like it means `nodeRepository`. A stray `cdd_guidance/patterns/lern_domain_driven/practices/ddd/model/schema (1).yaml` sits beside the real schema. *Recommendation:* fix these before overlays refuse edits, or the first edit to each such node is refused for a schema bug.
