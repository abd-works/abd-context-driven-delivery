---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Read Story And Spec Trees From Source <!-- id:ep-nn95bx -->

Story map: [Read Story And Spec Trees From Source](../../../../.context/story-map.md#e-read-story-and-spec-trees-from-source). Session release-1-2-fixes. The stories here moved from `read-practice-trees-from-source/read_practice_trees_from_source_story.test.md` on 2026-11-24.

**Evidence mode.** Every scenario here is *Observed*: it holds for the practices' graph readings today and names the spec that runs it. They were written after exploratory testing (defects widget-18, widget-21) showed a file could drop out of the graph without a word.

### Domain terms

- ++scenarios file++ — a `*_story.test.md` file, which specifies stories by their names under `## Story:` headings.

> In steps: the bookshop's files are the examples below.

## Examples

### story files of the bookshop project

| file | holds |
| --- | --- |
| ++.context/story-map.md++ | Sell Books, Take Orders, with the stories Place Order and Cancel Order |
| ++story_tests/sell-books/take-orders/take_orders_story.test.md++ | one scenario each for the stories Gift Order and Wrap Order |

### story files of the second bookshop project

The project round 3 of exploratory testing loaded, kept as `cdd_guidance/practices/stories/model/fixtures/bookshop`.

| file | holds |
| --- | --- |
| ++.context/story-map.md++ (second bookshop) | 16 stories, Pack Order, Cancel Order, Submit Order, Add Book To Cart and Change Cart Line Quantity among them |
| ++add_book_to_cart_story.test.md++ | two scenarios of Add Book To Cart under a Background with a Given and an And |
| ++change_cart_line_quantity_story.test.md++ | two scenarios of Change Cart Line Quantity and no Background |
| ++pack_order_story.test.py++ | two scenarios of Pack Order, whose When calls `orders.load("1001").pack()`, with the examples `paid_order` and `unpaid_order` |
| ++confirm-order.story.shared.ts++ | the scenarios "Cancel a submitted order" and "Keep the total of a cancelled order" of Cancel Order |
| ++confirm-order.story.ui.spec.ts++ | the scenario "Cancel a submitted order" of Cancel Order, as its screen runs it |
| ++submit_order_story.test.py++ | two scenarios of Submit Order |

## Story: Read Story Maps And Story Tests <!-- id:st-0tjqte -->

### Evidence

| Source | Note |
|--------|------|
| The supervisor's card for defect widget-21, 2026-11-19 | "scenarios of a story not on the map: a violation, not silence" |
| `cdd_guidance/practices/stories/stories.md` `scenarios-name-a-story-on-the-map` | the rule added for it |
| Defect widget-21 | a scenarios file whose stories the map lacks added nothing to the graph and nothing said so |

#### Scenario: Give a story the scenarios of every story file in code that specifies it <!-- id:sc-mcride -->

Observed (`cdd_guidance/practices/stories/model/story_tests_on_map_spec.py`). Source: `StoryTestScenarios.take`, "a story written in a shared story file and a screen spec holds the scenarios of both"; defect r3-sparky-08.

*Given* ++confirm-order.story.shared.ts++ and ++confirm-order.story.ui.spec.ts++ both specify Cancel Order <!-- id:st-mpge6z -->
*When* the Knowledge Graph reads the second bookshop project for Stories with its story map <!-- id:st-fxwtdq -->
*Then* Cancel Order holds "Cancel a submitted order" and "Keep the total of a cancelled order" <!-- id:st-ji4qyv -->
  *And* each scenario is in the file that writes it <!-- id:st-2yx4ph -->

#### Scenario: Keep a story test's code and examples when its story map is read with it <!-- id:sc-9yju9s -->

Observed (`story_tests_on_map_spec.py`). Defect r3-sparky-08.

*Given* ++pack_order_story.test.py++ specifies Pack Order, which ++.context/story-map.md++ (second bookshop) holds <!-- id:st-eylor0 -->
*When* the Knowledge Graph reads the second bookshop project for Stories and Clean Engineering <!-- id:st-vluw28 -->
*Then* the When of Pack Order invokes `pack` of Order <!-- id:st-62u9gh -->
  *And* the examples `paid_order` and `unpaid_order` are in the graph <!-- id:st-tbbav5 -->

#### Scenario: Give a markdown step its story test's code when the story test words it otherwise and writes one line more <!-- id:sc-vi7hlo -->

Observed (`cdd_guidance/practices/stories/model/scenario_layouts_spec.py`). Defect widget-3.

*Given* ++pay_story.test.md++ writes Pay by card as *Given* a cart, *When* the Shopper pays by card, *Then* the order is paid <!-- id:st-18o8td -->
  *And* ++pay_story.test.py++ writes its Given as a full cart and chains one line more onto its Then <!-- id:st-9pyjyb -->
*When* the Knowledge Graph reads the project for Stories <!-- id:st-7vl9nj -->
*Then* the Given a cart has the body of the story test's Given <!-- id:st-xugvr9 -->
  *And* the When and Then have the bodies of the story test's steps that say the same <!-- id:st-zrb2rj -->

#### Scenario: Record a Background only on the story whose scenarios file writes it <!-- id:sc-3ksemd -->

Observed (`cdd_guidance/practices/stories/model/graph_reading_spec.py`). Source: commit 4d47fdf8e, "A Background its story's scenarios share is recorded in the graph, so graph rules see its steps"; defect r3-sparky-03.

*Given* ++add_book_to_cart_story.test.md++ has a Background and ++change_cart_line_quantity_story.test.md++ has none <!-- id:st-na94vb -->
*When* the Knowledge Graph reads the second bookshop project for Stories <!-- id:st-iyr752 -->
*Then* Add Book To Cart holds one Background, in ++add_book_to_cart_story.test.md++, given by its Given step with the And chained onto it <!-- id:st-hme6tq -->
  *And* Change Cart Line Quantity holds no Background <!-- id:st-6ft85w -->

#### Scenario: Read story tests in code on a load of the whole working copy <!-- id:sc-g4fgbo -->

Observed (`story_tests_on_map_spec.py`). Source: `Graph.load_practice_roots`, "the Graph app's whole load"; defect r3-cog-03.

*Given* the second bookshop project holds scenarios in markdown and story tests in Python and TypeScript <!-- id:st-2wmjte -->
*When* the Knowledge Graph loads the whole working copy of the second bookshop project <!-- id:st-ttofj0 -->
*Then* the graph holds the scenarios a load of the same files holds, those written in code among them <!-- id:st-v1uw5w -->
  *And* their steps invoke the operations a load of the same files links them to <!-- id:st-yk3sbk -->

#### Scenario: Hold the same graph after a refresh of a Stories file nobody changed <!-- id:sc-j96z08 -->

Observed (`cdd_guidance/practices/stories/model/story_refresh_spec.py`). Source: `Graph.refresh`, "Every other node stays as it was"; defect r3-cog-02.

*Given* the Knowledge Graph holds the second bookshop project, read from its story map, scenarios files, and story tests <!-- id:st-6z7jy7 -->
*When* the Knowledge Graph refreshes ++.context/story-map.md++ (second bookshop), which nobody changed <!-- id:st-gnkg16 -->
*Then* each story still holds the scenarios its story tests gave it <!-- id:st-8m0bra -->
  *And* the graph holds the nodes and edges it held before the refresh <!-- id:st-gmqsqz -->

#### Scenario: Hold each story once after a refresh of one story test <!-- id:sc-7vu4zy -->

Observed (`story_refresh_spec.py`). Defect r3-cog-02.

*Given* the Knowledge Graph holds the second bookshop project <!-- id:st-8je9yq -->
*When* the Knowledge Graph refreshes ++pack_order_story.test.py++, which nobody changed <!-- id:st-w7nufn -->
*Then* Pack Order is in the graph once <!-- id:st-vtkxuf -->
  *And* it sits under the epic the story map gives it <!-- id:st-pdic3n -->
  *And* the scenarios written in markdown and those written in code are all still in the graph <!-- id:st-pgxabc -->

## Story: Report Story Files The Map Does Not Hold <!-- id:st-vmp2jj -->

#### Scenario: Keep and report the stories a scenarios file names that the map does not hold <!-- id:sc-uvdflv -->

Observed (`cdd_guidance/practices/stories/model/graph_reading_spec.py`).

*Given* ++.context/story-map.md++ holds the stories Place Order and Cancel Order <!-- id:st-ek4g8x -->
  *And* ++story_tests/sell-books/take-orders/take_orders_story.test.md++ specifies the stories Gift Order and Wrap Order <!-- id:st-lki87n -->
*When* the Knowledge Graph reads the bookshop project for Stories <!-- id:st-57ny7a -->
*Then* Gift Order and Wrap Order are in the graph with their scenarios, under no epic <!-- id:st-vvwxqx -->
  *And* each carries a scenarios-name-a-story-on-the-map violation naming ++story_tests/sell-books/take-orders/take_orders_story.test.md++ <!-- id:st-4wd5u4 -->

#### Scenario: Report nothing for a scenarios file whose stories the map holds <!-- id:sc-7kjol4 -->

Observed (`graph_reading_spec.py`).

*Given* ++story_tests/sell-books/take-orders/take_orders_story.test.md++ specifies the stories Place Order and Cancel Order <!-- id:st-9j42zk -->
*When* the Knowledge Graph reads the bookshop project for Stories <!-- id:st-s6kjhz -->
*Then* Place Order and Cancel Order each hold their scenario <!-- id:st-po90ey -->
  *And* no story carries a scenarios-name-a-story-on-the-map violation <!-- id:st-wjwtpp -->

#### Scenario: Keep and report a story test in code whose story left the map <!-- id:sc-a7gt4s -->

Observed (`story_tests_on_map_spec.py`). Source: `scenarios-name-a-story-on-the-map`, "scenarios the map cannot place are otherwise left out of every check without a word"; defect r3-cog-04.

*Given* ++submit_order_story.test.py++ specifies Submit Order <!-- id:st-oe1iv3 -->
  *But* ++.context/story-map.md++ (second bookshop) holds no Submit Order <!-- id:st-6phujt -->
*When* the Knowledge Graph reads the second bookshop project for Stories <!-- id:st-ql8441 -->
*Then* Submit Order is in the graph with its two scenarios <!-- id:st-os3oh8 -->
  *And* it sits under the epic its story test's folders name <!-- id:st-ouuv1m -->
  *And* it carries a scenarios-name-a-story-on-the-map violation naming ++submit_order_story.test.py++ <!-- id:st-iyxhew -->

## Story: Read Story Files In Any Language <!-- id:st-5aox2s -->

#### Scenario Outline: Give the same graph whichever format the story files are written in <!-- id:sc-d5a2vz -->

Observed (`cdd_guidance/practices/stories/model/story_test_behaviours_spec.py`). The person's rule of 2026-11-20: "create model in whatever language - then common tests". One project, Pack Orders, is written once in each format, and one set of examples asks each graph the same questions.

*Given* the Pack Orders project holds the stories Pack Order and Cancel Order written as <format> <!-- id:st-8gv3u4 -->
*When* the Knowledge Graph reads the whole project for Stories and Clean Engineering <!-- id:st-xcsty9 -->
*Then* the sub-epic Pack Orders holds Pack Order and Cancel Order, in the map's order <!-- id:st-sj9w95 -->
  *And* each story holds its scenarios, with their Given, When and Then in order <!-- id:st-h8x9fw -->
  *And* each Then observes the example its Given names <!-- id:st-kwfoxf -->

| format |
| --- |
| Python story tests |
| TypeScript story tests |
| JavaScript story tests |
| markdown scenarios |

#### Scenario: Read a JavaScript shared story file and screen spec as the TypeScript ones are read <!-- id:sc-3vjtjz -->

Observed (`story_test_behaviours_spec.py`, `code_story_behaviours_spec.py`). The person's answer of 2026-11-20: JavaScript story tests are level with TypeScript ones. Before, a JavaScript shared story file and screen spec gave the graph no scenario.

*Given* the Pack Orders project holds `pack-orders.story.shared.js` with the scenario Cancel a paid order, and `pack-orders.story.ui.spec.js` with the test Show a packed order <!-- id:st-wz14uu -->
*When* the Knowledge Graph reads the whole project for Stories and Clean Engineering <!-- id:st-uj642y -->
*Then* the story Cancel Order holds the scenario Cancel a paid order, whose When invokes `Order.cancel` <!-- id:st-9k42ef -->
  *And* the story Pack Order holds the scenario Show a packed order, its seed read as a Given, its actions as a When and its check as a Then <!-- id:st-u7js9j -->

#### Scenario: Read JavaScript story tests as the map where no story map names their epics <!-- id:sc-59fn67 -->

Observed (`story_test_behaviours_spec.py`). Before, only TypeScript story tests were read this way.

*Given* the Pack Orders project holds no story map, and its JavaScript story tests sit under its `tests` folder <!-- id:st-4ft2wh -->
*When* the Knowledge Graph reads the whole project for Stories and Clean Engineering <!-- id:st-grnhpq -->
*Then* the graph holds the stories Pack Order and Cancel Order, under the epics their folders name <!-- id:st-a4y911 -->
