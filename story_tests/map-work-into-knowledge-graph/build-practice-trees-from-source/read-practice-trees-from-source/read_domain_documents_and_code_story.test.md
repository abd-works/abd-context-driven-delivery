---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Read Practice Trees From Source <!-- id:ep-9phg8j -->

Story map: [Read Practice Trees From Source](../../../../.context/story-map.md#e-read-practice-trees-from-source). Session release-1-2-fixes.

**Evidence mode.** Every scenario here is *Observed*: it holds for DDD's graph reading today (`cdd_guidance/practices/ddd/reading/graph_reading.py`) and is run by `cdd_guidance/practices/ddd/reading/graph_reading_spec.py`. They were written after round 3 of exploratory testing (defects r3-bolt-01, r3-bolt-02, r3-bolt-05 and the question r3-cog-05) showed that the graph held none of the contexts, integrations and events the bounded-context map and the domain model write, and after the person answered that one class in several practices is several nodes joined by edges.

### Domain terms

- ++domain document++ — a document DDD reads contexts and aggregates from, in a `.context` folder: the bounded-context map (`bounded-context-map.md`) or a domain model (`domain-model.md`).
- ++described block++ — the building block a domain model draws as a class card that no code declares, a node at the card's lines in the document.
- ++declared block++ — the building block a class in code is, a node at the class's lines in its file.
- ++marker file++ — `.context/bounded-context.md` in a folder, which makes that folder a bounded context.

> In steps: the bookshop's files are the examples below.

## Examples

### domain documents of the bookshop project

| file | holds |
| --- | --- |
| ++.context/bounded-context-map.md++ | the bounded contexts Ordering (aggregates Cart and Order), Catalogue (Book) and Fulfilment (Shipment); an integration from Cart to Catalogue · Book · Book (Customer/Supplier), from Order to Fulfilment · Shipment · Shipment (Open Host / Published Language) and from Shipment to Ordering · Order · Order (Conformist); an event map: CartCheckedOut emitted by Cart and consumed by Order, OrderPaid emitted by Order and consumed by Shipment |
| ++.context/domain-model.md++ | the same contexts and aggregates, each aggregate with its root, its repository and a member; the same three integrations; Cart's operations call `BookRepository.load(bookId)` and `OrderRepository.create(cart)`, and `checkOut()` returns an Order; Book integrates with no other aggregate |

### code of the bookshop project

| file | holds |
| --- | --- |
| ++ordering/.context/bounded-context.md++ | the ++marker file++ titled Ordering, with the line `Cart → Catalogue · Book` |
| ++catalogue/.context/bounded-context.md++ | the ++marker file++ titled Catalogue |
| ++ordering/cart/cart.py++, ++ordering/cart/cart.ts++ | the root Cart and CartRepository, in Python and in TypeScript; Cart's doc comment keeps the integration `---<<Customer/Supplier>>--> Book` with `context: Catalogue`, `aggregate: Book`, `entity: Book` |
| ++catalogue/book/book.py++, ++catalogue/book/book.ts++ | the root Book and BookRepository, in Python and in TypeScript |

## Story: Read Domain Documents And Code <!-- id:st-dsq6e6 -->

### Evidence

| Source | Note |
|--------|------|
| `cdd_guidance/practices/ddd/model/schema.yaml` | a `boundedContext` holds `aggregate`; `mappedTo: contextMapping` with `local`, `remote` and `pattern`; a `repository` `accesses` its `entityRoot`; an `entityRoot` `associates` with entities |
| `cdd_guidance/practices/ddd/model/nodes.py` `DomainEvent` | "One producer aggregate, one or many consumers" |
| `.sessions/release-1-2-fixes/exploratory-testing/closing-brief-round-3.md`, the person's answer 3 | a DDD node has an "is a" edge to the Clean Engineering class read from the same file; nothing is joined on a name alone |
| `.sessions/_backlog/one-thing-one-node-in-the-graph.md`, the person's decisions of 2026-11-22 | one thing written in several formats is one node; a block the domain model draws and the code declares, and an aggregate the model draws and a folder holds, are each one node |
| Defects r3-bolt-01, r3-bolt-02, r3-bolt-05, r3-cog-05 | one bounded context called "bounded context"; no mapping, event or dependency between aggregates; a mapping with no side; a Python repository accessing the TypeScript root; a model's class leaving the graph when code is loaded |

#### Scenario: Read the bounded contexts the domain documents head <!-- id:sc-7b4ec2 -->

*Given* the bookshop holds its ++domain document++s and no ++marker file++ <!-- id:st-i8g4py -->
*When* Claude Code loads the bookshop into the graph <!-- id:st-b112nr -->
*Then* the DDD practice holds the bounded contexts Ordering, Catalogue and Fulfilment, and none called `bounded context` <!-- id:st-1l2wdw -->
  *And* Cart and Order sit under Ordering, Book under Catalogue and Shipment under Fulfilment, each aggregate once <!-- id:st-elwhc1 -->

#### Scenario: Read each integration as a context mapping between two aggregates <!-- id:sc-1btw1e -->

*Given* the bookshop holds its ++domain document++s and no ++marker file++ <!-- id:st-my97ht -->
*When* Claude Code loads the bookshop into the graph <!-- id:st-dn517x -->
*Then* a context mapping leads from Cart to Book with the pattern Customer/Supplier, from Order to Shipment with Open Host / Published Language, and from Shipment to Order with Conformist <!-- id:st-20kome -->
  *And* each mapping sits under the bounded context of the aggregate that has the dependency <!-- id:st-ulcgda -->
  *And* an integration both documents write is one mapping <!-- id:st-o40sxb -->

#### Scenario: Read each event with the aggregate that emits it and the aggregates that consume it <!-- id:sc-lzc23k -->

*Given* the bookshop holds its ++domain document++s and no ++marker file++ <!-- id:st-mvxifm -->
*When* Claude Code loads the bookshop into the graph <!-- id:st-nyskn4 -->
*Then* CartCheckedOut has Cart as its producer and Order as a consumer <!-- id:st-3yuipt -->
  *And* OrderPaid has Order as its producer and Shipment as a consumer <!-- id:st-8ksa3e -->

#### Scenario: Relate the roots a domain model's integrations and calls join <!-- id:sc-bt4xhx -->

*Given* the bookshop holds its ++domain document++s and no ++marker file++ <!-- id:st-mx8w4k -->
*When* Claude Code loads the bookshop into the graph <!-- id:st-7h3guw -->
*Then* the root Cart associates with the root Book, Order with Shipment, and Shipment with Order <!-- id:st-ng778q -->
  *And* Cart depends on BookRepository and OrderRepository, which its operations call, on Order, which `checkOut()` returns, and on CartLine, which it composes <!-- id:st-lgfya3 -->

#### Scenario: Find a domain model written after the template conforms to the schema <!-- id:sc-e4zxdc -->

*Given* the bookshop holds its ++domain document++s and no ++marker file++ <!-- id:st-wo6hyh -->
*When* Claude Code checks conforms-to-schema on the DDD practice <!-- id:st-8esn7w -->
*Then* no violation is reported <!-- id:st-4azxr7 -->
  *And* Book, which integrates with no other aggregate, is not asked for an associates relationship <!-- id:st-ub4iit -->

#### Scenario: Link a mapping's sides to aggregates whose folders are named in lower case <!-- id:sc-sesxt5 -->

*Given* the bookshop holds its code <!-- id:st-31r0n4 -->
*When* Claude Code loads the bookshop into the graph <!-- id:st-r0es9w -->
*Then* the mapping `Cart → Catalogue · Book` of ++ordering/.context/bounded-context.md++ has the aggregate `cart` as its local side and the aggregate `book` as its remote side <!-- id:st-q88bc9 -->

## Story: Join Domain Blocks Across Documents And Code <!-- id:st-f9g1yl -->

#### Scenario: Link a block to the block written in its own language <!-- id:sc-onvblk -->

*Given* the bookshop holds its code <!-- id:st-jsrmeg -->
*When* Claude Code loads the bookshop into the graph <!-- id:st-0p64gp -->
*Then* CartRepository of ++ordering/cart/cart.py++ accesses the root Cart of ++ordering/cart/cart.py++, and CartRepository of ++ordering/cart/cart.ts++ the root Cart of ++ordering/cart/cart.ts++ <!-- id:st-0cbfl6 -->
  *And* the root Cart of ++ordering/cart/cart.py++ associates with the root Book of ++catalogue/book/book.py++, which its doc comment's integration reaches, and the TypeScript Cart with the TypeScript Book <!-- id:st-wkxosh -->

#### Scenario: Join a building block to the Clean Engineering class it is <!-- id:sc-9kf39h -->

*Given* the bookshop holds its code <!-- id:st-l9uund -->
*When* Claude Code loads the bookshop into the graph <!-- id:st-jluhn3 -->
*Then* the ++declared block++ Cart of ++ordering/cart/cart.py++ has an `isA` edge to the Clean Engineering class Cart read from ++ordering/cart/cart.py++ <!-- id:st-028sir -->

#### Scenario: Hold a block the domain model draws and the code declares as one node <!-- id:sc-uzp6i5 -->

*Given* a project holds `src/.context/domain-model.md`, which draws the root Cart in the aggregate Cart, and `src/cart/cart.py`, which declares the class Cart as an aggregate root <!-- id:st-bwzv34 -->
*When* Claude Code loads the project into the graph <!-- id:st-s5zf2k -->
*Then* the DDD practice holds one root Cart, the ++declared block++ of `src/cart/cart.py`, which keeps the card in the domain model as its place in markdown, because its folder `cart` is named for the aggregate the document draws the class in <!-- id:st-92t93v -->
  *And* it holds one aggregate Cart, the one the folder `src/cart` holds, which keeps the document's section as its place in markdown <!-- id:st-f9zzjk -->
  *And* no edge joins one format to another <!-- id:st-wyfu25 -->

#### Scenario: Give a bounded context the aggregates its file links <!-- id:sc-ygw8d6 -->

Observed (`cdd_guidance/practices/ddd/reading/graph_reading_spec.py`). Written after the person's answer of 2026-11-21: a bounded context's file names each aggregate as a link to its heading in the domain model.

*Given* `ordering/.context/bounded-context.md` names, under `Aggregates:`, the link `[Cart](../../.context/domain-model.md#shopping-cart)` <!-- id:st-z0nicd -->
  *And* `.context/domain-model.md` heads the aggregates Shopping Cart and Order under `## Ordering | custom` <!-- id:st-brpwsb -->
*When* Claude Code loads the project into the graph <!-- id:st-fjrx8u -->
*Then* the bounded context Ordering owns the aggregate Shopping Cart, the one at the heading its link opens <!-- id:st-3dwn3e -->
  *And* it does not own Order, which its file does not link, though the domain model heads it under the context's name <!-- id:st-882kbc -->
  *And* the context mapping `Cart → Catalogue · Book` its file lists has a `local` edge to Shopping Cart, the aggregate its link shows as Cart <!-- id:st-4qi54y -->

#### Scenario: Give a bounded context an aggregate the domain model heads under another name <!-- id:sc-00ardg -->

Observed (`cdd_guidance/practices/ddd/reading/graph_reading_spec.py`).

*Given* `catalogue/.context/bounded-context.md` names the link `[Book](../../.context/domain-model.md#book)` <!-- id:st-1l283u -->
  *And* `.context/domain-model.md` heads the aggregate Book under `## Library | custom` <!-- id:st-f4n5tg -->
*When* Claude Code loads the project into the graph <!-- id:st-nf6fhk -->
*Then* the bounded context Catalogue owns the aggregate Book <!-- id:st-s9bdup -->

#### Scenario: Read a bounded context that names its aggregates in plain words by name <!-- id:sc-9d9sbu -->

Observed (`cdd_guidance/practices/ddd/reading/graph_reading_spec.py`).

*Given* `ordering/.context/bounded-context.md` names its aggregates in plain words and writes no link <!-- id:st-cum1a6 -->
  *And* `.context/domain-model.md` heads the aggregates Shopping Cart and Order under `## Ordering | custom` <!-- id:st-0achn3 -->
*When* Claude Code loads the project into the graph <!-- id:st-5bogmi -->
*Then* the bounded context Ordering owns Shopping Cart and Order, the aggregates the domain model heads under its name <!-- id:st-ql4bb5 -->
