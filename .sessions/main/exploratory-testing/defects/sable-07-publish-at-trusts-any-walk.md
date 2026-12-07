# sable-07: publish_at trusts whatever walk it is handed, so a version whose walk.md lists 96 misses is recorded as published with no accepted misses

**Charter:** 7 (design canvas follows the story tests, fixtures and production views)
**Tester:** Sable
**Story:** no scenario covers this. Rules: `walk-before-publish` and Steps 6-7 in `cdd_guidance/practices/ux/model/claude_design/story_canvas.md` ("`version.publish_at(url, report)` refuses while a value is missing ... pass `accepted_misses` only for values the prototype cannot show ... once the person agrees").
**Module and class:** `harness/design_canvas/versions.py`, `CanvasVersion.publish_at(url, walk, accepted_misses)`: it checks only `walk.misses` of the object passed, never the version's own `walk.md` nor a walk of the version's current files. No MCP operation records a publish, so an agent has to write Python to call it, and the story test `story_tests/move-work-forward-from-chat-bar/integrate-practice-content-editor-apps-in-chat-bar/...story.shared.py` line 227 itself calls `publish_at(link, ScreenWalkReport([]))`.
**Severity:** wrong result (the publish refusal can be passed without anyone accepting a miss, and versions.json then shows no accepted gaps).

## Steps

1. Sandbox `C:\dev\_et\release-2\sable\work\pml-copy` rendered into `ux/design-canvas/version-3` (unpublished); its `walk.md` lists values missing (sable-01's screens among them).
2. Run `python C:\dev\_et\release-2\sable\work\scripts\publish_empty_walk.py C:/dev/_et/release-2/sable/work/pml-copy`, which does
   ```python
   v = CanvasVersions.in_practice_root(root / "ux").latest
   v.publish_at("https://local.invalid/sable/version-3", ScreenWalkReport([]))
   ```
   (a local `versions.json` record only; nothing is sent).

## Expected

`publish_at` refuses with *UnshownStepValues*: the version's own walk (its `walk.md`, or a fresh walk of its files) has unaccepted misses. A walk made from another render, or an empty one, cannot vouch for this version.

## Actual

```
latest version-3 link None
walk.md misses lines: 96
RECORDED https://local.invalid/sable/version-3 accepted: []
```
`versions.json` now holds version-3's link with no `accepted_misses`, as if its walk were clean. The same happens with a stale walk object from an earlier render of the same version (the walk is not tied to the files it walked; `publish_at` records the hashes of the files as they are now).

## Tier that should catch it

Unit (`harness/design_canvas/versions_spec.py`): a version whose folder holds a `walk.md` with misses, published with an empty walk, should be refused. The specs only pass walks built in the spec, so the walk and the version can never disagree there.
