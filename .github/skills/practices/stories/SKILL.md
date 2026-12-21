---
name: stories
description: >-
  Map stakeholder and system interactions as behaviours that deliver a solution.
---

Guide this action so the output conforms to this schema.

[epic | increment]

storyNode:
  fidelity: story_map
  identity: string
  name: string
  sequential_order: number
  description_text?: string
  belongsTo?: storyNode
  decomposedInto?: [storyNode]
  where:
    - identity is minted once, kept through every rename, and the same in every format the node is written in
    - identity is unique on the map
  rules:
    - vocabulary-traces-to-domain-source
    - read-all-source-context-in-full
    - do-not-invent-requirements

epic:
  fidelity: story_map
  estimate?: string
  uses?: [module]
  decomposedInto: [subEpic | story]
  where:
    - decomposedInto count 2..6 when it holds a subEpic, else 4..9
    - uses is the home module of a demonstrated class or an invoked member
  rules:
    - verb-noun-format
    - branch-on-mechanical-uniqueness
    - child-count-fits-layer

subEpic:
  fidelity: story_map
  belongsTo: epic
  decomposedInto: [subEpic | story]
  where:
    - decomposedInto count 2..6 when it holds a subEpic, else 2..9
    - examples belong on this sub-epic, not on the epic
  rules:
    - verb-noun-format
    - branch-on-mechanical-uniqueness
    - child-count-fits-layer

increment:
  fidelity: story_map
  path: increments
  stories?: [story]
  retires?: [story]
  where:
    - stories are the stories this increment delivers, in the order its thin slice lists them; each stays under its own epic
    - a story is delivered by one increment at most
    - retires are the stories an earlier increment delivered that this increment's new stories replace; each stays on the map, under its own epic, as the spine this increment changes
  rules:

story:
  fidelity: story_map
  belongsTo: [subEpic | epic]
  story_type: "user" | "system" | "technical"
  actors?: [string]
  domain_terms?: [string]
  evidence?: [string]
  notes?: string
  front_matter?: string
  background?: [background]
  examples?: [example]
  scenarios: [scenario]
  invokes?: [operation | property]
  shownOn?: [screen]
  where:
    - scenarios count 0..7; more than 7 and the story is huge, and a story with none is waiting for its scenarios (story-scenarios-at-most-seven)
    - story_type is user, system, or technical
    - background only when scenarios share its given
    - one observable interaction at one system boundary
    - invokes is the union of invokes on the steps this story owns
  rules:
    - verb-noun-format
    - story-name-captures-system-mechanic
    - right-size-story-nodes
    - behaviours-not-build-tasks
    - story-scenarios-at-most-seven
    - kebab-case-paths
    - scenarios-name-a-story-on-the-map
    - scenarios-differ-in-when-or-outcome

scenario:
  fidelity: scenarios
  is_outline: boolean
  note?: string
  background?: [background]
  steps: [step]
  examples?: [example]
  invokes?: [operation | property]
  specifiedBy?: [observation]
  shownOn?: [screen]
  where:
    - steps match given+ (when then+)+
    - shownOn is the screen whose shows_scenarios holds this scenario; with none, the scenario shows its story's screen
    - outline when two or more examples run through the same steps
    - examples cover every domain concept the steps name
    - invokes is the union of invokes on these steps
  rules:
    - scenarios-shape
    - outline-holds-examples-of-the-same-steps
    - outline-examples-fill-every-placeholder
    - explore-full-interaction-surface
    - and-chaining
    - examples-trace-domain-model
    - reconcile-live-immediately
    - flagged-writes-intended-gwt
    - person-stories-show-the-person-acting
    - story-test-writes-its-scenarios-steps

step:
  fidelity: scenarios
  named_by: place
  keyword: string
  text: string
  step_type: string
  actor?: string
  belongsTo: scenario
  ands?: [step]
  pairedOn?: [interaction]
  names?: [class]
  where:
    - ands continue the step they follow
    - pairedOn is the UX interaction whose When→Then pair holds this step, as its When or as a Then answering it
    - a step shows on the screen of each interaction it is pairedOn, else on its scenario's screen, else its story's
    - names is the domain model class each domain term the step links names; a step with no linked term has none
    - but marks a missing state
  rules:
    - plain-english-gwt-steps
    - gwt-steps-trace-to-domain-operations
    - but-marks-missing-state
    - domain-terms-link-to-model
    - step-says-more-than-an-example-name
    - repositories-called-only-by-the-flow

given:
  fidelity: scenarios
  is: step
  invokes?: [operation | property]
  where:
    - a realization's invokes are the model operations its calls name, matched through the step's domain-term links
  rules:
    - code-steps-invoke-code
    - given-only-what-the-system-checks
    - given-names-complex-state-root-first
    - seed-prior-story-as-given

when:
  fidelity: scenarios
  is: step
  invokes?: [operation | property]
  where:
    - invokes is required only of a When backed by code, a story test's or a realization's (code-steps-invoke-code)
    - a realization's invokes are the model operations its calls name, matched through the step's domain-term links
  rules:
    - when-holds-the-operation
    - code-steps-invoke-code
    - when-names-intent-not-interface-gesture
    - expressive-system-interactions

then:
  fidelity: scenarios
  is: step
  observes?: [example]
  where:
    - observes is the examples its own text names and those the Givens of its scenario and of its story's Background name; an example of a markdown scenarios file is observed only by the steps of that file
    - observes is required only where a model is written for the story's area of the map (then-observes-an-example)
  rules:
    - then-observes-an-example
    - behavioral-and-system-observable-outcomes
    - main-flow-first
    - browser-then-asserts-screen-widgets
    - assert-domain-behavior-not-seeded-state

background:
  fidelity: scenarios
  is: given
  named_by: name
  given: [given]
  belongsTo: [story | scenario]
  where:
    - present only when more than one scenario shares the state

example:
  fidelity: scenarios
  row: string
  demonstrates: [class]
  retrievedUsing: [operation | property]
  refersTo?: [example]
  where:
    - row holds the value of each column of its examples table, by the column's name, its rationale column among them
    - demonstrates is the one class its table is the examples of, the class its group heading links, else the class its first column's header links, and each class a step links straight before linking the example by path
    - demonstrates and retrievedUsing are required only where a model is written for the story's area of the map
    - refersTo is each example a cell of its table links by path (example-cells-link-the-examples-they-name); a name with no link refers to nothing
  rules:
    - examples-declare-seed-vs-interaction
    - examples-trace-domain-model
    - example-role-names
    - domain-fixture-example-files
    - examples-export-data-not-repository
    - shared-example-fixtures
    - seed-state-at-its-real-owner
    - separate-test-controls-from-production-contracts
    - system-stubs-domain-real
    - infrastructure-in-lifecycle-hooks
    - inline-simple-gwt-bodies
    - domain-operations-inline-in-steps
    - extract-assertion-helper

story_map — Scope the solution using a hierarchy of business goals, user interactions, and system behaviors.

Use MCP tool: `stories-story-map()`

scenarios — Define system behavior by taking concrete examples through scenarios; include preconditions, triggers, and outcomes.

Use MCP tool: `stories-scenarios()`

acceptance_tests — Make specifications executable by transforming them into automated tests that validate production code.

Use MCP tool: `stories-acceptance-tests()`

hardening — Make the release ready for production: test it by hand where its stories are thinly tested, run every story test as a regression, and turn each defect found into a scenario and a test.

Use MCP tool: `stories-hardening()`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
