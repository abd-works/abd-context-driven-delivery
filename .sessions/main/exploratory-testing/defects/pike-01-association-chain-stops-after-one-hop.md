# pike-01: A class box opened from another box names its associated class but cannot open it; the chain stops after one hop

**Charter:** 4 (story explorer class boxes dock, open side by side, and filter examples)
**Tester:** Pike
**Story:** Explore Stories In Story UI > Read Classes In Class Boxes > Open More Class Boxes To The Right > "A class a box names opens its own box" (only covers one hop; no scenario covers a second hop).
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/class_cards.py`, `ClassCards.read` (takes the classes a step names, then only their direct associates) and `ClassCards._linked` (links only classes that already have a card).
**Severity:** wrong result

## Steps

1. Domain model with a chain of 9 classes, each associating the next: Customer -> Account -> Wallet -> Voucher -> Plan -> Device -> Carrier -> Network -> Tower (`+ << association >> account: Account`, `----`, `+ followAccount(): Account`, and so on). A step links only `++[customer](...#customer-entity)++`.
2. Render the story explorer from the graph (`GraphCanvas(graph, ux_map).canvas().files()`), the same path as `linked_terms_project.py`; open it in Chromium (stand-in runtime `explorer_in_browser.py`), 1600x900. Script: `C:\dev\_et\release-2\pike\work\make_explorer.py`, then `p2.py` in the same folder.
3. Pick the story Upgrade Device, click the term customer in its Given. Customer's box opens; its model shows `account: Account` as clickable terms.
4. Click Account inside Customer's box. Account's box opens to the right.
5. Look at Account's model: `+ << association >> wallet: Wallet` and `+ followWallet(): Wallet`.

## Expected

Wallet is a clickable term in Account's box and opens Wallet's box to the right, and so on along the chain to Tower. The ticket (`.sessions/story-explorer-class-boxes-docked-below-with-examples/...md`): "every class has associations to other classes ... An associated class inside a class box can be clicked exactly as clicking it in the Story Explorer would be"; the charter asks for following associations from one class to the next.

## Actual

Account's box has no terms at all (`terms: []`); Wallet is plain text. The graph's `graph.js` holds cards only for the classes a step names plus their direct associates (Customer, Account, Device, Carrier, ...), and Account's card has `links: {}` because Wallet has no card. The person can follow one hop from a step and no further. Same for Device -> Carrier -> (Network not clickable).

Screenshot: `C:\dev\_et\release-2\pike\work\shots\03-account-box.png`.

## Tier that should catch it

Unit (`class_cards_spec.py`): a fixture of three classes in a chain, with the step naming the first, should expect the second card to link the third. The bookshop fixture has only Cart -> Line, a single hop, so every spec passes.
