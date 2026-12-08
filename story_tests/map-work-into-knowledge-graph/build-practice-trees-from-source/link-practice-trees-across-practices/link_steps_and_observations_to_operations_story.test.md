---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Link Practice Trees Across Practices <!-- id:ep-us9ewl -->

Story map: [Link Practice Trees Across Practices](../../../../.context/story-map.md#e-link-practice-trees-across-practices). Session release-1-2-fixes.

**Evidence mode.** Every scenario here is *Observed*: it holds for the BDD graph reading today (`cdd_guidance/practices/bdd/model/graph_reading.py`) and names the spec that runs it. They were written after exploratory testing round 3 (defects r3-cog-01, r3-rivet-09), and follow the person's answer of 2026-11-20: "Nothing is joined on a name alone: a call or a link goes to the node the file's own imports, path or link target name."

### Domain terms

- ++imported class++ — a class a spec file's own imports name, found in the file the import names (`CodeFile`, which Clean Engineering's code index answers for the spec file).
- ++nearest setup++ — the `before.each` or `beforeEach` of the innermost describe or state around an observation that has one.

> In steps: the bookshop's files are the examples below.

## Examples

### files of the bookshop project

| file | holds |
| --- | --- |
| ++src/ordering/order.py++ | the class Order with `pay`, `is_paid` and `lines` |
| ++ordering/order/order.py++ | another class Order with `pay` and `is_paid` |
| ++src/checkout_view.py++ | a function `pay` |
| ++src/ordering/cart.py++ | the classes Cart and CartLine, which both have a property `total` |
| ++src/ordering/order_spec.py++ | imports Order from `src.ordering.order`; describes `an order` |
| ++src/ordering/cart_spec.py++ | imports Cart from `src.ordering.cart`; its describe's setup is `self.cart = Cart()` |

## Story: Link Steps And Observations To Operations <!-- id:st-r1vf5g -->

### Evidence

| Source | Note |
|--------|------|
| The person's answer 3, 2026-11-20 (`closing-brief-round-3.md`) | nothing is joined on a name alone |
| `cdd_guidance/practices/bdd/model/schema.yaml` | "invokes lists what the nearest enclosing setup calls first, then what the observation's own body calls or reads"; `description.alignsWith?: class` |
| Defects r3-cog-01, r3-rivet-09 | an observation was linked to a same-named operation of a class in another folder and to a function of a view; a read two classes name got no edge; no describe was linked to its class |

#### Scenario: Link an observation to the operation of the class its spec imports <!-- id:sc-ed4gyp -->

Observed (`cdd_guidance/practices/bdd/model/graph_reading_spec.py`).

*Given* ++src/ordering/order_spec.py++ holds `should be paid` under a state whose setup is `self.order.pay(12)` <!-- id:st-l07j84 -->
*When* the Knowledge Graph reads the bookshop project for BDD and Clean Engineering <!-- id:st-jnpopc -->
*Then* `should be paid` invokes `pay` and `is_paid` of the Order in ++src/ordering/order.py++ <!-- id:st-ks7bxh -->
  *And* it invokes nothing in ++ordering/order/order.py++ or ++src/checkout_view.py++ <!-- id:st-o8yuue -->

#### Scenario: Link a read two imported classes name to the class the spec built <!-- id:sc-1dwu3k -->

Observed (`graph_reading_spec.py`).

*Given* ++src/ordering/cart_spec.py++ holds `should total zero`, whose body reads `self.cart.total` <!-- id:st-9bp2d8 -->
*When* the Knowledge Graph reads the bookshop project for BDD and Clean Engineering <!-- id:st-kx8il4 -->
*Then* `should total zero` invokes `total` of Cart, the class its describe's setup built `cart` as <!-- id:st-oro7wy -->
  *And* it does not invoke `total` of CartLine <!-- id:st-6r5iea -->

#### Scenario: Start an observation from its nearest setup, a constructor included <!-- id:sc-slducr -->

Observed (`graph_reading_spec.py`).

*Given* ++src/ordering/order_spec.py++ holds `should hold a line for each cart line` under a state whose setup is `self.order = Order(self.cart)`, inside a describe whose setup calls `self.cart.add` <!-- id:st-dcbfr7 -->
*When* the Knowledge Graph reads the bookshop project for BDD and Clean Engineering <!-- id:st-uw69kj -->
*Then* `should hold a line for each cart line` invokes the constructor of Order, then `lines` of Order <!-- id:st-3iv3b9 -->
  *And* it does not invoke `add` of Cart <!-- id:st-m20mpg -->

