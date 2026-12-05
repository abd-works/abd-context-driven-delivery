# Quill-1: A story map's drawing read back over its markdown writes a dragged card below the sections after the map, loses the actor of a card dragged without it, and wraps a map with no front matter in a new document

- **Found by:** Quill, fixing Prism-3 (card fff549acdb7c); card 61ed82c4af64
- **Story:** Take Practice Artifacts To Other Formats And Back > Take Artifact To Another Format And Back: "Move a story a person dragged under another sub-epic", "Keep the words a story map's drawing cannot hold" (story-map.md is as the person wrote it).
- **Module and class:** `cdd_guidance/practices/stories/model/markdown/map_reading.py` `ReplacedOutline`; `markdown/nodes.py` `MarkdownStoryMap._map_text`; `diagram_story_map.py` `DiagramStoryMap._place_stories`.
- **Severity:** wrong result (each rewrites lines the person wrote on a trip through draw.io and back).

## Steps

A story map whose last story is `### (S) Clerk --> Pack Order` under `## (E) Ship Orders`, followed by `## Scope boundary` and a line under it. Draw it (`DrawIOStoryMap().render`), edit the drawing, read it back over the markdown (`MarkdownStoryMap().render(DrawIOStoryMap().parse(drawing), Written(markdown))`, which `render.render` to markdown does since 686352217).

1. Drag the card of Cancel Order (under Take Orders) beside Pack Order, without its actor.
2. Remove the title line above the first epic, so the map has no title or front matter, and read the drawing back unchanged.

## Expected

1. Cancel Order is written under Ship Orders, after Pack Order and above `## Scope boundary`, as `### (S) Customer --> Cancel Order`.
2. The markdown comes back exactly as written.

## Actual (reproduced, Quill)

1. `### (S) --> Cancel Order` is written after `Nothing about refunds.`: the scope boundary was read as Pack Order's description, so the story after Pack Order lands below it, and its actor is lost, since an actor is matched to the story just below it and the card left its actor behind. Dragging the actor with it onto Pack Order's actor loses it the same way.
2. The map comes back inside a new discovery document: front matter, a stock `# Story Map — Product / Feature Name` title, `**Sources / context:**`, and a second stock `## Scope boundary` section.

## Fix (Quill)

- `ReplacedOutline` takes the sections after the map (from the first heading under the node read last that is no epic or story) off that node and gives them to a map read from a drawing as its `closing`, written after the last epic.
- `MarkdownStoryMap._map_text` writes a map read from a drawing over a story map with that map's layout and never wraps it in a new document.
- `DiagramStoryMap._actors_of`: a story's actor is the actor cell its id names (`<story>/actor`) while that cell sits above no other story, or above its own; any other actor goes by position.

## Test that holds it

`cdd_guidance/practices/stories/model/drawio/drawio_round_trip_spec.py`, "a story map's drawing read back over the markdown it was drawn from" (4 examples, red before, green after).
