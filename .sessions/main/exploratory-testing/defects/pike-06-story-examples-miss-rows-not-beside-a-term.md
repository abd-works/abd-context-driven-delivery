# pike-06: Picking a story shows only the examples a step writes right beside a linked term; a row of the story's own table for that class, named elsewhere, never shows

**Charter:** 4 (story explorer class boxes dock, open side by side, and filter examples)
**Tester:** Pike
**Story:** Read Classes In Class Boxes > Narrow A Class Box's Examples To What Was Picked > "A class box shows the examples of what the Person picked" (row: the story -> every example in the story).
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/example_tables.py`, `ExampleTables._demonstrating` (only examples with a `demonstratedThrough` edge from the class), which the stories reader adds only for an example written next to a linked term. The fix may sit in the stories reader (Forge) or in ExampleTables (Lathe).
**Severity:** wrong result

## Steps

1. Story Upgrade Device (`C:\dev\_et\release-2\pike\work\project\story_tests\onboard-a-customer\select-plan\upgrade_device_story.test.md`, written by `make_explorer.py`) holds a `#### device` examples table with two rows, `old phone` and `new phone`.
2. Its steps: `*Given* the ++[customer](...)++ ++jane++ holds a ++[device](...)++ ++old phone++` and `*Then* the ++[device](...)++ is a ++new phone++`.
3. Open the explorer (`p7.py`), pick Upgrade Device, click the term device, then pick the story row so the scope is the whole story.

## Expected

Device's box, scoped to the story, shows both rows of the story's device table: old phone and new phone (the ticket: "clicking a story shows every example for the whole story ... Take the examples from the markdown where possible, since they are tables").

## Actual

The Device table in the box holds old phone only (plus the outline's rows). `graph.js` keeps for Device the examples `old phone, tiny, small, medium, large, huge, giant...`: new phone is an Example node in the graph but has no `demonstratedThrough` edge from Device, because the Then writes "device is a new phone" rather than "device new phone". Worse, clicking device in the Then step group ("Then the device is a new phone / And the subscription still holds") shows Device's examples **"in this step"** as **old phone**, the Given's example, which this step does not name; new phone, the one it does name, is absent (`p8.py`, screenshot `C:\dev\_et\release-2\pike\work\shots\12-then-step-new-phone.png`). So the box shows the wrong step's example under the heading "in this step".

## Tier that should catch it

Unit (`example_tables` / `story_explorer_heavy_spec.py`): the bookshop fixture's Then "the cart is no longer an empty cart" passes only because empty cart is also written beside a cart in another scenario; a fixture row named only away from its term would catch it.
