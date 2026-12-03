---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Report Unused And Poorly Connected Code <!-- id:ep-l43w8d -->

Story map: [Report Unused And Poorly Connected Code](../../../../.context/story-map.md#e-report-unused-and-poorly-connected-code). Session release-1-2-fixes.

**Evidence mode.** Every scenario here is *Observed*: it holds today and names the code that runs it, `cdd_guidance/practices/clean_engineering/rules/code_use.py` and `code_use_rules.py`, with each rule's failing and repaired shop in `rules/code_use_examples.py`. Built on 2026-11-22 from the person's decisions in `.sessions/_backlog/check-clean-engineering-across-files.md`.

### Domain terms

- ++use++ — an edge between a class and another class (it extends, holds, creates, calls, reads, or is handed the other), a call from another class's member or from a module's function into one of its members, or a way the project reaches code besides calls and imports, as its `.context/config.json` names them under `code_reach`. A call from a spec or test code is no use: code only its own spec keeps alive is deleted with that spec.
- ++member++ — an operation, a private operation, or a property, of a class or of a module (a module's function). A module's constant is not read as a member, so no rule asks whether it is used.
- ++unseen call++ — a call the read could join to no class, because the value it is made on has no type the code says (an untyped parameter, `Any`) or for another reason (a hint naming no class read). Calls on objects from outside the code read cannot reach the project's own classes, so they do not count.

> In steps: the shop project's shop module (`shop/`) holds `cart.py`, whose class Cart adds lines and totals them, and `till.py`, whose class Till holds a cart and rings a line up on it; its orders module starts the shop from `main`, the entry point its config names.

## Story: Report Unused Class For Deletion <!-- id:st-u634wt -->

### Evidence

Observed (`code_use_rules.py` `DeleteUnusedClasses`, `DeleteUnusedOperations`, `CheckUseTheGraphCannotSee`).

#### Scenario: Report a class nothing uses for deletion <!-- id:sc-2pktt6 -->

*Given* `cart.py` also holds the class Coupon, which no class uses and which uses no class <!-- id:st-3ypj6i -->
*When* the graph rules run <!-- id:st-1usjpn -->
*Then* delete-unused-classes reports Coupon as no use, to delete with its specs <!-- id:st-dqlpxu -->
  *And* delete-unused-operations reports none of Coupon's operations, which go with it <!-- id:st-88o0fm -->

#### Scenario: Report a class of the model nothing uses, before its code is written <!-- id:sc-m3wjk6 -->

Observed (`code_fidelity_rules_spec.py`). The person's decisions of 2026-11-22 (`.sessions/_backlog/one-thing-one-node-in-the-graph.md`): a class written in a model document and in code is one node, so the rules about use judge each fidelity.

*Given* the shop module's class model describes the class Voucher, whose operations have no bodies, and no class uses it <!-- id:st-o5otry -->
*When* the graph rules run <!-- id:st-yfz25i -->
*Then* delete-unused-classes reports Voucher as no use, as it reports a class of code nobody uses <!-- id:st-7cc03v -->

#### Scenario: Pass a class another class uses <!-- id:sc-6dt2fr -->

*Given* the till takes a Coupon off each line it rings up <!-- id:st-bddlpl -->
*When* the graph rules run <!-- id:st-g96ljm -->
*Then* delete-unused-classes reports nothing <!-- id:st-wr34eu -->

#### Scenario: Report an operation, a private operation, a property and a module function nothing uses for deletion <!-- id:sc-o9hw3n -->

*Given* Cart also has the operation clear, the private operation recount and the property empty, which nothing calls or reads <!-- id:st-b13sko -->
  *And* `cart.py` holds the function count_lines, which Cart's total calls, and the function count_twice, which nothing calls <!-- id:st-kvx16z -->
*When* the graph rules run <!-- id:st-v41uk6 -->
*Then* delete-unused-operations reports clear, recount, empty and count_twice as no use, to delete with their specs <!-- id:st-x5jb1v -->
  *And* it does not report count_lines, which its own file uses <!-- id:st-gjbsca -->

#### Scenario: Pass operations, private operations and properties that are used <!-- id:sc-nzpj43 -->

*Given* count_twice is deleted, the cart's clear calls its own recount, and the till clears the cart once it has rung a line up, when the cart is not empty <!-- id:st-c5pnou -->
*When* the graph rules run <!-- id:st-8q6p08 -->
*Then* delete-unused-operations reports nothing <!-- id:st-gugmyg -->

## Story: Count Indirect Uses Before Reporting Deletion <!-- id:st-fo5oax -->

#### Scenario: Count a use from example code only when production imports it <!-- id:sc-jzk6kj -->

*Given* the class Printer, which only the receipt examples use, a file named as example code that nothing in production imports <!-- id:st-01r03a -->
*When* the graph rules run <!-- id:st-524fcc -->
*Then* delete-unused-classes reports Printer as no use <!-- id:st-ad2n0a -->
  *But* once the till rings up the receipt example, so production imports the example code and runs it, delete-unused-classes reports nothing <!-- id:st-3bmiq6 -->

#### Scenario: Count no use from spec support the project's config names as test code <!-- id:sc-uwlz9f -->

*Given* the class Printer, which only the print checks use, spec support kept under a production name <!-- id:st-tctjp8 -->
*When* the graph rules run <!-- id:st-l1xo2y -->
*Then* delete-unused-classes reports nothing, since the print checks read as production code <!-- id:st-705p3e -->
  *But* once the shop's config names the print checks as test code under `test_code`, delete-unused-classes reports Printer as no use <!-- id:st-6jidvj -->

#### Scenario: List a member a library outside the code read may call as a candidate, not a violation <!-- id:sc-58r97j -->

*Given* the shop's start builds a ShopFormatter, which extends a formatter from a library outside the code read <!-- id:st-4fxyyk -->
  *And* nothing the read sees calls ShopFormatter's example_passed <!-- id:st-zd1ddi -->
*When* the graph rules run <!-- id:st-heboss -->
*Then* check-use-the-graph-cannot-see lists example_passed as a candidate for a reading <!-- id:st-h5kavw -->
  *And* delete-unused-operations does not report it, since the library may call it as an override <!-- id:st-7w6qo6 -->

#### Scenario: Count a call through a protocol as a use of each class that satisfies it <!-- id:sc-3hpsjo -->

*Given* Book has price and label, and nothing calls them <!-- id:st-xsyrn6 -->
*When* the graph rules run <!-- id:st-jbfjil -->
*Then* delete-unused-operations reports price and label as no use <!-- id:st-ulmguz -->
  *But* once the till prices whatever satisfies the protocol Priced, which Book satisfies by shape, delete-unused-operations reports nothing <!-- id:st-o61ltm -->

#### Scenario: List a class an unseen call may use as a candidate, not a violation <!-- id:sc-6j5esy -->

*Given* `cart.py` also holds the classes Coupon and Voucher, which no class uses, and which each have value <!-- id:st-q513k1 -->
  *And* the till takes value off an offer whose class no hint says <!-- id:st-reeg5i -->
*When* the graph rules run <!-- id:st-65sao5 -->
*Then* check-use-the-graph-cannot-see lists Coupon and Voucher as candidates for a reading <!-- id:st-rn4tna -->
  *And* delete-unused-classes reports nothing <!-- id:st-uwsl8k -->

## Story: Report Operation Used Only Inside Its Module <!-- id:st-q03aa4 -->

### Evidence

Observed (`code_use_rules.py` `MakeModuleOnlyOperationsPrivate`).

#### Scenario: List a public operation only its own module calls <!-- id:sc-owimib -->

*Given* only the till, in the shop module, calls the cart's add and total <!-- id:st-81afhl -->
*When* the graph rules run <!-- id:st-p2cmsd -->
*Then* make-module-only-operations-private lists add and total as candidates for a reading <!-- id:st-3xc8lv -->

#### Scenario: Pass a public operation another module calls <!-- id:sc-vvgqyn -->

*Given* the till sits in the orders module, and an app folder starts the shop <!-- id:st-8w1qsc -->
*When* the graph rules run <!-- id:st-ic9bya -->
*Then* make-module-only-operations-private lists nothing <!-- id:st-6cwakr -->

## Story: Report Disconnected Class <!-- id:st-kktr25 -->

### Evidence

Observed (`code_use_rules.py` `ConnectDisconnectedClasses`).

#### Scenario: List a class joined to others only by inheritance <!-- id:sc-ftn4te -->

*Given* `receipt.py` holds Receipt, which extends Printable, and no class holds, creates or calls either <!-- id:st-gj20ex -->
*When* the graph rules run <!-- id:st-5xyvvx -->
*Then* connect-disconnected-classes lists Printable and Receipt as candidates, each naming the relationship that may be missing <!-- id:st-9l31xu -->

#### Scenario: Pass a class a way the project reaches code holds, such as a registry or a publishing decorator <!-- id:sc-nzct6x -->

*Given* Receipt is registered with the printers registry, which holds it <!-- id:st-gxe7zy -->
*When* the graph rules run <!-- id:st-z458zx -->
*Then* connect-disconnected-classes lists neither Receipt nor Printable, which the registry connects <!-- id:st-g2muof -->

#### Scenario: Pass a class another class holds <!-- id:sc-8pq1nz -->

*Given* the till holds the receipt it prints <!-- id:st-7qvvqk -->
*When* the graph rules run <!-- id:st-3hwd4o -->
*Then* connect-disconnected-classes lists nothing <!-- id:st-u21zaq -->

## Story: Report One-Class Package <!-- id:st-wjg9nq -->

### Evidence

Observed (`code_use_rules.py` `MergeOneClassPackages`).

#### Scenario: List a package that holds one class <!-- id:sc-evops1 -->

*Given* the shop module's coupons package, a folder with no module card, holds only Coupon <!-- id:st-nc28fu -->
*When* the graph rules run <!-- id:st-gvvlds -->
*Then* merge-one-class-packages lists coupons as a candidate to merge, delete or model <!-- id:st-ss7k0x -->

#### Scenario: Pass a package that holds several classes <!-- id:sc-6tg336 -->

*Given* the coupons package holds Coupon and Voucher <!-- id:st-nq5wqm -->
*When* the graph rules run <!-- id:st-sbwkbk -->
*Then* merge-one-class-packages lists nothing <!-- id:st-bycwty -->

#### Scenario: List a one-class package whose only other file is its README <!-- id:sc-ovjlc6 -->

*Given* the coupons package holds only Coupon <!-- id:st-bdjris -->
*And* a README saying what the folder holds <!-- id:st-wnxoim -->
*When* the graph rules run <!-- id:st-kh6l9h -->
*Then* merge-one-class-packages lists coupons <!-- id:st-b8mbhm -->

#### Scenario: Pass a one-class package that keeps a document beside its class <!-- id:sc-ujfesv -->

*Given* the coupons package holds only Coupon and its README <!-- id:st-2jm0md -->
*And* the coupon rules document beside Coupon <!-- id:st-dbif3h -->
*When* the graph rules run <!-- id:st-3swjc8 -->
*Then* merge-one-class-packages lists nothing <!-- id:st-0eypma -->
