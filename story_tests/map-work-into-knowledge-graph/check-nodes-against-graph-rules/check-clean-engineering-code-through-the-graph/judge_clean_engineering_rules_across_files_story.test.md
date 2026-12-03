---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Check Clean Engineering Code Through The Graph <!-- id:ep-5epdhi -->

Story map: [Check Clean Engineering Code Through The Graph](../../../../.context/story-map.md#e-check-clean-engineering-code-through-the-graph). Session release-1-2-fixes.

**Evidence mode.** Every scenario here is *Observed*: it holds today and names the code that runs it, the rules in `cdd_guidance/practices/clean_engineering/rules/` reading the facts `reading/compared_facts.py` records across the graph, with each example in `rules/fixtures/cross_file_examples.py`; `rules/cross_file_rules_spec.py` and the story test beside this file run them. Built on 2026-11-22, step 2 of `.sessions/_backlog/check-clean-engineering-across-files.md`.

### Domain terms

- ++rule of scope all++ — a graph rule about how files use one another, which validate runs over the whole working copy whatever paths it is given, reporting what it finds outside them marked. A judged one lists its candidates outside those paths only when validate is asked for the judged pass.
- ++candidate++ — what a rule lists for a judge or a person to read; it is never a violation. A checked rule may list a candidate beside the violations it decides.
- ++own names++ — the names a body gives its own values: its parameters and its locals.

> In steps: the billing project holds `billing/invoice.py`, whose class Invoice totals its lines, and `shipping/parcel.py`, whose class Parcel costs its items; the desk project holds a Desk, a Clerk, an Archive, and a Board; the checks project holds a registry of the checks Alpha, Beta, and Gamma; the store project holds a Cart and a Till; and the shop project holds the modules shop, pricing, stock, and tax, each with its module card.

## Story: Judge Clean Engineering Rules Across Files <!-- id:st-e38lug -->

### Evidence

Observed (`operation_checks.py` `EliminateDuplication`, `UseConsistentNaming`; `cross_file_rules.py` `HoldStateOnTheObject`, `SeamNamesCurrentCode`; `coupling_rules.py` `DoNotInventParallelObjectModels`).

#### Scenario: List operations in different files that do the same work, once as a group <!-- id:sc-5nktt7 -->

*Given* Invoice.total in `billing/invoice.py` and Parcel.cost in `shipping/parcel.py` total their lines with the same four statements, each under own names of its own <!-- id:st-9vp1vr -->
*When* the graph rules run <!-- id:st-3qocqu -->
*Then* eliminate-duplication lists both operations in one candidate <!-- id:st-11x2my -->

#### Scenario: Report a body copied word for word <!-- id:sc-rvt5ol -->

*Given* Invoice.total and Parcel.total have the same body, word for word <!-- id:st-kv2nsf -->
*When* the graph rules run <!-- id:st-fyiz39 -->
*Then* eliminate-duplication reports Parcel.total as a violation the graph decides <!-- id:st-b1d2a7 -->
  *And* it lists no group of the two beside it <!-- id:st-xj2b0u -->

#### Scenario: List two verbs for one concept <!-- id:sc-yslt2d -->

*Given* Cart has get_order and Till has fetch_order <!-- id:st-7zk3xb -->
*When* the graph rules run <!-- id:st-qkb9j4 -->
*Then* use-consistent-naming lists both operations, the target order, and the verbs fetch and get <!-- id:st-xtllg2 -->

#### Scenario: Report a module card the code has moved on from <!-- id:sc-bmu242 -->

*Given* the shop card names Basket in its seam and stock and `ledger/books` as dependencies, and the shop code imports tax <!-- id:st-895uu2 -->
*When* the graph rules run <!-- id:st-06vkk4 -->
*Then* seam-names-current-code reports the seam term, the dependency not imported, the dependency that is no folder, and the import the card does not name <!-- id:st-dmth90 -->
  *And* each is a violation the graph decides, not a candidate <!-- id:st-9v59f7 -->

#### Scenario Outline: Report each rule's failing example and pass its repaired example <!-- id:sc-uxum7b -->

*Given* the failing example and the repaired example of <rule> <!-- id:st-xzsrmq -->
*When* the graph rules run <!-- id:st-w62ixf -->
*Then* <rule> lists the failing example <!-- id:st-90u0lt -->
  *And* it lists nothing in the repaired example <!-- id:st-ehgcwk -->

| rule |
| --- |
| eliminate-duplication |
| hold-state-on-the-object-not-in-parameters |
| do-not-invent-parallel-object-models |
| use-consistent-naming |
| seam-names-current-code |

#### Scenario: Run each rule over the whole working copy <!-- id:sc-mqdkxq -->

*Given* the rules that compare files <!-- id:st-pva3bp -->
*When* validate is given paths <!-- id:st-7n56mr -->
*Then* each rule still runs over the whole working copy <!-- id:st-x356xi -->

## Story: Judge Passed Parameters And Second Registries <!-- id:st-awrldv -->

#### Scenario: List a parameter handed down to two other classes <!-- id:sc-6ov56y -->

*Given* Desk.open hands its session to Clerk.file, which hands it to Archive.store <!-- id:st-dy507y -->
*When* the graph rules run <!-- id:st-u9dfkw -->
*Then* hold-state-on-the-object-not-in-parameters lists Desk.open, naming the session and each operation it passes <!-- id:st-fkully -->

#### Scenario: Pass a parameter handed between one class's own operations, or to a constructor <!-- id:sc-sr4y67 -->

*Given* Desk.open hands its session only to Desk's own operations, or to the constructor of the Clerk made for it <!-- id:st-11txod -->
*When* the graph rules run <!-- id:st-2kf3id -->
*Then* hold-state-on-the-object-not-in-parameters lists nothing <!-- id:st-vb48jv -->

#### Scenario: List a class every operation of which takes the same parameter <!-- id:sc-f8ethk -->

*Given* each of Board's three operations takes a ticket <!-- id:st-dhdfg5 -->
*When* the graph rules run <!-- id:st-gus65y -->
*Then* hold-state-on-the-object-not-in-parameters lists Board <!-- id:st-64okkm -->

#### Scenario: List a second registry of the same classes <!-- id:sc-1mq224 -->

*Given* `report/listing.py` lists Alpha, Beta and Gamma, which `checks/registry.py` already holds <!-- id:st-nfjxne -->
*When* the graph rules run <!-- id:st-bbml6q -->
*Then* do-not-invent-parallel-object-models lists both collections and the classes they share <!-- id:st-lercg1 -->

#### Scenario: Pass a list of exported names, and one that spells the classes' names as labels <!-- id:sc-fnvrbt -->

*Given* `checks/__init__.py` exports Alpha, Beta and Gamma in `__all__`, and `report/listing.py` lists their names as strings <!-- id:st-sckar5 -->
*When* the graph rules run <!-- id:st-vm2f7f -->
*Then* do-not-invent-parallel-object-models lists nothing <!-- id:st-cqrzco -->
