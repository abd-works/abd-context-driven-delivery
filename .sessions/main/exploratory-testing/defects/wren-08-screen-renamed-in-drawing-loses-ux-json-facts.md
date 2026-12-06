# wren-08: a screen renamed in a drawing or on a board loses its view, state, prototype and image when rendered back to ux.json, because UX drawings and boards carry no screen identity

**Charter:** 8 (found by the fixer Gimlet while fixing wren-05)
**Tester:** Wren (steps 3-4 of wren-05)
**Story:** no scenario covers this. Rule `formats-share-identity` (ux.md): "Keep each node's identity as every format writes it: the `id` on its record in `ux.json`, and the identity each drawing writes for it".
**Module and class:** `cdd_guidance/practices/ux/model/drawio/` (`DrawioScreen.from_cell`, `drawio_ux.mjs` screen cell) and `cdd_guidance/practices/ux/model/whiteboard/` (`WhiteboardScreen`): neither writes nor reads a screen's identity. Also: nothing gives UX nodes an identity, so a ux.json like the sandbox's holds `"identity": ""` on every record.
**Severity:** wrong result (data loss on rename).

## Cause

After wren-05, a render of a drawing back over ux.json keeps what the drawing leaves out for each screen it finds again in ux.json (`UxMap.keep_left_out_by`, by identity, else by name, `SameNodes`). A screen renamed in the drawing carries no identity, since the drawing writes none, and its new name matches nothing, so it gets none of its view, state, prototype and image. Matching by place instead would lend one screen's state to another (see sable-08), so the fix is identity, not position.

## Steps

1. Project `C:\dev\_et\release-2\wren\work\full` (nested `ux/ux.json`, screen `add-line-to-cart` with a `state`, `prototype` and `image`).
2. Render ux.json to draw.io; rename the cell `add-line-to-cart` to `add-a-line`.
3. Render the drawing back to JSON.

## Expected

`add-a-line` keeps the state, prototype and image `add-line-to-cart` had.

## Actual

```
add-a-line '' False '' ''
```
Every other screen keeps its facts.

## Tier that should catch it

Unit: `ux_formats_spec.py` "rendering a drawn map back over its ux.json", a screen renamed in the drawing; and `json_ux_identity_spec.py` for the drawing writing each screen's identity.

Question for triage: should the UX map give every node an identity when it is first written (as the story map's `give_identities` does), so drawings and boards have one to carry?
