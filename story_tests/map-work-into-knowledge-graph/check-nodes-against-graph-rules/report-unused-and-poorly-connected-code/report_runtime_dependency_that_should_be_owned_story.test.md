---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Report Unused And Poorly Connected Code <!-- id:ep-l43w8d -->

Story map: [Report Unused And Poorly Connected Code](../../../../.context/story-map.md#e-report-unused-and-poorly-connected-code). Session release-1-2-fixes.

**Evidence mode.** Every scenario here is *Observed*: it holds today and names the code that runs it, `cdd_guidance/practices/clean_engineering/rules/cross_file_rules.py` (`PutLogicOnTheOwningResource`) reading the fact `reading/owned_dependencies.py` records, with each example in `rules/fixtures/cross_file_examples.py`; `rules/cross_file_rules_spec.py` and the story test beside this file run them. Built on 2026-11-22, step 2 of `.sessions/_backlog/check-clean-engineering-across-files.md`.

### Domain terms

- ++dependency++ — an edge the graph records from one class of the code to another class it creates, calls, or reads, with how the class reaches the other (created on each call, created in the constructor, looked up by name, held as a field, handed in as a parameter) and the operations it reaches it from.
- ++candidate++ — what a judged rule lists for a judge or a person to read; it is never a violation. A judged rule of scope all lists its candidates in the paths a validate is given on every validate, and over the rest of the working copy only when the validate asks for the judged pass.

> In steps: the shop project holds `shop/price_list.py`, whose class PriceList is made from a currency, `shop/depot.py`, whose class Depot a class operation finds by name, `shop/note.py`, whose class Note shows a message, and `shop/cart.py`, whose class Cart totals the cart.

## Story: Report Runtime Dependency That Should Be Owned <!-- id:st-oxzrsm -->

### Evidence

Observed (`cross_file_rules.py` `PutLogicOnTheOwningResource`, `owned_dependencies.py` `DependenciesToOwn`). The rule is `put-logic-on-the-owning-resource`, judged, of scope all.

#### Scenario: List a class that builds another on each call from strings <!-- id:sc-2y0vff -->

*Given* Cart's operation total builds `PriceList("usd")` on each call <!-- id:st-gd9e2h -->
*When* the graph rules run <!-- id:st-4bljj7 -->
*Then* put-logic-on-the-owning-resource lists Cart as a candidate, saying it builds a PriceList on each call in total <!-- id:st-7akpdd -->
  *And* the candidate names Cart as the owner to consider, with the PriceList as a part it builds once and keeps (composition) or one handed to it and held (association) <!-- id:st-kgj2y0 -->

#### Scenario: List a class that looks another up by name <!-- id:sc-7qxpcc -->

*Given* Cart's operation park finds a Depot by name, `Depot.named("north")` <!-- id:st-ot8aem -->
*When* the graph rules run <!-- id:st-6ak4p0 -->
*Then* put-logic-on-the-owning-resource lists Cart as a candidate, saying it looks up a Depot by name in park <!-- id:st-p0m1m0 -->

#### Scenario Outline: Pass a dependency that is owned or handed in <!-- id:sc-zhk1dg -->

*Given* Cart reaches PriceList <how> <!-- id:st-oqtyhy -->
*When* the graph rules run <!-- id:st-9iu7av -->
*Then* put-logic-on-the-owning-resource lists nothing <!-- id:st-lrd3yo -->

| how |
| --- |
| through a field that holds the PriceList it was handed |
| through a PriceList handed to the operation as a parameter |
| through the PriceList its constructor builds and keeps |

#### Scenario: Pass a class built on each call from a formatted message <!-- id:sc-xusxnq -->

*Given* Cart's operation warn builds `Note(f"no price for {sku}")` on each call <!-- id:st-yqt0fe -->
*When* the graph rules run <!-- id:st-ooeo0b -->
*Then* put-logic-on-the-owning-resource lists nothing <!-- id:st-2ldjhm -->

#### Scenario: Report a rule's failing example and pass its repaired example <!-- id:sc-x7rew0 -->

*Given* the failing example, where Cart builds a PriceList on each call, and the repaired example, where Cart holds the PriceList it is handed <!-- id:st-g2zjum -->
*When* the graph rules run <!-- id:st-6w55u4 -->
*Then* put-logic-on-the-owning-resource lists the failing example <!-- id:st-kfbl9t -->
  *And* it lists nothing in the repaired example <!-- id:st-jgxp9m -->

#### Scenario: List the candidates outside the paths given only when validate asks for the judged pass <!-- id:sc-6jsox4 -->

*Given* Cart builds a PriceList on each call in `shop/cart.py` <!-- id:st-cfecss -->
*When* Claude Code validates clean-engineering-model on `docs` without the judged pass <!-- id:st-fj1lg5 -->
*Then* the report lists no put-logic-on-the-owning-resource candidate <!-- id:st-dw9mc0 -->
  *And* validated on `shop` without the judged pass, it lists the candidate, as it lists every candidate in the paths given <!-- id:st-aqkfnv -->
  *And* validated on `docs` with the judged pass, it lists the candidate in `shop/cart.py`, marked as found outside the paths given <!-- id:st-0gnpga -->
