---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Read Practice Trees From Source <!-- id:ep-9phg8j -->

Story map: [Read Practice Trees From Source](../../../../.context/story-map.md#e-read-practice-trees-from-source). Session release-1-2-fixes.

**Evidence mode.** Every scenario here is *Observed*: it holds for the practices' graph readings today and names the spec that runs it. They were written after exploratory testing (defects widget-18, widget-21) showed a file could drop out of the graph without a word.

### Domain terms

- ++module card++ — a folder's `.context/module-context.md`, which makes the folder a module; a folder without one is a package.
- ++byte-order mark++ — the three bytes some editors put at the start of a UTF-8 file.

> In steps: the bookshop's files are the examples below.

## Examples

### source files of the bookshop project

| file | holds |
| --- | --- |
| ++src/order.py++ | `class Order(:`, which is not Python; `src` has no module card |
| ++src/other.py++ | the class Other |
| ++shop/bom.py++ | the class BomOnly, after a byte-order mark |

## Story: Read Modules Classes And Operations <!-- id:st-0j43ec -->

### Evidence

| Source | Note |
|--------|------|
| `cdd_guidance/practices/clean_engineering/clean_engineering.md` `source-parses` | "A file that does not parse is read into no classes, so every other rule passes it without looking" |
| `cdd_guidance/practices/clean_engineering/reading/code_read.py` `CodeRead._parsed` | "A file that does not parse is kept with the reason, so the source-parses rule reports it" |
| Defect widget-18 | a file that did not parse in a folder with no module card, and a valid file that started with a byte-order mark, left the graph with no violation |

#### Scenario: Report a file that does not parse in a folder with no module card <!-- id:sc-rvzchr -->

Observed (`cdd_guidance/practices/clean_engineering/rules/practice_wide_rules_spec.py`, "source-parses").

*Given* ++src/order.py++ is not Python and `src` has no ++module card++ <!-- id:st-fq25no -->
*When* the Knowledge Graph reads the bookshop project for Clean Engineering <!-- id:st-5p9ojt -->
*Then* the package `src` carries a source-parses violation naming ++src/order.py++ <!-- id:st-ml1tdw -->
  *And* the class Other of ++src/other.py++ is in the graph <!-- id:st-man23i -->

#### Scenario: Read a byte-order mark as the file's start <!-- id:sc-10tsjh -->

Observed (`cdd_guidance/practices/clean_engineering/model/graph_reading_spec.py`; `practice_wide_rules_spec.py`).

*Given* ++shop/bom.py++ starts with a ++byte-order mark++ <!-- id:st-zpbfb4 -->
*When* the Knowledge Graph reads the bookshop project for Clean Engineering <!-- id:st-29zdds -->
*Then* the class BomOnly is in the graph <!-- id:st-pz5b1u -->
  *And* no source-parses violation names ++shop/bom.py++ <!-- id:st-msm545 -->

#### Scenario: Join a call to the operation its receiver names <!-- id:sc-ac9sf5 -->

Observed (`cdd_guidance/practices/clean_engineering/model/graph_bookshop_spec.py`). Source: the person's answer 3 of 2026-11-20, "Nothing is joined on a name alone: a call or a link goes to the node the file's own imports, path or link target name"; defect r3-widget-09.

*Given* Cart and Order both have an operation `total`, and Shipment's `dispatch` calls `self.order.total()` where `order` is typed Order <!-- id:st-6m2w2r -->
  *And* ExpressShipment extends Shipment and its constructor calls `super().__init__` <!-- id:st-h39naz -->
*When* the Knowledge Graph reads the bookshop project for Clean Engineering <!-- id:st-x497yv -->
*Then* `Shipment.dispatch` invokes `Order.total` and not `Cart.total` <!-- id:st-akh3ei -->
  *And* `ExpressShipment.__init__` invokes `Shipment.__init__` and no other class's constructor <!-- id:st-8wjmek -->
  *And* a read of `self.order.payment.authorised` is joined to `Order.payment` and `Payment.authorised`, not to every property of those names <!-- id:st-em8thg -->

#### Scenario: Read a constructor's fields, a base class and a list's class <!-- id:sc-usjvd5 -->

Observed (`graph_bookshop_spec.py`). Source: `clean_engineering/model/schema.yaml`, class, `baseClass?: class`, `dependsOn?: [class]`, `participants?: [operation | property]`; defect r3-widget-10.

*Given* the bookshop's Python classes assign their fields in `__init__`, such as `self.lines: list[CartLine] = []` <!-- id:st-imx2t5 -->
*When* the Knowledge Graph reads the bookshop project for Clean Engineering <!-- id:st-i15miu -->
*Then* each public field a constructor assigns is a property of its class <!-- id:st-6fm24x -->
  *And* ExpressShipment has a baseClass edge to Shipment <!-- id:st-upkyzj -->
  *And* Cart depends on CartLine, the class its list holds <!-- id:st-z3tt81 -->
  *And* `Catalogue.search`, which returns `list[Book]`, returns Book <!-- id:st-nb8ir1 -->

#### Scenario: Hold a class its model document describes and its code declares as one node <!-- id:sc-yzg0vs -->

Observed (`graph_bookshop_spec.py`, `graph_reading_spec.py`). Source: the person's decisions of 2026-11-22, "One thing is one node in the graph" (`.sessions/_backlog/one-thing-one-node-in-the-graph.md`), which replace their answer 3 of 2026-11-20 that the two were two nodes with an edge; defect r3-widget-08.

*Given* each module of the bookshop holds a class model in `.context` and the Python that declares its classes <!-- id:st-uqy0n4 -->
*When* the Knowledge Graph reads the bookshop project for Clean Engineering <!-- id:st-pgu445 -->
*Then* each class is one node, at its lines in the code <!-- id:st-117i32 -->
  *And* the node keeps its card in its own module's model as its place in markdown <!-- id:st-8nqjzz -->
  *And* the node keeps the code's measures and the stereotypes the model gives it <!-- id:st-jl462s -->
  *And* an operation only the model declares is a node under the class, at the model's line, read at the model fidelity <!-- id:st-h9sq0s -->
  *And* no edge joins one format to another <!-- id:st-qvs5hy -->

#### Scenario: Keep a model's class apart when its module's code cannot tell which class it means <!-- id:sc-7pxxni -->

Observed (`graph_reading_spec.py`).

*Given* a module's model describes the class Ledger, and two files of the module's code each declare a class Ledger <!-- id:st-h4dvne -->
*When* the Knowledge Graph reads the project for Clean Engineering <!-- id:st-621r8z -->
*Then* the model's Ledger is a node of its own at its card, beside the two classes of code <!-- id:st-maax37 -->
  *And* a model of another module that describes Ledger is a node of its own too, since the module, not the name, says which class a model means <!-- id:st-k37hyf -->

#### Scenario: Group a class's properties apart from a property named for the group <!-- id:sc-movfld -->

Found by the hardening regression run, 2026-11-26 (`bolt-4-property-named-properties-is-its-own-parent.md`): `OoadClass.properties` took the place of the group its class's properties sit under, so it hung under itself and a validate's save walked up from it without end.

*Given* the class Ledger holds the property properties, a list of Entry, and the property total <!-- id:st-bb5f3l -->
*When* the Knowledge Graph reads the project for Clean Engineering <!-- id:st-z4gxtg -->
*Then* Ledger's properties sit under the group named properties, and neither hangs under a property <!-- id:st-bybzhl -->
  *And* a validate on the practices folder, whose OoadClass has such a property, answers with its graph report <!-- id:st-q6igxp -->

## Story: Read A Class's Concepts As Nodes <!-- id:st-hyldhb -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/group-members-by-concept-in-the-knowledge-graph/discovery-decision.md` | a concept is a node between a class and the members that serve it; members stay the class's own (decided with the person, 2026-12-02) |
| `cdd_guidance/practices/clean_engineering/clean_engineering.md`, model Guidance | "Gather a class's members by the concept they serve, when it has more than one" |
| `cdd_guidance/practices/clean_engineering/model/concepts.py` | every format writes a `concept: Lines` comment, and a card a `// Lines` line, above the first member of each concept |

### Domain terms

- ++concept++ — the part of a class's responsibility a group of its members serves, named as the class's responsibility bullet names it.

### Examples

#### the bookshop's Cart

| member | kind | concept |
| --- | --- | --- |
| ++id++ | property | |
| ++lines++ | property | Lines |
| ++addLine++ | operation | Lines |
| ++total++ | property | Price |
| ++applyVoucher++ | operation | Price |

#### Scenario: Read each concept a class card names as a node holding its members <!-- id:sc-79vuvk -->

Requested (2026-12-02, `.sessions/group-members-by-concept-in-the-knowledge-graph/discovery-decision.md`).

*Given* the bookshop's model card of ++Cart++ writes ++id++ first, then ++lines++ and ++addLine++ under `// Lines`, then ++total++ and ++applyVoucher++ under `// Price` <!-- id:st-hqydol -->
*When* the Knowledge Graph reads the bookshop project for Clean Engineering <!-- id:st-uuffux -->
*Then* ++Cart++ holds the concepts Lines and Price, in that order <!-- id:st-u4q7s9 -->
  *And* Lines groups ++lines++ and ++addLine++, and Price groups ++total++ and ++applyVoucher++ <!-- id:st-o3kake -->
  *And* ++id++ belongs to no concept <!-- id:st-aqmadr -->

#### Scenario: Keep a concept's members the class's own <!-- id:sc-aldbfo -->

Requested (2026-12-02, `.sessions/group-members-by-concept-in-the-knowledge-graph/discovery-decision.md`).

*Given* the bookshop's model card of ++Cart++ gathers ++addLine++ under `// Lines` <!-- id:st-xng2ok -->
  *And* a step of Place Order invokes ++addLine++ <!-- id:st-h0t5b9 -->
*When* the Knowledge Graph reads the bookshop project for Clean Engineering and Stories <!-- id:st-f9ckkl -->
*Then* ++addLine++ is an operation of ++Cart++ with the same node as before it served a concept <!-- id:st-bblc54 -->
  *And* the step invokes that node <!-- id:st-a9ayi4 -->

#### Scenario: Read code's concept comments as the same concepts <!-- id:sc-jhpmve -->

Requested (2026-12-02, `.sessions/group-members-by-concept-in-the-knowledge-graph/discovery-decision.md`).

*Given* the bookshop's `cart.py` writes `# concept: Lines` above `lines` and above `add_line`, and `# concept: Price` above `total` and above `apply_voucher` <!-- id:st-y843ta -->
*When* the Knowledge Graph reads the bookshop project for Clean Engineering <!-- id:st-ge835t -->
*Then* the class Cart holds the concepts Lines and Price, each once <!-- id:st-y31bpv -->
  *And* Lines groups `lines` and `add_line` <!-- id:st-5895dl -->

#### Scenario: Write a class's concepts back in every format <!-- id:sc-lvzxs6 -->

Requested (2026-12-02, `.sessions/group-members-by-concept-in-the-knowledge-graph/discovery-decision.md`).

*Given* the class ++Cart++ holds the concepts Lines and Price <!-- id:st-ijp003 -->
*When* the model is rendered to draw.io, a board, JSON, Python and TypeScript, and each is read back <!-- id:st-elbzyw -->
*Then* each reading holds ++Cart++ with the concepts Lines and Price grouping the same members <!-- id:st-0ejcgm -->
