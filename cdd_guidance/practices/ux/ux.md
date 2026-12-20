## Overview

UX maps how users see and act on the product: screens, regions, controls, and the transitions between them. Deepen from information architecture to a runnable greybox, then to the shipping frontend. Each fidelity adds artifacts; it does not invent detail from a later one.

## Guidance

**Canonical model.** Reuse `UxMap` → `Screen` → `Region` → `Control` → `Interaction`, plus `Transition`, `ContentType`, and `NavComponent` on the map. Optional `UxContext` holds notes and invariants that are not visible on screens. Do not invent a second page or control model in freehand HTML.

**Primary path.** Start from grill and sketch. Draw information architecture in drawio, deepen to html mockups, then ship real frontend at **front_end_code**. Markdown is optional context (thinking, invariants, interaction notes), not the main artifact. Channels are drawio, html, markdown, json, and claude_artifact, a board in Claude: a Claude Whiteboard board at **ia** and the Claude Design canvas at **mockup** — peers at the same fidelity; `transform` moves sideways. The html channel deepens in place: interactions and optional brand at **mockup**, production UI at **front_end_code**. Templates for generate live under `templates/`. Scanners read the canonical model, never file syntax.

**Layout (mirror Stories; colocated):**

```
sandbox/<epic>/
  ux-map.json                              <- canonical model (optional peer)
  <screen>.html                           <- mockup+ (one page per screen: one combination of views, put together from its views)
  <sub-epic>/…_stories.py|.js
  .context/
    information-architecture.drawio        <- ia (drawio-ux CLI: Detailed IA + Site Map)
    information-architecture.whiteboard    <- ia, the same map as a Claude Whiteboard board
    <name>.drawio                          <- mockup+ diagram: the screens, controls, and the stories each serves
    ux-sketch.md                           <- scratch sketch
    ux-context.md                          <- optional notes/invariants
```

Sketch and context markdown stay in `.context/`. Story and object-model JS stay where Stories and Clean Engineering emit them; HTML imports those modules. `UxMap.story_references` and `object_references` store **paths** to those artifacts. If they are missing, render them to `javascript` through that practice (`ensure_javascript`).

**Story Demo (mockup+).** Generated HTML uses `templates/html/mockup_shell.html` — product screens **LEFT**, story explorer **RIGHT**. `story-demo/mount-generated-mockup.js` loads `create{Story}Story` exports, runs `PlayDualRunner`, and paints the explorer. Serve from the **repo root** so `/practices/...` imports resolve. Worked example: `practices/ux/_examples/manage-customer-orders/`.