#### Scenario: Link a describe to the imported class it names <!-- id:sc-tm722h -->

Observed (`graph_reading_spec.py`).

*Given* ++src/ordering/order_spec.py++ describes `an order` <!-- id:st-gke3i5 -->
*When* the Knowledge Graph reads the bookshop project for BDD and Clean Engineering <!-- id:st-3mxhpc -->
*Then* the describe `an order` aligns with the Order in ++src/ordering/order.py++ <!-- id:st-vxj0pf -->

#### Scenario: Link a step to the operations of the module its story test imports <!-- id:sc-559kz1 -->

Observed (`cdd_guidance/practices/stories/model/story_tests_on_map_spec.py`). Defect r3-sparky-09. The files are the bookshop fixture `cdd_guidance/practices/stories/model/fixtures/bookshop`: `story_tests/fulfil-order/pack-order/pack_order_story.test.py` imports OrderRepository from `src.bookshop.order`; `src/bookshop/order.ts` and `ordering/order/order.py` each hold another OrderRepository with `create` and `load`.

*Given* the When "the Shop Clerk packs the Order" of `pack_order_story.test.py` calls `orders.load("1001").pack()` <!-- id:st-nuceue -->
*When* the Knowledge Graph reads the bookshop project for Stories and Clean Engineering <!-- id:st-aa02ax -->
*Then* the When invokes `load` of OrderRepository and `pack` of Order in `src/bookshop/order.py` <!-- id:st-nq688f -->
  *And* it invokes nothing in `src/bookshop/order.ts` or `ordering/order/order.py` <!-- id:st-p6pb2r -->

## Story: Find The Class A Step Calls <!-- id:st-eizwpc -->

#### Scenario: Link a step to the class its linked domain term names <!-- id:sc-xubdxq -->

Observed (`cdd_guidance/practices/stories/model/term_links_spec.py`). Source: the person's answer 2, 2026-11-20, "A step's linked domain term is an edge from the step to the DDD class it links to"; defect r3-sparky-05.

*Given* a When of `add_book_to_cart_story.test.md` links Book to `domain-model.md#book-aggregate-root-entity` and Cart to `domain-model.md#cart-aggregate-root-entity` <!-- id:st-8osrwh -->
*When* the Knowledge Graph reads the bookshop project for Stories and DDD <!-- id:st-ifxg2h -->
*Then* the When names the root Book and the root Cart of `.context/domain-model.md` <!-- id:st-oihzjv -->
  *And* each of those roots is named by the When <!-- id:st-d4754p -->

#### Scenario: Leave a link to a heading the domain model does not hold without an edge <!-- id:sc-1ppxqp -->

Observed (`term_links_spec.py`).

*Given* a When links Cart to `domain-model.md#basket-aggregate-root-entity`, a heading `.context/domain-model.md` does not hold <!-- id:st-xhw0hd -->
*When* the Knowledge Graph reads the bookshop project for Stories and DDD <!-- id:st-cjkraq -->
*Then* the When names no class for that link <!-- id:st-8go9gh -->
  *And* it still names the root Book, whose link names a heading the model holds <!-- id:st-92rvi2 -->

#### Scenario: Link a step to the one class its seed's package holds that declares the operation <!-- id:sc-g1a2h3 -->

Observed (`cdd_guidance/practices/stories/model/step_call_reach_spec.py`). Source: the lead's card for Cog, second wave: where the receiver's class cannot be known and exactly one class the story file reaches declares the operation, link to it. The files are that spec's: `space/kanban/ticket.py`, `board.py` and `ticket_story_examples.py`, and `space/archive/archive.py`, which no story test imports.

*Given* a story test imports only the seed `ticket_on_board` from `space/kanban/ticket_story_examples.py` <!-- id:st-ghj2ib -->
  *And* its When calls `world.ticket.reread()`, on a receiver no line of the file gives a class <!-- id:st-13v6m2 -->
*When* the Knowledge Graph reads the files for Stories and Clean Engineering <!-- id:st-mcikpj -->
*Then* the When invokes `reread` of Board in `space/kanban/board.py` <!-- id:st-hf4k2s -->
  *And* it invokes nothing in `space/archive/archive.py` <!-- id:st-4ujaii -->

#### Scenario: Link a step to the class the story file built the receiver as <!-- id:sc-aj8liv -->

Observed (`step_call_reach_spec.py`).

