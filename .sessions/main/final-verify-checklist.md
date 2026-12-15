# Final verify checklist, card fc782c703c0f

The specs and checks every robot's report named, gathered from the card's earlier steps.

## Before the restart
- No live change log holds a removal in the old shape (before 202e139ec or 7d52fe62717c): checked 2026-12-10, the three live logs hold no removals.
- Reinstall (`python scripts/install.py --ide Claude`): strategic-robot and tactical-robot agents, explorer warnings field, ux-map and module toolsets, StepClientGenerated without editText, DDD set_dependencies tools gone, bot.set_kind.
- Rebuild the Story UI dist; render the design canvas again (its fixture still names edit_text).
- cdd.restart, then the person runs /reload-plugins.
- After: the BDD tools observation.rename / move_before / remove and the description.rename / context.rename overrides are served; give Bolt, Sparky, Scout, Gizmo their kinds and check the band draws them.

## Unit
- The whole unit tier once.
- Make fast: node_lines_spec "put the lines just after the other's" (117 ms), stories/rules/scenarios_spec "read back from graph.json" (144 ms).
- harness/graph/project_patterns_spec "whose folder is then deleted": rmtree denied on acme_domain_driven/practices/ddd/rules only in the main checkout; passes in a clean worktree. Find the lock.

## Heavy
- harness/graph: drawn_removal_budget_heavy_spec (new), graph_replay_heavy_spec, graph_build_heavy_spec, render_refresh_heavy_spec, render_saves_beside_source_heavy_spec, the heavy specs that switch a format off and on.
- stories: story_map_edits_through_graph_heavy_spec.
- keep-node-edit-in-change-log server_heavy (BDD move/removal/addition rows, one-second story rename, class renamed, member added, spec rename, screen.rename).
- ddd: domain_model_render_heavy, context_links_alignment_heavy (check .venv/Scripts/mamba.exe permission).
- bdd: describe_edit_heavy_spec (new), any heavy spec that renders, reads or edits BDD realizations or sketches.
- ux: drawio_node_edits_heavy_spec, drawio_ux_map_heavy_spec.
- space/kanban/story_ui_page_heavy_spec.py.
- tools/prompt_queue/prompt_queue_heavy_spec.py.
- installer_heavy_spec (strategic-robot.md, tactical-robot.md).

## Story tests (write-node-edit and others)
- write_node_edit_to_markdown: DDD add rows (root Order / value object Discount; repository OrderRepository / entity Shipment), OrderLine rename and reference rows, step rename and continuation rows, DDD move row, epic/story add rows, member rows by path, spec rename rows. Add: module rename row, "a value object moved before its aggregate root". Validate stories-scenarios on this file (answered still_running twice).
- write_node_edit_to_code: move rows, TypeScript rows and outline rows, Python story rename row, step and scenario moves, description as doc comment, card member stubbed in code, "A practice that cannot write code yet", spec rename rows, UX screen rows, aggregate and class renames (constructor parameter and return types), BDD realization removal rows with python off for development, removal rows. Add: constructor following a property rename and removal, a removed class leaving its code, a renamed DDD block reaching code references. Fix realization comments ("NamedLines.renamed(Screen.code_shapes)" -> Screen._view_renamed -> TypeScriptView.parse/render -> NodeLines.rendered_over).
- write_node_edit_to_drawio: story map rows, 6 bounded-context-map rows, UX screen scenario (fix its comment naming Screen.joined_cell_ids_renamed, now DrawnAgain), removal rows.
- write_node_edit_to_whiteboard: story map rows, 6 bounded-context-map rows, removal rows.
- write_node_edit_to_json.
- Add module.* to the node-edit story tests' TOOLSETS after the reinstall.

## E2E and Story UI
- The whole Story UI run (keep-node-edit-in-change-log ui spec, hand-actions, refuse-hand-edit, add-remove-and-rename-map-nodes with Buy Books moved first, specs that rename or remove a story in an increment, specs that delete .sessions between runs, every spec that calls startBoard), tests/story-actions.spec.ts.
- read-classes-in-class-boxes.story.ui_e2e_spec.py, ux/story-demo/story_demo_e2e_spec.py, render-file-as-a-page.story.ui_e2e_spec.py.
- tools/prompt_queue/prompt_queue_plugin_e2e_spec.py (register.test.tsx).

## Failures
Each goes to the robot that owns its area: Stories -> Bolt, harness/graph and Clean Engineering -> Sparky, DDD -> Dash, UX -> Pixel, BDD -> Byte, kanban -> Scout, prompt queue -> Gizmo.
