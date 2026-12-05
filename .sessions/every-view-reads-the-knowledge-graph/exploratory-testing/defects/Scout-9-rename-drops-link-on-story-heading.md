# Scout-9: Renaming a story whose heading is a link drops the link the person wrote

- **Charter:** 1, Story map edits (card 3791cf4f28ab)
- **Tester:** Scout
- **Story:** Move Work Forward From Chat Bar > Edit Story Map Files In Story UI > Save Story Map Edit Through Domain, scenario "A story map laid out by hand is saved with every line an edit does not touch" (the rename should change the name, not the rest of the heading). Related, not the same path: Prism-2 (links rewritten on a trip through draw.io).
- **Module and class:** `cdd_guidance/practices/stories/model/opened_story_map.py` `_write_own` with `NodeLineEdits` (the heading line is rewritten from the rendered map); story headings' links come only from the graph (`NodeLinks`, `GraphStoryLinks`), so a link to a file that is not the story's own Stories file is not written back.
- **Severity:** wrong result (a person's link disappears silently)

## Steps

Server 48101, build 834b670f4, fresh project `C:\dev\_hardening\every-view\story-map-edits\small3`, session `s3`, `docs/pay.md` exists. Story map line:

```
### (S) Customer --> [Pay By Card](../docs/pay.md) <!-- id:st-cccc07 -->
```

1. `story.rename {"file":".context/story-map.md","identity":"st-cccc07","name":"Pay With Card"}`

## Expected

`### (S) Customer --> [Pay With Card](../docs/pay.md) <!-- id:st-cccc07 -->` - the name changes and the link stays (this repository's own story map links almost every story heading).

## Actual

```
-### (S) Customer --> [Pay By Card](../docs/pay.md) <!-- id:st-cccc07 -->
+### (S) Customer --> Pay With Card <!-- id:st-cccc07 -->
```

The answer does not mention the dropped link. (In project `small`, with the same heading pointing at a scenarios file path that does not exist, the rename was refused as "markdown does not read it back" instead.)

## Tier that should catch it

Heavy (`story_map_edits_spec.py`): its repository snapshot has linked headings; an example renaming a linked story and checking the link survives. The spec's renames use unlinked headings.

## Triage and fix (Dash, card e605f0e0bcc3: story map edits go through the knowledge graph)

- **Status:** confirmed, fixed. A renamed outline heading was written anew from the story's name, without the link it was read with.
- **Fix:** `OutlineLines._linked` (`markdown/map_reading.py`): a heading read with one link around the name keeps the link, its label renamed, when the new heading says the same words around it.
- **Test:** `story_map_edits_spec.py`, context "whose story heading is a link, renamed".
