---
name: ux
description: >-
  UX maps how users see and act on the product: screens, regions, controls, and the transitions between them.
---

Guide this action so the output conforms to this schema.

[map]

map:
  fidelity: ia
  identity: string
  name: string
  scope?: string
  story_references?: [string]
  object_references?: [string]
  position_settings?: [string]
  theme?: string
  theme_tokens?: string
  prototype_screen?: string
  production_views?: string
  contentTypes?: [contentType]
  navComponents?: [navComponent]
  screens: [screen]
  transitions?: [transition]
  context?: uxContext
  where:
    - screens come from the in-scope epics
    - story_references are paths to story JavaScript
    - object_references are paths to object-model JavaScript
    - prototype_screen and production_views are the story canvas's settings for the screens it draws, each a mapping
    - theme is the one theme of the design system every screen is drawn in; theme_tokens is the path, from the map's folder, of the stylesheet holding that theme's design tokens, whose colours every screen draws with
  rules:
    - in-scope-epics-only
    - story-domain-js-imported
    - scenario-listed-once
    - every-scenario-in-scope-reaches-a-screen
    - screen-files-from-production
    - positions-hold-no-data
    - colours-from-the-theme

screen:
  fidelity: ia
  identity: string
  name: string
  sequential_order: number
  belongsTo: map
  layout?: string
  slug?: string
  description?: string
  image?: string
  prototype?: string
  view?: string
  state?: string
  inactive_tabs?: [string]
  domain_concepts?: [string]
  chromeOf?: screen
  shows?: [story]
  shows_scenarios?: [scenario | background]
  showsSteps?: [when | then]
  domainTerms?: [class]
  regions?: [region]
  interactions?: [interaction]
  where:
    - about 4 stories
    - a screen is one unique combination of views; the same views at another step are a state of it, kept on the interaction that carries that step's pair, never another screen
    - chromeOf shares chrome with the named screen
    - name uses a domain term
    - at ia, regions are named areas
    - shows are the user stories this screen shows, each a markdown link to the story's path; each one records shownOn this screen
    - shows_scenarios are the scenarios this screen shows, each a markdown link to the scenario's path; each one records shownOn this screen
    - a scenario's steps reach the screen only through the When→Then pairs its interactions carry out, never one step alone
    - showsSteps are the steps of those pairs the screen shows itself, kept only by a map that is the knowledge graph's slice; a step no interaction of it carries out is refused
    - interactions are the pairs carried out on the screen that no control sets off
    - domainTerms are the classes named on the screen
    - state is where the screen opens for its story; each interaction keeps where the screen is while its pair runs
  rules:
    - screen-is-a-combination-of-views
    - story-is-a-user-goal
    - build-as-the-app-is-built
    - screen-story-budget
    - screen-names-use-domain-terms
    - interaction-names-are-unique
    - steps-reach-a-screen-through-pairs
    - shown-links-name-a-node
    - step-links-reach-a-step
    - ia-named-regions-only
    - system-stories-group-with-visible-trigger
    - in-scope-epics-only
    - upstream-decisions-carried
    - real-frontend-not-mockup
    - real-backend-wired
    - screen-is-a-prototype
    - screen-follows-scenario
    - every-scenario-has-a-state
    - every-scenario-of-a-shown-story-reaches-a-screen

region:
  fidelity: ia
  identity: string
  name: string
  sequential_order: number
  belongsTo: screen
  area?: string
  view?: string
  controls?: [control]
  where:
    - area is the layout area this region fills
    - view is the path, from the UX map's folder, of the view component the region draws; a screen's set of views is what makes it one screen
    - controls appear from mockup onward
  rules:

control:
  fidelity: mockup
  identity: string
  name: string
  sequential_order: number
  belongsTo: region
  control_type: string
  label?: string
  bound_field?: string
  bound_property?: string
  states?: [string]
  shows?: [story]
  shows_scenarios?: [scenario | background]
  showsSteps?: [when | then]
  interactions?: [interaction]
  where:
    - control_type is the widget kind on the screen
    - bound_field is the expose() path the Story Demo reads the value the control shows from; it links nothing
    - bound_property is a link to the heading of the class whose property the control shows, the link's term the property's name
    - shows and shows_scenarios are the stories and scenarios this control serves, each a markdown link to its path; each one records shownOn this control
    - showsSteps are the steps of its interactions' pairs it shows itself, kept only by a map that is the knowledge graph's slice
    - interactions are the When→Then pairs this control sets off
  rules:
    - controls-match-interaction-decisions
    - interaction-names-are-unique
    - steps-reach-a-screen-through-pairs
    - shown-links-name-a-node
    - step-links-reach-a-step
    - brand-is-opt-in
    - stub-catalogue-honest

storyDemoControl:
  fidelity: mockup
  is: control
  boundField: property
  set_input?: string
  item_value?: string
  item_label?: string
  where:
    - the steps it runs are the When and Thens of the pairs its interactions carry out; an interaction whose trigger is "each item" runs for each item of a bound list
    - boundField is the property its bound_property links: the property of that name on the class read from the heading the link names
    - the When of its interaction's pair is the step Interactive runs
  rules:
    - story-demo-control-for-gwt
    - key-interactions-wired
    - shell-from-template
    - story-domain-js-imported

interaction:
  fidelity: mockup
  identity: string
  name: string
  sequential_order: number
  belongsTo: control | screen
  trigger?: string
  effect?: string
  destination?: screen
  step_pair?: string
  state?: string
  example_states?: string
  step_pair_broken?: string
  whenStep?: when
  thenSteps?: [then]
  where:
    - step_pair is the scenario's When→Then pair the interaction carries out, as every format writes it, {when, thens}, each a markdown link to the step's path
    - whenStep is the When that sets the interaction off, its trigger; thenSteps are the Thens that answer that When, an And or But continuing a Then among them, its effect; each records pairedOn this interaction
    - a When alone or a Then alone is never linked to an interaction; a pair whose steps are no When→Then pair links no step, and step_pair_broken says why
    - it belongs to the control that sets it off, or to its screen when no control does
    - state is where the screen is while its pair runs; example_states is each outline row's own, by the row's node id
  rules:
    - key-interactions-wired
    - controls-match-interaction-decisions
    - interaction-carries-a-whole-pair
    - step-links-reach-a-step

transition:
  fidelity: ia
  identity: string
  name: string
  belongsTo: map
  from: screen
  to: screen
  trigger?: string
  nav_type?: string
  where:
    - from and to are screens on this map
    - nav_type is "Quick Action" | "top nav" | "drawer nav" | "secondary nav" | "action" | "system"
  rules:

contentType:
  fidelity: ia
  identity: string
  name: string
  belongsTo: map
  hierarchy?: string
  key_actions?: [string]
  where:
  rules:

navComponent:
  fidelity: ia
  identity: string
  name: string
  belongsTo: map
  ux_type?: string
  destinations?: [screen]
  where:
  rules:

uxContext:
  fidelity: ia
  identity: string
  name: string
  belongsTo: map
  notes?: [string]
  invariants?: [string]
  where:
    - a deferred epic stays here and off the screens
  rules:
    - in-scope-epics-only

ia — Decide what screens exist and how users move between them.

Use MCP tool: `ux-ia()`

mockup — Lock screens as runnable greybox — typed controls and key interactions.

Use MCP tool: `ux-mockup()`

front_end_code — Ship the product UI — production frontend talking to a real backend.

Use MCP tool: `ux-front-end-code()`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
