---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Render Artifacts Into Other Formats <!-- id:ep-8l2qs1 -->

Story map: [Render Artifacts Into Other Formats](../../../../.context/story-map.md#e-render-artifacts-into-other-formats). Session release-1-2-fixes.

**Evidence mode.** Every scenario here is *Observed*: it holds for the Generate and Render actions today (`cdd_guidance/actions/generate`, `cdd_guidance/actions/render`, `harness/guidance_actions/guidance_actions.py`). They were written after exploratory testing round 1 (defects widget-01, 02, 06, 07, 09) showed the behaviour had no scenario.

### Domain terms

- ++slug++ — the word a call names a practice or a fidelity by, such as `stories` or `stories-story-map` (`PracticeSet.slugs`).
- ++guidance mapping++ — guidance sent as `{toolset, fidelity}`; its toolset names the practice by slug or by a `module:Class` ref (`GuidanceArgument`).
- ++saved file++ — the file a render to drawio, whiteboard or markdown saves beside its source (`RenderedFile`).
- ++session's root++ — the folder the session works in; a path a call names is read under it (`SessionFiles.from_root`).

> In steps: the bookshop project and its files are the examples below.

## Examples

### guidance a call names

| guidance | read as |
| --- | --- |
| ++stories-story-map++ | the story map fidelity of Stories |
| ++stories_story_map++ | no slug: underscores where the slug has hyphens |
| ++wibble-wobble++ | no slug |
| ++write the story map++ | prose, run once as text |
| ++{toolset: stories, fidelity: story_map}++ | the story map fidelity of Stories |
| ++{foo: bar}++ | a mapping that names no toolset |

### files of the bookshop project

| file | holds |
| --- | --- |
| ++.context/story-map.md++ | the story map: Sell Books, Take Orders, Place Order |
| ++.context/story-map.drawio++ | the story map's drawing, with Place Order moved by a person |
| ++.context/story-map.whiteboard++ | the story map's whiteboard |
| ++.context/returns.md++ | another story map: Manage Returns, Accept Return, Return Damaged Book |
| ++.context/empty.md++ | nothing |
| ++../outside/story-map.md++ | a story map in a folder beside the project |

## Story: Render Artifact Into Another Format <!-- id:st-6a28ca -->

### Evidence

| Source | Note |
|--------|------|
| `cdd_guidance/actions/render/render.py` `Render.render` | a render of paths "is saved beside the first path ... keeping the layout people gave a drawing already there" |
| `cdd_guidance/actions/validate/validate.py` `Validate.validate` | "A path that is not there, or not under the session's root, is refused" |
| Defects widget-06, widget-07, widget-09 | any markdown file's render replaced story-map.drawio; a path outside the project was rendered and saved there; a whiteboard file with no source failed with a traceback |

#### Scenario: Refuse to render an empty file <!-- id:sc-c1eaj7 -->

Observed.

*Given* ++.context/story-map.drawio++ holds the story map's drawing <!-- id:st-j2vph6 -->
  *And* ++.context/empty.md++ holds nothing <!-- id:st-wim2n7 -->
*When* Claude Code renders ++.context/empty.md++ to drawio at ++stories-story-map++ <!-- id:st-lgssi5 -->
*Then* the call is refused, naming ++.context/empty.md++ as empty <!-- id:st-ksmi5e -->
  *And* ++.context/story-map.drawio++ is as it was <!-- id:st-g0f1hn -->

#### Scenario: Refuse a path outside the session's root <!-- id:sc-157l6c -->

Observed.

*Given* ++../outside/story-map.md++ holds a story map in a folder beside the project <!-- id:st-7q8wyw -->
*When* Claude Code renders ++../outside/story-map.md++ to drawio at ++stories-story-map++ <!-- id:st-024zlq -->
*Then* ++../outside/story-map.md++ is refused as not under the session's root <!-- id:st-uwexfh -->
  *And* no drawing is saved beside ++../outside/story-map.md++ <!-- id:st-akypvu -->

#### Scenario: Read a file's format from its name when no source is named <!-- id:sc-8nlpyd -->

Observed.

*Given* ++.context/story-map.whiteboard++ holds the story map's whiteboard <!-- id:st-7r6mbj -->
*When* Claude Code renders ++.context/story-map.whiteboard++ to drawio at ++stories-story-map++, naming no source <!-- id:st-yj28xq -->
*Then* the saved file is ++.context/story-map.drawio++, which draws Place Order <!-- id:st-k3q15f -->

#### Scenario: Draw a thin slice as its increments <!-- id:sc-anfeq6 -->

Observed for what the drawing holds (`cdd_guidance/practices/stories/thin_slice_render_spec.py`), for drawio and whiteboard. Observed for the saved name (`harness/guidance/declared_outputs_spec.py`, `cdd_guidance/actions/render/render_saves_beside_source_heavy_spec.py`): `stories.md` declares `.context/thin-slice.drawio` and `.context/thin-slice.whiteboard` for the thin slice, and a file declared in an output named for what it holds is saved as the file that same output declares in the format (defects r3-sparky-01, widget-06).

*Given* ++.context/story-map.md++ holds the story map <!-- id:st-z0qfrh -->
  *And* `.context/thin-slice.md` holds two increments that name stories of the story map <!-- id:st-dai7nx -->
*When* Claude Code renders `.context/thin-slice.md` to drawio at ++stories-story-map++ <!-- id:st-tw2r6y -->
*Then* the drawing holds one lane for each increment, with the stories it delivers under their sub-epics <!-- id:st-p79loo -->
  *And* no heading of the thin slice is drawn as an epic <!-- id:st-eiibm5 -->
  *And* the saved file is `.context/thin-slice.drawio` <!-- id:st-3dfie9 -->
  *And* ++.context/story-map.drawio++ is as the person left it <!-- id:st-b0e2oj -->

#### Scenario: Read a markdown file as markdown at a fidelity that works in code <!-- id:sc-763g4r -->

Observed (`cdd_guidance/actions/render/render_spec.py`, `render_saves_beside_source_heavy_spec.py`). Written after exploratory testing round 3 (defects r3-widget-05, widget-09): a `.md` path with no source named was read in the fidelity's own format, Python, and refused as Python that does not parse. Render's description says to omit source "for a file whose extension says its format".

*Given* `src/ordering/.context/ordering-model.md` holds a class model with the class Cart <!-- id:st-rwk5kq -->
*When* Claude Code renders `src/ordering/.context/ordering-model.md` to drawio at ++clean-engineering-model++, naming no source <!-- id:st-y23836 -->
*Then* the saved file is `src/ordering/.context/ordering-model.drawio`, which draws Cart <!-- id:st-9uvior -->

#### Scenario: Refuse a fidelity that declares no file in the format rendered to <!-- id:sc-eecxcb -->

Observed (`cdd_guidance/actions/render/render_spec.py`). Written after exploratory testing (defect widget-16): one render of ++.context/story-map.md++ to drawio at the story map and the scenarios wrote the scenarios' drawing over the story map's, though `stories.md` declares no drawing for the scenarios. Each fidelity saves under its own declared name for a format.

*Given* ++.context/story-map.md++ holds the story map <!-- id:st-51fdwm -->
*When* Claude Code renders ++.context/story-map.md++ to drawio at ++stories-story-map++ and ++stories-scenarios++ in one call <!-- id:st-glhmf9 -->
*Then* the call is refused, naming ++stories-scenarios++ and drawio as a format it declares no file for <!-- id:st-fucila -->
  *And* no drawing is saved for either fidelity <!-- id:st-5w97m7 -->

#### Scenario: Refuse to render a finished spec to a format that holds no test body <!-- id:sc-luqca1 -->

Observed (`cdd_guidance/actions/render/render_spec.py`, `cdd_guidance/practices/bdd/model/spec_trip_spec.py`). Written after exploratory testing round 3 (defect r3-rivet-11): a finished Mamba spec rendered to markdown and back came back as signatures, its imports, setup and test bodies gone, and nothing said so. A describe tree in markdown or a sketch holds names only.

*Given* `src/cart_spec.py` is a finished spec whose test should total its lines asserts the cart's total <!-- id:st-5kwfv5 -->
*When* Claude Code renders `src/cart_spec.py` to markdown at ++bdd-realization++ <!-- id:st-ktc1e5 -->
*Then* the call is refused, naming should total its lines as a test whose body would be lost <!-- id:st-r7w8vg -->
  *And* `src/cart_spec.py` is as it was <!-- id:st-k00sc4 -->

## Story: Save Rendered Artifact Where Its Fidelity Declares It <!-- id:st-raa2ru -->

#### Scenario: Save another file's drawing under that file's own name <!-- id:sc-wnfwld -->

Observed.

*Given* ++.context/story-map.drawio++ holds the story map's drawing, with Place Order moved by a person <!-- id:st-7da1c1 -->
  *And* ++.context/returns.md++ holds another story map <!-- id:st-hp5cc5 -->
*When* Claude Code renders ++.context/returns.md++ to drawio at ++stories-story-map++ <!-- id:st-rmvv00 -->
*Then* the saved file is .context/returns.drawio, which draws Return Damaged Book <!-- id:st-il7wur -->
  *And* ++.context/story-map.drawio++ is as the person left it <!-- id:st-hpuhsh -->

#### Scenario: Save one drawing of every module where the modules fidelity declares it <!-- id:sc-xmsbtx -->

Observed (`cdd_guidance/actions/render/render_spec.py`, `render_saves_beside_source_heavy_spec.py`). Written after exploratory testing round 3 (defect r3-widget-01): the drawing of all the modules was saved in the first module's own `.context` folder. `clean_engineering.md` declares `.context/modules.drawio` for the modules fidelity.

*Given* `src/catalogue/.context/module-context.md` and `src/ordering/.context/module-context.md` each hold a module card <!-- id:st-axdlpi -->
*When* Claude Code renders both cards to drawio at ++clean-engineering-modules++ <!-- id:st-2v1g7w -->
*Then* the saved file is `.context/modules.drawio` in the project's root, which draws both modules <!-- id:st-12h724 -->
  *And* no drawing is saved in `src/catalogue/.context` <!-- id:st-37c7s5 -->

#### Scenario: Save a class model drawn from code under the name the model fidelity writes markdown to <!-- id:sc-7zy5r2 -->

Observed (`cdd_guidance/actions/render/render_spec.py`, `harness/guidance/declared_outputs_spec.py`). Written after exploratory testing (defect widget-15): a class model rendered from code to markdown was saved beside the code under the code's own name, `src/order.md`. `clean_engineering.md` declares `{module}/` for the model's code and `{module}/.context/{module}-model.md` for its markdown; the module is the folder holding the code.

*Given* `src/ordering/cart.ts` holds the class Cart, in the module folder `src/ordering` <!-- id:st-dcr4q9 -->
*When* Claude Code renders `src/ordering/cart.ts` to markdown at ++clean-engineering-model++ <!-- id:st-kbsd1p -->
*Then* the saved file is `src/ordering/.context/ordering-model.md`, which holds Cart <!-- id:st-k65ovx -->
  *And* no `src/ordering/cart.md` is saved beside the code <!-- id:st-9flvtk -->

#### Scenario: Answer a render that saves nothing with its content and where the fidelity declares it <!-- id:sc-n640fk -->

Observed (`cdd_guidance/actions/render/render_spec.py`). Written after exploratory testing round 3 (defects r3-bolt-06, r3-sparky-07, r3-rivet-08): a render to code answered one text with no word of where it goes, and a realization rendered from a saved graph was saved as `graph.md` beside the graph. Render's description says a render other than drawio, whiteboard or markdown "returns its content"; whether a render to code should save one file for each aggregate or story itself waits for the person's decision.

*Given* `.context/domain-model.md` holds a domain model <!-- id:st-973vn3 -->
*When* Claude Code renders `.context/domain-model.md` to python at ++ddd-model++ <!-- id:st-bnmyxg -->
*Then* the answer holds the code and names no saved file <!-- id:st-htslqc -->
  *And* the answer names `{bounded_context}/{aggregate}/{aggregate}.py` as where the fidelity declares its Python <!-- id:st-4gkda6 -->

#### Scenario: Leave a realization rendered from a saved graph for the agent to name <!-- id:sc-3jlwws -->

Observed (`cdd_guidance/actions/render/render_spec.py`). Written after exploratory testing round 3 (defect r3-rivet-08). `bdd.md` tells the agent to write the result to `.context/{scope}-bdd-realization.md`, and only the agent knows the scope.

*Given* `graphs/graph.json` holds a saved graph <!-- id:st-g2twv8 -->
*When* Claude Code renders `graphs/graph.json` to markdown at ++bdd-realization++ with source graph <!-- id:st-bhiuht -->
*Then* the answer holds the realization and names `.context/{scope}-bdd-realization.md` as where the fidelity declares it <!-- id:st-99i200 -->
  *And* no `graph.md` is saved beside `graphs/graph.json` <!-- id:st-fv0b9d -->

## Story: Render Story Tests For Each Story <!-- id:st-bkws19 -->

#### Scenario Outline: Save a story test for each story where the fidelity declares it <!-- id:sc-uib4mr -->

Observed (`cdd_guidance/practices/stories/stories_render_saves_heavy_spec.py`, `cdd_guidance/practices/stories/model/code_story_behaviours_spec.py`). Written after exploratory testing round 3 (defect r3-sparky-07): every Stories render to code in a session was refused, because the story formats named their files `tests/{epic}/{sub_epic}_story.test` while the fidelities declare one file for each story under `story_tests`.

*Given* the Pack Orders project holds the stories Pack Order and Cancel Order as markdown scenarios under the sub-epic Pack Orders <!-- id:st-vedx3u -->
*When* Claude Code renders `story_tests` to <format> at <fidelity> <!-- id:st-e8h4p0 -->
*Then* render saves `pack_order_story.test` and `cancel_order_story.test`, each in a folder of the story's own under `story_tests/fulfil-order/pack-orders` <!-- id:st-mhw0q3 -->
  *And* a render to TypeScript or JavaScript saves the step library at `story_tests` <!-- id:st-m752ij -->
  *And* the result names the saved files and answers no code <!-- id:st-79rhaf -->

| format | fidelity |
| --- | --- |
| python | stories-scenarios |
| typescript | stories-acceptance-tests |
| javascript | stories-acceptance-tests |

#### Scenario: Import the step library by the path from the folder a JavaScript story test is saved in <!-- id:sc-yov5w6 -->

Observed (`stories_render_saves_heavy_spec.py`, `cdd_guidance/practices/stories/model/javascript/javascript_story_map_spec.py`).

*Given* the Pack Orders project holds the story Pack Order as markdown scenarios <!-- id:st-uj4gm2 -->
*When* Claude Code renders `story_tests` to javascript at ++stories-acceptance-tests++ <!-- id:st-1htqkt -->
*Then* `pack-order/pack_order_story.test.js` imports the step library from `../../../story-test.js` <!-- id:st-4xa3wf -->

#### Scenario: Write a story test only for the stories the named file holds <!-- id:sc-qcbhhk -->

Observed (`stories_render_saves_heavy_spec.py`, `cdd_guidance/practices/stories/scenarios_code_render_spec.py`). Written after defect r3-sparky-07: a render of one shared story file wrote a story test for every story of the map.

*Given* the Pack Orders project holds its story tests in TypeScript, the story Cancel Order in `pack-orders.story.shared.ts` <!-- id:st-ih76e5 -->
*When* Claude Code renders `pack-orders.story.shared.ts` to python at ++stories-acceptance-tests++ <!-- id:st-639p2p -->
*Then* render saves `cancel-order/cancel_order_story.test.py` <!-- id:st-9qpgqn -->
  *But* no story test for Pack Order, which that file does not hold <!-- id:st-rxk9cd -->

#### Scenario: Save a scenarios file for each story of a folder of story tests <!-- id:sc-gwc945 -->

Observed (`stories_render_saves_heavy_spec.py`, `scenarios_code_render_spec.py`). Before, a render of a folder of story tests to markdown made one text no declared path could place, and was refused.

*Given* the Pack Orders project holds its story tests in TypeScript <!-- id:st-yyuyjw -->
*When* Claude Code renders `story_tests` to markdown at ++stories-scenarios++ <!-- id:st-t72ifs -->
*Then* render saves `pack_order_story.test.md` and `cancel_order_story.test.md` in `story_tests/fulfil-order/pack-orders`, as the scenarios fidelity declares them <!-- id:st-xypin4 -->

## Story: Render Onto File Already There <!-- id:st-mz5hkg -->

#### Scenario Outline: Write changed scenarios onto a story test already there, losing nothing <!-- id:sc-w1cqfm -->

Observed (`cdd_guidance/practices/stories/model/reshaped_story_file_spec.py`, run for Python, TypeScript and JavaScript; `cdd_guidance/practices/stories/stories_render_saves_heavy_spec.py` through the Render action). The person's answer of 2026-11-21: "render should match files to the new shape, but existing code, comments, whatever exists only in one shape must be preserved".

*Given* the Pack Order story test holds code in each step, and a comment and a helper between its two scenarios <!-- id:st-fqximm -->
  *And* the scenarios of Pack Order now have <change> <!-- id:st-p0g0og -->
*When* Claude Code renders the scenarios to the story test's language <!-- id:st-c6zrha -->
*Then* every line the story test held is still in it, the comment and the helper where they were <!-- id:st-3wfehr -->
  *And* <what the story test gains> <!-- id:st-12r1df -->
  *And* the result names <what to migrate> <!-- id:st-hpyd2g -->

| change | what the story test gains | what to migrate |
| --- | --- | --- |
| a step more | the step in its scenario, with no code yet | the step as added |
| a step fewer | a line above the step saying it is no longer in the model | the step as kept |
| a step under new words | the step under its new words with no code yet, and the line above the step under its old words | one step kept and one added |
| a scenario more | the scenario after the scenarios the story had, its steps with no code yet | the scenario as added |

#### Scenario: Change nothing when the same scenarios are rendered onto a story test again <!-- id:sc-jf1jfz -->

Observed (`reshaped_story_file_spec.py`).

*Given* the scenarios of Pack Order were rendered onto its story test, which gained a step and a marking line <!-- id:st-x2ptsh -->
*When* Claude Code renders the same scenarios onto the story test again <!-- id:st-jgrwux -->
*Then* the story test is as the first render left it <!-- id:st-d47zaw -->

#### Scenario: Leave a step library a person changed as it is <!-- id:sc-v21sp8 -->

Observed (`reshaped_story_file_spec.py`). Before, a render onto a project's own `story-test.ts` wrote the seeded step library and set the 68 lines only the project's file held apart as comments.

*Given* a project's `story-test.ts` holds helpers the seeded step library does not <!-- id:st-02x59s -->
*When* Claude Code renders scenarios to typescript in that project <!-- id:st-4k1538 -->
*Then* `story-test.ts` is as it was <!-- id:st-6ddebj -->

#### Scenario Outline: Hand what the source no longer holds to the agent to decide <!-- id:sc-xkfnyq -->

Observed (`render_result_spec.py`, `kept_document_spec.py`, `render_spec.py`; Align in `format_alignment_heavy_spec.py`). The person's ruling of 2026-11-22: no rule tells what a render drew from what a person added, in any format; what the source no longer holds goes to an AI pass that decides by reading both. Their example: an operation removed from a class in the class model's markdown, rendered onto code that already implements it, may have been merged into another operation or may be no longer needed, and only an agent reading both can tell.

*Given* <file> holds <leftover>, which <source> no longer holds <!-- id:st-jzunuw -->
*When* Claude Code renders <source> onto <file> <!-- id:st-2rumpt -->
*Then* <file> still holds <leftover> where it was <!-- id:st-rbbas4 -->
  *And* the result lists <leftover> as migrate, with <file> and what the render added that may have replaced it <!-- id:st-df5jeh -->
  *And* the result tells the agent to decide each entry by reading it against what <source> now holds: moved somewhere, so move it there and take the leftover out; merged into something else, so fold it in and take the leftover out; no longer needed, so remove it; or still wanted with the source behind, so put it back in the source <!-- id:st-h6njg9 -->
  *But* who added or removed <leftover> plays no part, the agent asks the person where reading does not tell, and <leftover> stays where it is until it is decided <!-- id:st-n9aqgw -->

| source | file | leftover |
| --- | --- | --- |
| the class model's markdown, without `Cart.total` | `ordering.py` | `Cart.total` and the code that implements it |
| ++.context/story-map.md++ | ++.context/story-map.drawio++ | a note on the drawing |
| ++.context/story-map.md++ | ++.context/story-map.whiteboard++ | a note on the board |
| the domain model drawn as a drawing | its markdown | a section the drawing does not hold |

#### Scenario: Leave a story the drawing still holds out of the markdown it was removed from, for the agent to decide <!-- id:sc-ftxz39 -->

Observed (`format_alignment_heavy_spec.py`). Before, Align rendered the markdown from the drawing and the removed story was back in the markdown with no decision made.

*Given* Change Cart Line Quantity was removed from ++.context/story-map.md++ alone, and ++.context/story-map.drawio++ still draws it <!-- id:st-ymloqw -->
*When* the person aligns the session's formats <!-- id:st-rusozs -->
*Then* ++.context/story-map.md++ is as it was <!-- id:st-xr1j4t -->
  *And* the diagnosis names the story the drawing still holds and tells the agent to decide it by reading it against the story map <!-- id:st-ratis0 -->
