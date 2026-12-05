# Prism-5: A domain model's trip through draw.io drops the `---` lines between contexts and adds an empty `----` to a class with no operations

- **Charter:** 2, Renders keep what files hold (card 1d2d439aa2d5)
- **Tester:** Prism
- **Story:** Take Practice Artifacts To Other Formats And Back > Take Class Model To Another Format And Back, "Bring a domain model back from its drawing as the person wrote it"; Take Artifact To Another Format And Back, "Keep the prose a drawing cannot show through a trip to draw.io and back".
- **Module and class:** the Clean Engineering class-model markdown adapter writing a DDD domain model (`cdd_guidance/practices/clean_engineering/model/markdown/`, domain model layout), and `RenderedFile.previous` keeping the file's own lines.
- **Severity:** cosmetic (no class, member or note lost; the file is not "as the person wrote it", and `migrate` does not say so)

## Steps

Sandbox server 48102, clone at 834b670f4.

1. Copy `cdd_guidance/practices/stories/model/fixtures/bookshop/.context/domain-model.md` to `bookshop/.context/domain-model.md`.
2. `render.render {"guidance":"ddd-model","format":"drawio","paths":"bookshop/.context/domain-model.md"}`.
3. `render.render {"guidance":"ddd-model","format":"markdown","paths":"bookshop/.context/domain-model.drawio"}` (with the markdown in place; same result when it was deleted first).
4. `diff` the original with the result.

## Expected

The markdown comes back as written (front matter, sources, invariants, notes, calls, integrations, and the `---` rules that separate the contexts).

## Actual

```
121,122d120
< ---
<
162,163d159
< ---
<
200a197
> ----
```

- The `---` rule before `## Catalogue | custom` and before `## Fulfilment | ShipFast` is gone (the one after the Sources line stays).
- `#### Parcel <<Value Object>>`, which has properties and no operations, gains an empty `----` operations divider.
- `migrate: []` in both cases. Everything else came back: front matter, Sources, invariants, `//` notes, `->` calls, Integrations blocks. An operation added to a card in the drawing came back in the markdown, and the hand-moved card kept its place on the next render to draw.io.

## Tier that should catch it

Unit: `domain_model_layout_spec.py` / `format_trip_spec.py` trip a domain model, but the fixture they compare has no `---` between contexts and no class without operations, or compares models rather than text.

## Triage and fix (Bolt, card 370c7440843f)

- **Status:** confirmed. **Severity:** cosmetic.
- **Reproduced** in process: the DDD markdown adapter loses both on a plain read and write of the file (`MarkdownBoundedContextMap().parse(text).save()`), with no drawing involved; the draw.io trip only inherited it. Clean Engineering's own render of the same file kept it.
- **Root cause:** (1) the map read a `---` above a context heading as nothing and wrote contexts with no rule between them; (2) DDD's card writer (`ClassCard.lines_of`) always wrote `----` under the properties, whether or not the card had operations or its document wrote one.
- **Fix:** `cdd_guidance/practices/ddd/model/markdown/nodes.py`: the map records whether its document writes a `---` rule above each context after the first (`BoundedContextMap.rules_between_contexts`) and writes it back; `ReplacedDocument.give_its_words` hands it to a map read from a drawing. `class_cards.py` / `building_blocks.py`: each card records whether its document wrote `----` with no operations below it (`DomainClass.divides_no_operations`), kept through a drawing by `take_words_from`; `ClassCard` takes `divides_no_operations` (default true, so Clean Engineering's cards are unchanged). A card the file never held follows the template: no `----` under a value object with no operations.
- **Test:** `cdd_guidance/practices/ddd/model/markdown/replaced_document_spec.py`, "a domain model whose contexts a rule separates, with a value object that has no operations": read and written again, and drawn in draw.io and rendered back onto its file, both give the file as it was (red before). The existing `format_round_trip_spec.py` example whose fixture writes `----` under a value object with no operations still passes.
- **Checked:** the bookshop domain model of the steps above and `ddd/model/_examples/trip/domain-model.md` both come back identical through draw.io, with the file there and with it deleted first. DDD and Clean Engineering model specs, format_trip_spec, render specs: 1178 green.