*Given* a story test imports Board and Ticket, which both declare `delete` <!-- id:st-9erw3j -->
  *And* its Given writes `self.board = Board()` and its When calls `self.board.delete()` <!-- id:st-7pfa4v -->
*When* the Knowledge Graph reads the files for Stories and Clean Engineering <!-- id:st-y4xa14 -->
*Then* the When invokes `delete` of Board <!-- id:st-ywijj7 -->
  *And* it does not invoke `delete` of Ticket <!-- id:st-ge3ypt -->

#### Scenario: Link nothing when two classes in reach declare the operation and the receiver's class is not written <!-- id:sc-zmt4e4 -->

Observed (`step_call_reach_spec.py`).

*Given* a story test imports Board and Ticket, which both declare `delete` <!-- id:st-fucunx -->
  *And* its When calls `self.board.delete()` on a receiver a seed returned <!-- id:st-1sxcdz -->
*When* the Knowledge Graph reads the files for Stories and Clean Engineering <!-- id:st-utspun -->
*Then* the When invokes no operation <!-- id:st-j7wast -->

## Story: Link Examples To Classes And Steps <!-- id:st-t8nljq -->

### Evidence

| Source | Note |
|--------|------|
| The person's answer 2, 2026-11-20 (`closing-brief-round-3.md`), and the lead's card for Cog | an example's demonstrates edge follows the link as a step's does, never a name alone |
| Defect r3-sparky-05 | the example Tiny Tales, a Book, had no `demonstrates` edge to the model's Book |

#### Scenario: Have each row of an examples table demonstrate the class its heading links <!-- id:sc-rowl1k -->

Observed (`term_links_spec.py`). Card [010606456ed7] (pike-03).

*Given* the cart table of `add_book_to_cart_story.test.md` links its group heading to the Cart and its lines column to the Cart Line <!-- id:st-rowl2g -->
*When* the Knowledge Graph reads the bookshop project for Stories and DDD <!-- id:st-rowl3w -->
*Then* the row cart with Tiny Tales demonstrates the Cart and the Cart Line <!-- id:st-rowl4t -->
  *And* each class's edge to the row names the heading that links it <!-- id:st-rowl5a -->

#### Scenario: Have an example demonstrate the class of the linked term written before its link <!-- id:sc-p6n47l -->

Observed (`cdd_guidance/practices/stories/model/term_links_spec.py`).

*Given* a When of `add_book_to_cart_story.test.md` links the example Tiny Tales to its path `#fill-cart/add-books/add-book-to-cart/tiny-tales` straight after the term Book, linked to `domain-model.md#book-aggregate-root-entity` <!-- id:st-1srera -->
*When* the Knowledge Graph reads the bookshop project for Stories and DDD <!-- id:st-stxzfg -->
*Then* the example Tiny Tales demonstrates the root Book of `.context/domain-model.md` <!-- id:st-btjc1p -->

#### Scenario: Have no example demonstrate a linked class by the words a story test in code writes after the link <!-- id:sc-bm9vm2 -->

Observed (`term_links_spec.py`). Card [d61fab081eee], requirement 8b: an example is linked only explicitly, never by the words after a term's link; an example in code demonstrates the classes its code builds, through the Clean Engineering reading.

*Given* a Given of `pack_order_story.test.py` says "the Bookshop keeps Order paid order", with Order linked to `domain-model.md#order-aggregate-root-entity` <!-- id:st-b1kqvb -->
*When* the Knowledge Graph reads the bookshop project for Stories and DDD <!-- id:st-ighxwf -->
*Then* the example `paid_order` does not demonstrate the root Order of `.context/domain-model.md` <!-- id:st-cqnzgq -->

#### Scenario: Have a Then observe the examples it links and its Background links, with no code read <!-- id:sc-qt7idr -->