**Controls.** `ux_model.Control` is vanilla. Controls that bind to GWT steps are `StoryDemoControl` (`bound_field` + `bound_property`, and the interactions it sets off, each carrying out one When→Then pair whose steps are links to their paths: `[Story › Scenario › step](#sell-books/fill-cart/add-book-to-cart/add-one-book/step-2)`, its scenario's path and the step's place there, an And or But under the step it continues. The steps it runs are its interactions' pairs; the Story Demo gives each running step the path the explorer tree carries and runs the step that path names, so a step is never matched by its kind and words); HTML emits `data-bound-field` / `data-story-steps`, the steps written from those pairs. `bound_field` is only the expose() path the Story Demo reads; the knowledge graph joins the control to the domain property it shows through `bound_property` alone, a link to the heading of the property's class whose term is the property's name, `[title](../.context/domain-model.md#book-aggregate-root-entity)`, so a path or a name never picks a property. Interactive extras (`set_input`, `item_value`, `item_label`, and an interaction whose trigger is `each item`, the pair each item of a list runs) emit `data-input-field` on number/quantity and `data-bound-list` on list hosts. Do not bake product words (catalog, cart) into the template — those are bound_field paths and story language only.

**Specifications (layouts).** `specifications/` holds ready-to-adapt screen templates, one sibling folder per style:

- `specifications/generic/` — **default.** One `.md` ASCII reference + one `.drawio` XML fragment per layout (43 patterns). No brand.
- `specifications/abd-works/` — the same layouts as brand-styled HTML sharing `abd-works-brand.css`. Use this folder when the screen needs the abd.works brand (`brand-is-opt-in`).
- Add further sibling folders for other brands the same way; each folder stays self-contained.

Before drawing a screen's artboard in the design canvas, drawio regions, or brand-layer html, open the matching file in the folder that applies (`generic/` unless a brand is asked for or already established), read its areas, and adapt that file. Do not draw from scratch when a specification already covers the shape. `Screen.apply_layout(layout_id)` records the layout name; append real `Region`s from the areas you just read.

**Fidelities.**

| Fidelity | Default format | Output |
|---|---|---|
| **ia** | drawio | Site map + per-screen regions/nav, drawn as a diagram: the draw.io file and the whiteboard beside it (html optional via transform) |
| **mockup** | html | Wired greybox; one HTML page per screen, each screen one combination of views (`screen-is-a-combination-of-views`); the diagram (a draw.io file in the epic's `.context` and the Claude Design canvas, picked together) shows the stories each screen and control serves |
| **front_end_code** | typescript | Production UI wired to a real backend; a view renders between typescript and javascript |

## Shared rules

```yaml
alwaysApply: false
globs: "**/*-sketch.md"
```

Whenever you name screens, attach stories, or import domain terms on the UX surface, or change later UI work that forces that vocabulary to move. Follow these rules.

- **`screen-is-a-combination-of-views`** — A screen is one unique combination of views (the panes or regions a page composes), not a story and not a step. The same views at another step are a state of that screen, kept on the interaction that carries that step's When→Then pair, never a new screen. Views the person turns on or off, opens beside, stacks or rearranges on one page, such as the panes of a workspace or a dashboard opened beside them, belong to that page's one screen: its regions hold every view the page can show, and each interaction's state says which are on, so a different set of panes on the same page is a state, never another screen. Another screen is another page the app goes to: another window or route, or a tab that swaps the views shown, which shares chrome via `chrome_of`. An outline whose examples lay the page out differently keeps each example's layout as that example's own state on the same interaction. Splitting one page into a screen per story, per step or per set of panes draws copies of one page that drift apart and no longer act like the app. Each region links the view component it draws by its path from the UX map's folder (its `view`, set with `region.edit_field`), so screens are compared by the views they link, never by the regions' names, which two different views can share. Once any region links its view, every screen has regions and each links its view, because a screen with none draws no views to be compared by. {{decided.screen_is_a_combination_of_views}}
- **`story-is-a-user-goal`** — A story is a meaningful goal the user reaches, not a screen or a page; each user-facing When→Then pair in its scenarios is one interaction on a screen. Its scenarios move one screen through its states, one interaction at a time, or across screens only where the set of views changes. Mapping a story or a step to a screen of its own splits the app along the story map instead of along what the user sees.
- **`build-as-the-app-is-built`** — At mockup and after, build the prototype the way the product is built and the way the canvas works: one page put together from its views, each view drawn by its own component, the page's state set by the story explorer's steps. A copy of the page per story, or a hand-drawn scene per step, shows nothing about how the real app behaves.
- **`screen-story-budget`** — ~4 user stories per screen while screens are still named areas; more signals missed decomposition. A screen whose regions link the views they draw is one combination of views, which every story using those views shows, so it has no budget: how many stories share a combination says nothing about whether it was broken down. {{decided.screen_story_budget}}
- **`screen-names-use-domain-terms`** — Screen labels trace to domain language when it exists. {{decided.screen_names_use_domain_terms}}
- **`ia-named-regions-only`** — At IA, regions are named areas; no control detail yet.
- **`story-domain-js-imported`** — At mockup+, when practices/stories/domain exist, JS modules are present (transform if needed) and imported by the html surface; import the real modules rather than inventing a UX-only adapter shape.

---

## Fidelities

### ia

```yaml
title: Information architecture
short_title: Info architecture
current: json
stage: discovery
default_master: diagram
outputs:
  drawio: "{epic}/.context/information-architecture.drawio"
  claude_artifact: "{epic}/.context/information-architecture.whiteboard"
  markdown: "{epic}/.context/ux-context.md"
  json: ["{epic}/ux-map.json", "ux/ux.json"]
example: "model/_examples/trip/ordering-ux-map.json"
leaves_out:
  drawio: "the map's name, scope, notes, invariants, position settings and references; a screen's description, inactive tabs, image and prototype; a region's view; a control's states, interactions, bound field and story steps, and the steps a screen shows itself in a map kept as the knowledge graph's slice, so a Story Demo control reads back as a plain control. They stay in ux-map.json"
  claude_artifact: "a screen's layout, and the map's scope, notes, invariants, position settings and references; a screen's description, inactive tabs, the screen whose chrome it shares, image and prototype; a region's view; a control's label, states, interactions, bound field and story steps, and the steps a screen shows itself in a map kept as the knowledge graph's slice; content types and navigation components. They stay in ux-map.json"
  markdown: "everything but the map's scope, notes and invariants. ux-context.md is the map's context, and the screens stay in ux-map.json and the drawing"
```

#### Overview

Decide what screens exist and how users move between them.

#### Scope

Ask these before writing anything at this fidelity, then say back in plain English what you understood and wait for the person's yes, because work started without its context is work thrown away.

- Ask what the work is trying to accomplish for the person using the screens, in a sentence.
- Ask where their journey starts and ends, and whose journey it is.
- Ask which screens already exist and which are new, so existing screens are extended rather than drawn again.
- Ask which other screens or apps the change touches.

#### Sketch

- Ask what journey this person is on, from the moment they start until the outcome is done.
- Ask what the major steps of that journey are.
- At each step, ask what they have accomplished that they had not accomplished before.
- Ask which actions and which information belong together at that step, because the person uses them as one piece of work.
- Ask what they leave behind when they move to the next step, and what they carry with them.
- From those answers, write the places they work, what each place groups together, and how the journey moves between them.
- Do not ask the user to name screens or draw the map.

#### Guidance

Screens, layouts, named regions, transitions, nav components, content types. Story names and domain terms attach as traces. Optional `ux-context.md` for invariants not on the canvas. No control types, no interaction JS, no brand.

Link each story to the screen it shows with a `shownOn` edge — on the story, a scenario, or a step, at the highest level that is true — so the Claude Design story map and explorer show the right screen. Follow `model/claude_design/claude_design.md` and `model/claude_design/story_canvas.md`.

#### Scaffold

**When scaffolding only** (`/partition` or a names-only first cut — not full generate at this fidelity): follow this subsection. Do not use ### Rules below, ## Sketching, or ## Templates. **Stop reading this skill when scaffolding.**

Rough screen index for a **partition** pass or first cut — screen names in domain/user language plus interactions and transitions (**list only**). No drawio regions, no mockup controls, no brand.

Key rules: `screen-is-a-combination-of-views` — one screen entry per unique combination of views, its other steps as states of it; `screen-names-use-domain-terms` — name screens in user/domain language, never technical or chapter labels; `screen-story-budget` — about four stories on a screen whose regions link no views yet.

- Screens, layouts, named regions, transitions, nav components, content types.
- Story names and domain terms attached as traces (from story/domain JS or sources). Write each domain term as a markdown link to its class's heading in the domain model, `[Book](../.context/domain-model.md#book-entity)`: the graph follows that link to the class, and a term written without one links to no class, though a class has its name.
- Optional `ux-context.md` for invariants / notes not on the canvas.
- No control types, no interaction JS, no brand.

#### Rules

```yaml
alwaysApply: false
globs: "**/*.drawio,**/ux-context.md,**/*-sketch.md"
```

Whenever you decide which screens exist and how users move between them, or change mockups or shipping UI that forces that structure to move. Follow these rules.

If this change will not stay here, follow `practices/ux.mdc`.

- **`screen-is-a-combination-of-views`** / **`story-is-a-user-goal`** / **`screen-story-budget`** / **`ia-named-regions-only`** — as above.
- **`system-stories-group-with-visible-trigger`** — System stories group with the closest user-visible screen.
- **`in-scope-epics-only`** — Screens come from story-map epics this map covers. A deferred epic in `ux-context.md` stays off the IA and the mockup.

---

### mockup

```yaml
current: json
stage: specification
default_master: diagram
outputs:
  html: "{epic}/{screen}.html"
  drawio: "{epic}/.context/{screen}.drawio"
  claude_artifact: "design-canvas/{version}/project/canvas.json"
example: "model/_examples/trip/ordering-ux-map.json"
leaves_out:
  drawio: "the map's name, scope, notes, invariants, position settings and references; a screen's description, inactive tabs, image and prototype; a region's view; a control's states, interactions, bound field and story steps, and the steps a screen shows itself in a map kept as the knowledge graph's slice, so a Story Demo control reads back as a plain control. They stay in the mockup's HTML"
```

#### Overview

Lock screens as runnable greybox — typed controls and key interactions.

**In Claude Design, the canvas is the default.** When the session runs in Claude Design, generate this fidelity with `format=claude_artifact` unless the person names another format: the screens become prototype screens on a Claude Design canvas with the story explorer (step 10), not greybox html, which a Claude Design session cannot show. Before designing a canvas, look for an existing one in context (the UX root's `design-canvas/`, and `.dc.html` artboards and canvas links in the `.context/` of the modules the work touches) and update it; design a new canvas only when none exists or the person asks for one.

Rendering the html mockup to `claude_artifact`, which this fidelity draws as the Claude Design canvas, writes one prototype page for each screen, `screens/<slug>.dc.html`, each a mockup page of that screen, and `canvas.json` placing each on a canvas page of its own, into the canvas version being prepared in the UX practice's root (`<ux root>/design-canvas/version-N/project/`): the latest while it is unpublished, the first when there is none. A published version is refused, because people edit it; ask the person, then start the next version. Rendering `canvas.json` back to html answers the same mockup, so the html and the canvas stay one map.

#### Scope

Ask these before writing anything at this fidelity, then say back in plain English what you understood and wait for the person's yes, because work started without its context is work thrown away.

- Ask which screens and stories the mockup is for.
- Ask how to reach the running product when the session does not know it, so each view a screen shows is found in the product and ported, not asked about or drawn again.
- Ask which other screens show the same information.

#### Sketch

Ask what the person does on this screen to accomplish the outcome, and what they need to see there. Write the controls from those answers.

#### Guidance

**Say which stories each screen and each control serves.** A screen or a control serves a story, a scenario, or a step when a person does or sees that part of the story there. Write each one as a markdown link whose text names it and whose target is `#` and the node's path on the story map, so the knowledge graph follows the link to exactly that story, scenario, or step instead of guessing from a name that two stories may share. A node's path is the kebab-case name of each level from the top of the story map down to it, joined by `/`:

- a story: `[Add Book To Cart](#sell-books/fill-cart/add-book-to-cart)`, the path of its epics and its own name;
- a scenario: `[Add Book To Cart › Add one book](#sell-books/fill-cart/add-book-to-cart/add-one-book)`, its story's name, then ` › `, then its own, linked to its story's path and its own name;
- a step: `[Add Book To Cart › Add one book › the Customer adds 2 copies](#sell-books/fill-cart/add-book-to-cart/add-one-book/step-2)`, the same with the step's text last, linked to its scenario's path and then its place there, `step-` and its number counted from 1 among the scenario's Given, When and Then steps, and an And or But by its place under the step it continues (`…/add-one-book/step-1/step-1`), since a step is named by its place, not its words.

A link always names a path, so it finds its node by where the node is, never by matching its words: a bare name or key, or a link to a file's heading, is refused, naming the link, and so is a step link that names no step of its scenario. A path no node is at is kept on the map and reported with the file and line that write it, so the map is mended rather than joined to a story with the same words. When a story, scenario, or step is renamed or moved, its path changes, so rename and move it with the Stories tools, which rewrite every link to it. A Then added, chained, removed or given another keyword changes which Thens answer a When, so the Stories tools pair each interaction whose When is in that scenario again with every Then that answers it; an interaction whose When is gone, or answered by no Then, is kept as written and reported by `interaction-carries-a-whole-pair`.

Every format keeps the story and scenario links. In the UX map's JSON they are `shows` and `shows_scenarios` on a screen and on a control, the model's own names. On the whiteboard a screen's card and each control's card list them under `Stories:` and `Scenarios:`, separated by ` · `; a person can add or change a line on a card and the next read takes it. The drawio drawing lists the same under each screen, one line for the screen and one line for each control (`Add To Cart › Quantity serves scenarios: …`). A step is never one of these links: a `step_keys` or `step_states` field, or a `Steps:` line, stops the read (`StepServedAlone`), because a step reaches a screen only in an interaction's pair. The drawing and the whiteboard show screens, regions, controls with their types, transitions, and these links; the drawing also keeps, beside each control's label, its name where the two differ, so the callout's `Region › Control` lines find it again. They hold no state, interaction, bound field, story step, or description, which stay in the html and the JSON.

**Make every When→Then pair the screen carries out one interaction.** An interaction is one action of a scenario on the screen: the When step that sets it off is its trigger, and the Then steps that answer that When, with each And or But under them, are its effect. Write the pair on the interaction as one link, its When and its Thens together, each a step link to its path as above: `"pair": {"when": "[Add Book To Cart › Add one book › the Customer adds 2 copies](#sell-books/fill-cart/add-book-to-cart/add-one-book/step-2)", "thens": ["[Add Book To Cart › Add one book › the cart holds 2 copies](#sell-books/fill-cart/add-book-to-cart/add-one-book/step-3)", "[Add Book To Cart › Add one book › the total is twice the price](#sell-books/fill-cart/add-book-to-cart/add-one-book/step-3/step-1)"]}` in the UX map's JSON, which the html and the Claude Design canvas carry. Never link a When or a Then to an interaction alone, and never link a step to a screen or a control on its own: the pair is the only way a scenario's steps reach the UX. A map kept as the knowledge graph's slice may also say which steps of those pairs a screen or a control shows itself (its `showsSteps` links): add, take out and change each with `link`, `unlink` and `relink`, by the relation and the step's path, once an interaction carries the step out. A pair missing its When or its Thens is refused, and so is a pair whose When is not a When, whose Thens answer another When, that leaves out a Then of its When, or whose link reaches no step: the read stops with `NoStepPair`, naming the file and line of the interaction and why, because half an action tells the reader neither what the person did nor what they saw. Put the interaction on the control that sets it off, or on the screen itself (`"interactions"` on the screen) when no control does, such as a page that opens. Keep on the interaction where the screen is while its pair runs, `"state": {"page": "plans"}`, with `"examples": {"<row's node id>": {...}}` for an outline row that differs; the screen's own `state` is where it opens for its story. The knowledge graph follows the pair into `when` and `thens` edges from the interaction, each step recording `pairedOn` the interaction. A Given is never paired: it reaches the screen through its scenario's link.

Steps 1–9 write the greybox in the html format; in the claude_artifact format, follow step 10 and the canvas guidance these instructions give (`claude_design.md` and `story_canvas.md`) in their place.

1. Ensure story/domain JS via Stories / CE `transform` when missing (`ensure_javascript`).
2. Deepen regions with typed controls, states, and interactions, each interaction linked to the When→Then pair it carries out.
3. For each control that participates in a story Given/When/Then (emphasize in Play, or run When in Interactive), use **`StoryDemoControl`** with:
   - `bound_field` — expose() path to display (or list array path on `bound-list`); it links nothing in the graph
   - `bound_property` — the domain property the control shows, as a link to its class's heading with the property's name as the link's term, `[title](../.context/domain-model.md#book-aggregate-root-entity)`; every UX format keeps it, and the graph follows it to the property, so the control's `bound_property` edge is right however the expose path is spelled
   - `interactions` — each the When→Then pair the control carries out, as above; the steps the Story Demo runs and emphasizes are those pairs' steps
   - Interactive lists: `control_type: bound-list`, one interaction with trigger `each item` whose pair is the When each item runs (not per-row labels), `set_input` for the pick key; stories use `input(...)` / `session(...)`
4. Prefer **model → `HtmlUxMap.render`** (fills `mockup_shell.html`). AI should not rebuild a one-off shell; fill screens/controls on the model.
5. Shell layout is fixed: product mockup **LEFT** (`#story-demo-frame`); explorer **RIGHT** (`#explorer-frame` — Play next / Reset / step tree). `data-goto` still navigates between product screens.
6. Story modules must export `create{Story}Story(mode)` loadable in the browser for Play (no `node:test` import on that path — use story-test-core / a demo export if needed).
7. Optional context md for notes not visible on screen.
8. **Optional — branding (off by default).** Apply a css / design-tokens / brand layer only when **one of these is true**:
   - The user explicitly asks for brand at this step, or
   - Brand/css tokens already exist somewhere in the workspace (check before deciding).
   Do not invent brand. When active, pick the sibling folder under `specifications/` for the brand that applies (e.g. `specifications/abd-works/`) and start from its matching page rather than inventing tokens; if no named brand applies, `specifications/generic/` (no brand layer) is the default. Fall back to whatever brand/css tokens already exist in the workspace when neither covers it. Add a thin css layer to the greybox html; keep the Story Demo shell fully functional. Brand applied here carries forward to **front_end_code** automatically — do not re-apply.
9. Document every faked behaviour explicitly — list all stubs; no silent pretence of production services.
10. **Claude Design channel.** When the session runs in Claude Design, use `format=claude_artifact` by default. First look for an existing canvas in context and update it rather than designing a new one (`model/claude_design/story_canvas.md` `update-the-existing-canvas`). Then check that the stack pattern the session overlays builds canvas fixtures (a pattern with `canvas_fixtures`, such as `lern_domain_driven`), before writing a screen or a `ux.json`: the render stops with `FixturesNotBuilt` without one, and a screen built while it stops is drawn by hand, which the person then has to throw away. When no overlaid pattern builds them, stop and ask the person how to go on, naming the choices: overlay the project's stack pattern that builds them, add a fixtures builder to the project's pattern, or, only when they agree, write per-scenario states by hand (`stop-when-fixtures-fail`). Build each screen of the UX map as a prototype screen on the canvas instead of a greybox (`StoryScreen`): the product's own markup and stylesheets, data from the stories' fixtures, real domain logic, the shared fixture bar, and controls a person clicks freely, whatever step the story explorer has chosen, while choosing a step sets the screen to it. Before drawing a screen, open the running product (`app.open`) and list each view the screen shows with the source file that draws it; port each view the product has, by mounting its production view, taking its page from the app, or porting its Claude Design component, and write from scratch only a view the product does not have yet (`views-found-in-the-running-app` in `story_canvas.md`). Never use a screenshot as a screen (`real-screens-not-screenshots`). When the fixtures bundle or the domain bundle cannot be built, say so and stop (`stop-when-fixtures-fail`). Walk the version's screens before publishing it (`walk-before-publish`). Name on the UX map in `ux.json` what the screens are drawn with (its theme, the prototype screen, the production views and the view each screen mounts), then render the canvas in one call with the UX practice's `render_story_canvas` operation, which reads the story map and the UX map from the session's knowledge graph, builds the fixtures, writes the screens, renders into the working version, and writes the walk. Follow the Prototype screens and Steps of `story_canvas.md`, given in full with these instructions when the format is claude_artifact.

#### Scaffold

**When scaffolding only** (`/partition` or a names-only first cut, not full generation at this fidelity), follow this subsection. Do not use the Guidance or Rules below.

Rough mockup index for a **partition** pass or first cut — each screen of the screen index with its regions and the controls the source names in each, and the interaction each control starts. No layout, styling, or brand yet.

#### Rules

```yaml
alwaysApply: false
globs: "**/*.html,**/*mockup*,**/*-sketch.md"
```

Whenever you place controls and wire story steps on a greybox, or change shipping UI that those mockups support. Follow these rules.

If this change will not stay here, follow `practices/ux/ux-ia.mdc`.

- **`controls-match-interaction-decisions`** — Exact control types; no invented affordances.
- **`key-interactions-wired`** — Nav/tabs via `data-goto` / interactions; story tracing via Story Demo mount (not bespoke product stubs).
- **`story-demo-control-for-gwt`** — GWT-bound controls are `StoryDemoControl` in the model so HTML gets `data-story-steps`.
- **`shell-from-template`** — In the html format, use `mockup_shell.html` / render channel; do not drop the explorer when generating screens. In the claude_artifact format the story explorer is the canvas's own (`story_canvas.md`).
- **`explorer-is-also-a-window`** — The story explorer is a user interface as well as a rendered design canvas: model and build one pane view that wraps the explorer under the Guidance Panel and is handed the Session's generated client: it keeps the story, scenario and step the reader selects on the Session (`Session.select`) and moves the explorer to the selection the parent pane kept there, so no state of its own lives in the page. The rendered canvas and the pane then draw the same explorer, and only the pane view knows about the other panes; an explorer built only into the canvas can never follow the Knowledge Graph or the Story UI, so the person picks the same story twice and the two views drift apart.
- **`in-scope-epics-only`** — Screens and `data-goto` targets follow the in-scope epics. A deferred epic in `ux-context.md` does not get screens or buttons. On a Claude Design story canvas, always link the increment or the in-scope epics by their paths in the UX map's `scope` (`[Increment](#increments/increment-name)` or `[Epic](#epic-path)` in `ux.json`, written with `ux-map.edit_field`, field `scope`), so the canvas draws only their stories and opens on them and their thumbnails; a whole repository's story map puts them far off-screen and makes the canvas too large to publish, so a render with no scope link stops.
- **`brand-is-opt-in`** — Do not add css / design tokens / brand unless asked or pre-existing. Greybox is the default output. When a project opts in, record it on the UX map, where the render reads it: the theme every screen is drawn in (`theme`) and the stylesheet of its design tokens (`theme_tokens`), set with `ux-map.edit_field`. An opt-in kept anywhere else, such as a brief, never reaches the render.
- **`stub-catalogue-honest`** — Every faked behaviour is listed in the html or a companion context note.
- **`screen-is-a-prototype`** — On a Claude Design story canvas, each screen's artboard is the prototype's own screen, ported with its markup, components and logic, because a screenshot shows one moment and cannot follow the scenario the explorer selects. {{decided.screen_is_a_prototype}}
- **`screen-follows-scenario`** — Each screen artboard declares `story`, `scenario`, `step` and `go` in its `data-props`, and its logic reads `props.scenario` and `props.step` (and `props.stepIndex`, the step group's position, where a scenario has more than one action), so the screen shows the state of the step the reader picks instead of one state for the whole story. {{decided.screen_follows_scenario}}
- **`every-scenario-has-a-state`** — Every When of each scenario a screen shows sets off an interaction that carries out its When→Then pair and keeps where the screen is while it runs (its state, or an outline example's own), found by the pair's path and never by the scenario's name, so each action changes the screen and no scenario opens on another scenario's data. The scenarios are those the screen shows and every scenario of each story it shows, reached through the graph's links, and each one with a When no interaction carries is reported on its own with those Whens. Words written on the screen are no state, and neither is a state whose act is `none`. A scenario another screen shows is that screen's to carry. {{decided.every_scenario_has_a_state}}
- **`every-scenario-of-a-shown-story-reaches-a-screen`** — When a screen shows only some scenarios of a story, every other scenario of that story shows on a screen too, through another screen that shows it or a screen that shows the whole story, so no scenario of a story on the canvas is left with no screen to play on. {{decided.every_scenario_of_a_shown_story_reaches_a_screen}}
- **`every-scenario-in-scope-reaches-a-screen`** — Every scenario of the stories the canvas draws, those the UX map's `scope` reaches, shows on a screen, through a screen or control that shows it or its story, so the story explorer has a screen to play it on; a story no screen shows is reported scenario by scenario, each by its path, and a story a screen shows part of is left to `every-scenario-of-a-shown-story-reaches-a-screen`. A scenario the explorer lists with no screen shows the reader nothing when they pick it. {{decided.every_scenario_in_scope_reaches_a_screen}}
- **`interaction-carries-a-whole-pair`** — Each interaction in the UX map carries out one whole When→Then pair of a scenario: the When that sets it off and every Then that answers it, an And or But continuing a Then among them. A pair that leaves out a Then, links a step that is not there, or links steps that are no pair is reported on the interaction with its file, line and why, and none of its steps is linked; set the pair again with `screen.set_interaction_pair` or `control.set_interaction_pair`, because a step added to a scenario changes which Thens its When has. {{decided.interaction_carries_a_whole_pair}}
- **`interaction-names-are-unique`** — The interactions of a screen or a control each have a name of their own, compared as their paths write them. `new_interaction` refuses a name already taken, and this rule reports the names interactions written before that share, because a tool that names an interaction by its name cannot tell which of them is meant. Take each out by the path of the When that sets it off (`remove_interaction`) and put it back under its own name (`new_interaction`). {{decided.interaction_names_are_unique}}
- **`steps-reach-a-screen-through-pairs`** — A scenario's steps reach a screen or a control only through the When→Then pair an interaction carries out. An old UX map record that still links steps on their own (`step_keys`, `step_states`, `story_steps`, `item_story_steps`) is read rather than refused, so one old record never stops the whole map, and every call into the project, from reading; this rule reports each such field with how many steps it holds. Add each When and its Thens as an interaction (`new_interaction`), then take the field out (`remove_steps_served_alone`), or clean one stale step link without the rest of its field (`remove_step_served_alone`, `relink_step_served_alone`). `link` holds to this too: by `showsSteps` it links a screen or a control to a step only once an interaction of it carries the step out, and only in a map kept as the knowledge graph's slice. {{decided.steps_reach_a_screen_through_pairs}}
- **`shown-links-name-a-node`** — Each story and scenario link a screen or a control shows (`shows`, `shows_scenarios`) names a node of its kind on the story map by its path. A link a rename or a move left on an old path, or one whose slug is spelled another way, links nothing on the graph and would otherwise stay out of sight; this rule reports it, and a link that names no path at all (a bare key, a link to a file, a path carrying a second anchor) too. A scenario link reaches a scenario or a background, never an outline's example. Point it at the right path (`relink`, by the relation `shows` or `shows_scenarios`), which refuses a path that names nothing and keeps one link to each path, or take it out (`unlink`). {{decided.shown_links_name_a_node}}
- **`step-links-reach-a-step`** — Each link of a UX map kept as the knowledge graph's slice to a step, an interaction's When or Then or a step a screen or a control shows itself (`showsSteps`), names a step the graph holds. A step's id carries a checksum of its words, so rewording the step leaves a link written before on an old id; a read matches it again by the step's path its edge keeps, and keeps it stale under its old id when the edge keeps no path, as edges written before step paths do, or no step is at that path now. This rule reports each stale link on the node it is from, with why no step matched it. Point it at the step now at its place in the same scenario (`ux-map.relink_stale_step`, naming the old id and the place, such as `step-2`), which finds the step by its path and never by its words, and links an interaction's pair again once none of its links is stale; or take a shown step's link out, named by that old id (`screen.unlink`, `control.unlink`, by `showsSteps`). {{decided.step_links_reach_a_step}}
- **`state-is-the-screen-not-the-steps`** — A scenario's state is the product screen as the step leaves it: the controls, icons, lists and messages the Then describes, drawn in the screen's own regions, such as the chat bar's status row showing the failure icon in red beside the app icons. Never write the scenario's step sentences into a pane as the state: that reads the scenario back to the reader, shows nothing of the product, and passes the walk only because the walk looks for the step's words on screen.
- **`scenario-listed-once`** — The canvas's story explorer lists each scenario once under its story; read each story's scenario file once when rendering the canvas, because a scenario listed twice makes the reader walk it twice and splits comments between the copies. {{decided.scenario_listed_once}}
- **`screen-files-from-production`** — Every file a canvas screen loads (its scripts, its stylesheets, the artboards it draws through `dc-import`, and what those load) is a copy of the product's own code, or a converted copy of it, recorded with its source in the version's `screen-sources.json`; a file copied from the UX practice's folder, where prototypes live, or one nobody recorded, is reported by name with its source, because a screen built on prototype code shows the reader a product that does not exist. A screen drawn from prototype code marks a story whose production view is not built yet, not something broken: building that view (the `ux-front-end-code` fidelity) and mounting it on the canvas clears it, and the prototype's files go once no screen loads them. {{decided.screen_files_from_production}}
- **`positions-hold-no-data`** — A screen's positions say only where the screen is: true or false, or one of the options the component's own data-props give that setting. Text, a number, or a value the component does not offer is example data, reported by screen, setting and scenario, because a value typed into a position shows the reader something the scenario's fixtures do not hold; name a setting in the UX map's `position_settings` (`ux.json`) only when it truly places the screen. {{decided.positions_hold_no_data}}
- **`colours-from-the-theme`** — Every colour a canvas screen draws with is one of the theme's design tokens, the stylesheet the UX map names as its `theme_tokens`. Each screen's artboard, each view it draws and the story explorer's page are read for the colours they write; a colour neither the tokens nor the practices hold is reported by page. Each practice declares the colour a session board draws its chips in, such as `#6BCB77` for Stories, and a canvas marks that practice's nodes in it, so those colours pass. A map that names no tokens holds its screens to no colours, and one whose tokens name no file is reported, because it checks nothing. A colour written outside the tokens drifts from the brand the person chose, as the guidance page did when it ignored the abd branding. {{decided.colours_from_the_theme}}

---

### front_end_code

```yaml
current: code
stage: implementation
default_master: code
outputs:
  typescript: "**/*View.tsx"
  javascript: "**/*View.jsx"
reviews_files_of: [ia, mockup]
example: "model/_examples/trip/CheckoutView.tsx"
leaves_out:
  javascript: "type annotations, interfaces and type imports. They stay in the .tsx view"
```

#### Overview

Ship the product UI — production frontend talking to a real backend.

#### Scope

Ask these before writing anything at this fidelity, then say back in plain English what you understood and wait for the person's yes, because work started without its context is work thrown away.

- Ask which screens and stories the code is for.
- Ask which views, components and adapters already exist for them, so they are reused.
- Ask which server operations the screens call.

#### Sketch

Ask what the person can complete here against the real product, what they see when it succeeds, and what they see when it fails. Write the working screen from those answers.

#### Guidance

- Replace mockup stubs with the real client (routing, state, API calls, auth as needed).
- Call CE **code**-fidelity backend / Production collaborators — not Fake factory or in-browser demo domain alone.
- Story Demo may still exist as a review/exploration shell; it is not the product UI at this fidelity.
- Carry IA vocabulary and control decisions forward; do not redecide screens under a new product name.
- A render onto a view file that is already there edits the file and loses none of its lines. A component both hold keeps its body, with the comments, types and helpers a person wrote. A prop, a hook, or a handler the source gained arrives in the file empty (a handler before what the component returns, a hook after the component's hooks, a prop beside its props). One the source lost stays where it is under a comment that says it is `no longer in the model`; move its body into the member that replaced it, then delete it and its comment. The render's result lists each kept member with the added ones that may have replaced it.
- A render onto a UX context, a drawing, or a whiteboard that is already there keeps what only that file holds. The UX context keeps every line a person wrote, with new invariants and notes added after its own. The whiteboard keeps each card, screen and note the mockup does not draw, each element where a person put it, and what a person wrote on a card. The drawing keeps each screen, region, control, transition, story and domain term only it showed, but is laid out again, so where a person moved a box and any shape of their own are not kept. A render of a drawing, a whiteboard or the UX context onto a `ux.json` that is already there keeps from it what that format leaves out (its `leaves_out`), such as the theme, the prototype screen, the production views and each screen's view, state, prototype and image, for each screen, region and control found again by its identity, so editing the map in a drawing and rendering it back loses none of what the story canvas draws with. `ux.json` gives every screen, region, control, interaction, transition, content type and nav component an identity the first time it is written, and the drawing and the whiteboard carry each one, so a screen or control renamed in any format keeps its facts. Nothing in a UX map is found by its name: a drawing or a whiteboard made before the map carried identities is drawn again whole from `ux.json` on its next render, each screen, region and control taking its identity there, and a screen drawn with no identity in a drawing that carries them is a new screen, even when it bears the name of one in `ux.json`.
- Write each view in one of the two formats and render it to the other when the project needs both (`render` with `format=javascript` from a `*View.tsx`, or `format=typescript` from a `*View.jsx`). To JavaScript the type annotations are dropped and the components, their props, and their handlers stay as written. To TypeScript the JavaScript is kept as it is, since no annotation can be known from it; add the types by hand. A view that declares an enum, a namespace, or a constructor parameter marked `private` or `readonly` is refused, because dropping the type would drop code the view runs; write those as plain values first.

#### Scaffold

**When scaffolding only** (`/partition` or a names-only first cut, not full generation at this fidelity), follow this subsection. Do not use the Guidance or Rules below.

Rough front-end index for a **partition** pass or first cut — each screen with the route and component files it becomes and the backend operations each control calls. No component bodies or styling yet.

#### Rules

```yaml
alwaysApply: false
globs: "**/*View.tsx,**/*View.ts,**/*View.jsx,**/*View.js,**/*-sketch.md"
```

Whenever you create, alter, or delete shipping UI or how it talks to the backend. Follow these rules.

If this change will not stay here, follow `practices/ux/ux-mockup.mdc`.

- **`node-tools-first`** — Make every change to the screens, regions, controls and interactions a view shows through UX's node tools, listed under this fidelity's Node tools, before writing a line by hand: a screen, region or control added, renamed, moved or removed (`ux-map.new_screen`, `screen.new_region`, `region.new_control`, `screen.rename`, `control.rename`, `control.move_under`, `control.remove`), a field such as a control's type or label (`control.edit_field`, `screen.edit_field`), a Story Demo control's bound property and a screen's domain terms, each a link to a heading of the domain model (`control.link` with `bound_property`, `screen.link` with `domain_terms`), each story, scenario or step a screen or control shows (`screen.link`, `screen.unlink`, `screen.relink`, one link a call, so send several in one `graph.batch`) and its interactions (`screen.new_interaction`, `control.set_interaction_pair`, `interaction.edit_field` for its trigger, effect and state, `interaction.link` for the screen it goes to, `interaction.move_under` another control); and a view class's members through Clean Engineering's node tools (`clean-engineering-code`). Write by hand only what no node tool writes, such as a view's markup and its event handlers' bodies. When no tool makes a change, or a tool fails or refuses, report the call as `mcp-fail-loud` says, then make that one change by hand. The UX map is what the design canvas and the stories' screens are drawn from, so a view changed by hand alone shows a screen the map does not know.
- **`real-frontend-not-mockup`** — Shipping UI is production frontend code, not the greybox Story Demo frame.
- **`real-backend-wired`** — Client talks to real services/persistence (CE **code**); no silent Fake path as the only path.
- **`upstream-decisions-carried`** — Layout and domain terms from earlier fidelities stay authoritative.

---

## Common mistakes still being made

Scratch pad — mistakes people still make against this practice. Each entry: the mistake, an example, what should have happened instead. (Disposition TBD.)

_No entries yet._

---
