# UX — Procedural Guidance (mockup fidelity)

This guidance writes the greybox in the html format. In the claude_design format, follow the canvas guidance these instructions give (`claude_design.md` and `story_canvas.md`) in its place: the screens are prototype screens on the story canvas, not a Story Demo shell.

## How to build mockups

Mockups deepen IA regions into typed controls with key interactions, running inside the Story Demo shell:

1. **Ensure story/domain JS exists** — if Stories or CE haven't emitted JavaScript modules yet, run `transform` first. The mockup imports real domain modules, not UX-only adapters.
2. **Deepen regions with controls** — each IA region gets concrete control types: text input, dropdown, button, list, tabs.
3. **Wire GWT-bound controls** — controls that participate in story Given/When/Then use `StoryDemoControl` with `bound_field` (the expose path), `bound_property` (a link to the heading of the class whose property it shows, the property's name as the link's term) and the interactions it sets off, each carrying out one When→Then pair: its When and the Thens that answer it, each a markdown link whose text is the step's key and whose target is its scenario's path and the step's place there, `#sell-books/fill-cart/add-book-to-cart/add-one-book/step-2`. Write one interaction per pair, on the control that sets it off or on the screen when no control does, and never link a step on its own: a pair that is no When→Then pair, or a step linked alone, stops the read. The graph follows each link to the Stories step, and the Story Demo runs the pair's steps by those paths, never one whose kind and words match. The Story Demo plays a story and a scenario by identity too: it reads the `// id:` comment on each `story(`, `shareStory(` and `scenario(` line of a linked story module, by its place in the module, and opens the one whose identity the explorer tree names, never one by its name; a story module without those comments plays nothing from the explorer. This generates `data-story-steps` attributes for the Story Demo explorer.
4. **Say what each screen and control serves** — give every screen and every control the stories, scenarios, and steps a person does or sees there, each as a markdown link to where it is written (`ux.md`, mockup, Guidance). The whiteboard and the drawing show them, and the knowledge graph joins the screen or control to each one.
5. **One page per screen, put together from its views** — each screen of the UX map (one combination of views, `screen-is-a-combination-of-views` in `ux.md`) is one page, each view drawn by its own component, and a story's scenarios move that page through its states (`build-as-the-app-is-built`). A page per story or per step draws copies of one screen that drift apart.
6. **Match the IA scope** — screens and `data-goto` targets follow the in-scope epics on the IA. A deferred epic in `ux-context.md` does not get screens, stories, or buttons on the mockup.

## Interactive controls thinking

For controls that take user input or display dynamic data:

- **Number/quantity inputs** → `data-input-field`
- **Bound lists** → `data-bound-list` + `data-bound-field` (expose path) + optional `data-item-story-steps`
- **Don't bake product words into the template** — "catalog," "cart" are bound_field paths and story language, not template tokens.

## Branding is opt-in

Default output is greybox — functional, no branding. Add brand/CSS only when:
- The user explicitly asks for it, or
- Brand tokens already exist in the workspace

When branding is active, use the matching `specifications/` folder (e.g. `specifications/abd-works/`). Don't invent brand tokens.

## Stub catalogue honesty

Every faked behavior must be explicitly listed. No silent pretence of production services. If the mockup stubs a payment gateway, that's documented in the HTML or a companion note.

## Shell layout is fixed

Product mockup on the LEFT (`#story-demo-frame`). Explorer on the RIGHT (`#explorer-frame`). `data-goto` navigates between product screens. Don't rebuild the shell — use `mockup_shell.html` and fill screens/controls on the model.