Observed (`cdd_guidance/practices/stories/model/modelled_areas_spec.py`). Written after exploratory testing round 3 (defect r3-sparky-04): a Then had an `observes` edge only when Clean Engineering was read beside Stories, and "the Cart total is 5", which names no example, could never have one. Since card [a2a6fb7c290a] (the person's decision for 1.3.0) a step observes only the examples it links, and since card [d61fab081eee] (requirement 8b) that link is explicit: a markdown step writes the example's name as a link to its identity, and a code step reads the example's identifier.

*Given* `add_book_to_cart_story.test.md` holds the examples Tiny Tales, Grand Atlas and empty cart, and its Background links Tiny Tales and empty cart <!-- id:st-2srxlg -->
*When* the Knowledge Graph reads the bookshop project for Stories and DDD <!-- id:st-7200a2 -->
*Then* the Then "the Bookshop refuses Book Grand Atlas as out of stock", which links Grand Atlas to its identity straight after its link to Book, observes Grand Atlas <!-- id:st-5f1y0z -->
  *And* the Then "the Cart total is 5" observes Tiny Tales and empty cart through the Background's Givens, its edges naming those Givens <!-- id:st-o76fyq -->

#### Scenario: Observe no example a step names in its words alone <!-- id:sc-lnk0bs -->

Observed (`modelled_areas_spec.py`, `example_observations_spec.py`). Card [a2a6fb7c290a]: the person decided that a step observes examples through links alone; card [d61fab081eee]: words written straight after a term's link do not link an example either.

*Given* a Then of `add_book_to_cart_story.test.md` says "the Bookshop refuses with Grand Atlas is out of stock", with no link before Grand Atlas <!-- id:st-lnk1gv -->
  *And* the Given of its scenario links Book and links Grand Atlas to its identity straight after it <!-- id:st-lnk2gv -->
*When* the Knowledge Graph reads the bookshop project for Stories and DDD <!-- id:st-lnk3wh -->
*Then* the Then observes Grand Atlas only through that Given, its edge naming the Given <!-- id:st-lnk4th -->

#### Scenario: Have a code step observe the example its body reads

Observed (`example_observations_spec.py`, `story_test_behaviours_spec.py`). Card [d61fab081eee], requirement 8b: in code the identifier a step's body reads, imported from the examples module, is the link to the example.

*Given* a Given of `pack_order_story.test.py` calls `paid_order()`, which its story test imports from `src/shop/order_examples`
*When* the Knowledge Graph reads the Pack Orders project for Stories and Clean Engineering
*Then* the Given observes the example paid order
  *And* a step that writes `paid_order` only in a comment or a string observes no example

#### Scenario: Report a Then that observes no example where a model is written for its area <!-- id:sc-mqcslf -->

Observed (`modelled_areas_spec.py`, and the example pair of `then-observes-an-example`). The person's answer of 2026-11-20: a Then must observe an Example "only if a domain model or class model has been written for that area of the story graph".

*Given* a step of a story under the sub-epic Confirm Order links the term Order to `domain-model.md#order-aggregate-root-entity` <!-- id:st-yqeahy -->
  *And* a Then of that sub-epic, "the Bookshop refuses with order 9999 is not found", names no example, and no Given of its scenario names one <!-- id:st-zlrmvr -->
*When* the Knowledge Graph checks the Stories rules on the bookshop project read for Stories and DDD <!-- id:st-kpkovr -->
*Then* that Then carries a then-observes-an-example violation <!-- id:st-bjvyg0 -->
  *And* the violation says a model is written for its area <!-- id:st-tjr6ij -->

#### Scenario: Hold no Then to an example where no model is written for its area <!-- id:sc-2vh2kv -->

Observed (`modelled_areas_spec.py`). Written after defect r3-sparky-04: scenarios written after the template failed validate with one violation for each Then.

*Given* the story test of Search Books, under the epic Browse Books, links no domain term to a model <!-- id:st-t9nxzs -->
  *And* the stories of the sub-epic Add Books link Cart and Book to `domain-model.md` <!-- id:st-aeckfs -->
*When* the Knowledge Graph checks the Stories rules on the bookshop project read for Stories and DDD <!-- id:st-aekj1x -->
*Then* no Then of Search Books carries a then-observes-an-example violation <!-- id:st-jm16sn -->
  *And* the Thens of the areas whose steps link to the model are still held to it <!-- id:st-j1x2d0 -->

#### Scenario: Report nothing for a term linked to a model document that is not there <!-- id:sc-a19laz -->

Observed (`modelled_areas_spec.py`). The person's answer of 2026-11-20: "scenarios may link to terms it comes up with but the graph doesn't need to connect".

*Given* the steps of `add_book_to_cart_story.test.md` link Cart and Book to `domain-model.md` <!-- id:st-r32fvk -->
  *But* the bookshop project holds no `.context/domain-model.md` <!-- id:st-5dyhbk -->
*When* the Knowledge Graph checks the Stories rules on the bookshop project read for Stories and DDD <!-- id:st-oaq2l9 -->
*Then* no step of that file has a `names` edge <!-- id:st-qlq7ja -->
  *And* no step that holds such a link carries a violation <!-- id:st-idggbl -->
  *And* no example of the project is held to demonstrate a class <!-- id:st-iyy8z1 -->

