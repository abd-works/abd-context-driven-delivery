# pike-02: A class with a long name widens its box's content past the box, hiding the close mark × off its right-hand edge

**Charter:** 4 (story explorer class boxes dock, open side by side, and filter examples)
**Tester:** Pike
**Story:** Read Classes In Class Boxes > Open A Step's Domain Term As Its Class Card ("... 360px wide") and Open More Class Boxes To The Right > "A box closes with its ×". No scenario covers a long class name.
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/explorer.dc.html`, the styles `.sm-card-head` / `.sm-card-title` (no wrapping or `min-width:0`/`overflow-wrap` on the title, so a long unbroken name sets the head's width).
**Severity:** cosmetic (the × is hidden; the person must scroll the card sideways to find it)

## Steps

1. Domain model class `SubscriptionWithAVeryLongNameThatKeepsGoingAndGoingPastTheCardWidth <<Entity>>`, linked from a step (`++[subscription](...#subscriptionwithaverylongname...-entity)++`). Script: `C:\dev\_et\release-2\pike\work\make_explorer.py`, then `p4.py`.
2. Open the explorer at 1600x900, pick Upgrade Device, click the term subscription.

## Expected

The box is a card's width (360px) with its title wrapping inside it and its × at the top right, as for every other box ("as wide as a card ... narrow"; "A box closes with its ×").

## Actual

The box is 360px but its content is 543px wide: the title runs to 500px on one line, the card scrolls sideways, and the × sits at x 527-546 while the card ends at x 362, out of sight. The Examples note ("No examples of SubscriptionWith... in ...") also runs off the edge.

Screenshots: `C:\dev\_et\release-2\pike\work\shots\06-long-name-box.png`, `05-many-boxes-scrolled.png`.

## Tier that should catch it

E2E (`read-classes-in-class-boxes.story.ui_e2e_spec.py`): its bookshop fixture has only short names (Cart, Line); one example with a long class name asserting the × lies inside the box would catch it.
