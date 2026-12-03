---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Take Practice Artifacts To Other Formats And Back <!-- id:ep-y8ib9t -->

Story map: [Take Practice Artifacts To Other Formats And Back](../../../../.context/story-map.md#e-take-practice-artifacts-to-other-formats-and-back). Session release-1-2-fixes.

**Evidence modes.** *Observed* scenarios hold for DDD's format adapters today (`cdd_guidance/practices/ddd/model`) and each names the spec that runs it. The one *Intended* scenario says what a trip should keep where a drawing cannot hold it yet, and names the evidence still missing (`flagged-writes-intended-gwt`). They were written after exploratory testing (defects widget-20 and r3-bolt-03) showed that a bounded-context map and a domain model lost a person's sentences, notes, invariants, events and integration fields on a trip to a drawing and back, and that the arrows a drawing shows were dropped when it was read.

The stories below are on the story map under Take Practice Artifacts To Other Formats And Back (2026-11-24), with the two scenarios about domain models that were in Take Artifact To Another Format And Back. They follow Take Artifact To Another Format And Back ([take_artifact_to_another_format_and_back_story.test.md](take_artifact_to_another_format_and_back_story.test.md)), whose scenario "Keep the prose a drawing cannot hold" was Intended; the scenarios here make it Observed for the case where the markdown file is still there when the drawing is written back.

### Domain terms

- ++document's words++ — what a bounded-context map or a domain model writes that no drawing shows: the lines round its title, the sentence under a bounded context or an aggregate, what a root is, a `//` note, an invariant, a call inside an aggregate, the fields of an integration, and the events an aggregate emits and consumes.
- ++replaced file++ — the markdown file a render writes over, as it is before the render. The Render action hands it to the format that writes the new one (`RenderedFile.previous`).
- ++integration arrow++ — the arrow a drawing shows for an integration, labelled with its pattern, such as `«Customer/Supplier»` from Cart to Book.
- ++call arrow++ — the arrow a domain model's drawing shows from a class to a class of another aggregate, labelled with the operation that makes the call, such as `«addBook»` from Cart to BookRepository.

> In steps: the bookshop's files are the examples below.

## Examples

### files of the bookshop project

| file | holds |
| --- | --- |
| ++.context/bounded-context-map.md++ | `# Bounded Context Map — Bookshop` and a sentence under it; the bounded contexts Ordering (aggregates Cart and Order), Catalogue (Book) and Fulfilment (Shipment), each with a sentence; each root written `Cart - the books a Customer means to buy`; an integration from Cart to Catalogue · Book · Book, from Order to Fulfilment · Shipment · Shipment and from Shipment to Ordering · Order · Order, each with its identity, pattern, direction, crosses and integration; `emits events:` and `consumes events:` lines; an event map with CartCheckedOut and OrderPaid |
| ++.context/domain-model.md++ | front matter, `# Domain Model — Bookshop` and a Sources line; the same three contexts and four aggregates, each aggregate with a sentence, its root, its repository and a member; notes, invariants, the calls `-> BookRepository.load(bookId)`, `-> OrderRepository.create(cart)`, `-> OrderRepository.load(orderId)` and `-> CartLine.subtotal`; an integration under Cart, Order and Shipment with pattern, crosses, integration and sync |

Both files are kept as the specs' fixtures in `cdd_guidance/practices/ddd/model/_examples/trip/three-contexts/`.

## Story: Take Domain Documents To Another Format And Back <!-- id:st-m94z8f -->

### Evidence

| Source | Note |
|--------|------|
| `cdd_guidance/actions/render/rendered_file.py` `RenderedFile.previous` | the file as it was, "which the render keeps what people gave of: a diagram's layout, and a document's own words that its source does not hold" |
| `cdd_guidance/practices/ddd/templates/bounded-context.md`, `templates/model.md` | the sentence under a heading, `Root - one line`, `emits events:` / `consumes events:`, the Invariants section and the `sync:` field are the templates' own lines |
| Defects widget-20, r3-bolt-03 | a map lost 47 lines and a model 74 on a trip through a drawing; all six arrows between aggregates were dropped when a model's drawing was read |

#### Scenario: Keep every line of a bounded-context map read and written again as markdown <!-- id:sc-qcc5eh -->

Observed (`cdd_guidance/practices/ddd/model/format_round_trip_spec.py`).

*Given* ++.context/bounded-context-map.md++ holds the bookshop's map <!-- id:st-9ku3pr -->
*When* Claude Code reads ++.context/bounded-context-map.md++ and writes it again as markdown <!-- id:st-l0dmzk -->
*Then* every line a person wrote is in it, and no other line <!-- id:st-uhw8qe -->
  *And* that includes the sentence under the title, each bounded context's sentence, `Cart - the books a Customer means to buy`, and each `consumes events:` line <!-- id:st-bczmty -->

#### Scenario: Keep every line of a domain model read and written again as markdown <!-- id:sc-2bznzg -->

Observed (`format_round_trip_spec.py`).

*Given* ++.context/domain-model.md++ holds the bookshop's domain model <!-- id:st-rq3x5h -->
*When* Claude Code reads ++.context/domain-model.md++ and writes it again as markdown <!-- id:st-j6fngr -->
*Then* every line a person wrote is in it, and no other line <!-- id:st-r62fjo -->
  *And* that includes the front matter, the Sources line, each aggregate's sentence, and each integration's `sync:` line <!-- id:st-4vxtx4 -->

#### Scenario Outline: Keep the document's words when a drawing is written back over the file it was drawn from <!-- id:sc-fw5nir -->

Observed (`format_round_trip_spec.py`).

*Given* ++<file>++ holds what the examples say <!-- id:st-tlvwiw -->
*When* Claude Code renders ++<file>++ to <drawn format>, then the drawing back to markdown, with ++<file>++ as the ++replaced file++ <!-- id:st-soxj23 -->
*Then* every line a person wrote is in ++<file>++, and no other line <!-- id:st-asewqh -->

| file | drawn format |
| --- | --- |
| .context/bounded-context-map.md | drawio |
| .context/bounded-context-map.md | whiteboard |
| .context/domain-model.md | drawio |
| .context/domain-model.md | whiteboard |

#### Scenario: Keep the document's words when no markdown file is beside the drawing <!-- id:sc-pxiamg -->

Intended. Evidence still missing: where a drawing keeps the ++document's words++ is the person's decision. A drawing holds no sentence, note, invariant, event, or field of an integration other than its pattern, and a domain model's drawing does not show the model's title, so a drawing rendered to markdown with no ++replaced file++ writes the file without them.

*Given* ++.context/domain-model.md++ was rendered to drawio <!-- id:st-yrwmf6 -->
  *And* a person deleted ++.context/domain-model.md++ <!-- id:st-dph8ru -->
*When* Claude Code renders the drawing to markdown <!-- id:st-3a5sfu -->
*Then* ++.context/domain-model.md++ holds its title, its notes, its invariants and each integration's fields <!-- id:st-9mfx02 -->

#### Scenario: Keep a domain model's title, and write no rule over operations a class does not have <!-- id:sc-gf7l9s -->

Observed (`cdd_guidance/practices/ddd/model/format_round_trip_spec.py`).

*Given* ++.context/domain-model.md++ opens with `# Domain Model — Bookshop` and its value object OrderLine has no operations <!-- id:st-aibquh -->
*When* Claude Code reads ++.context/domain-model.md++ and writes it again as markdown <!-- id:st-tvyd8c -->
*Then* it opens with `# Domain Model — Bookshop` <!-- id:st-0eim6m -->
  *And* OrderLine has no `----` rule under its properties <!-- id:st-zqs27f -->

#### Scenario: Save a domain model rendered to code in each aggregate's own file <!-- id:sc-gnepgc -->

Observed (`cdd_guidance/practices/ddd/model/domain_model_languages_spec.py`, `cdd_guidance/practices/ddd/domain_model_render_heavy_spec.py`). DDD writes JavaScript with the class model TypeScript is written with, its types left out.

*Given* the Ordering bounded context, with its aggregates Cart and Order, is written as <source> <!-- id:st-qh9kvl -->
*When* Claude Code renders it to <code format> at the DDD model fidelity <!-- id:st-1njgcs -->
*Then* each aggregate's classes are saved in `ordering/cart/cart` and `ordering/order/order` with that format's extension <!-- id:st-b9zrpn -->
  *And* each file is one the fidelity declares for the format <!-- id:st-768x60 -->

| source | code format |
| --- | --- |
| a markdown domain model | python, typescript, javascript |
| Python code whose classes name their place | python, typescript, javascript |
| TypeScript code whose classes name their place | python, typescript, javascript |
| JavaScript code whose classes name their place | python, typescript, javascript |

## Story: Keep Aggregate Links Through Another Format <!-- id:st-3egbbf -->

#### Scenario: Leave out an integration whose arrow a person removed from the drawing <!-- id:sc-c31yss -->

Observed (`format_round_trip_spec.py`).

*Given* ++.context/bounded-context-map.md++ was rendered to drawio <!-- id:st-z98qaw -->
  *And* a person removed the ++integration arrow++ from Cart to Book in the drawing <!-- id:st-4024bw -->
*When* Claude Code renders the drawing back to markdown, with ++.context/bounded-context-map.md++ as the ++replaced file++ <!-- id:st-19bgib -->
*Then* Cart has no integration <!-- id:st-9b0wvg -->
  *And* Order and Shipment keep their integrations with every field <!-- id:st-hthg44 -->

#### Scenario Outline: Read the arrows between aggregates back from a domain model's drawing <!-- id:sc-8jfb27 -->

Observed (`format_round_trip_spec.py`).

*Given* ++.context/domain-model.md++ was rendered to <drawn format> <!-- id:st-jzftr0 -->
  *And* no markdown file is beside the drawing <!-- id:st-06egom -->
*When* Claude Code renders the drawing to markdown <!-- id:st-7hl5a2 -->
*Then* Cart, Order and Shipment each have the integration their ++integration arrow++ was drawn from, to the same context, aggregate and class, with its pattern <!-- id:st-zpwoyi -->
  *And* addBook calls BookRepository, checkOut calls OrderRepository and dispatch calls OrderRepository, as their ++call arrow++ shows <!-- id:st-bas0y4 -->

| drawn format |
| --- |
| drawio |
| whiteboard |

#### Scenario: Draw the same arrows again from the markdown read back from a drawing <!-- id:sc-iuhaih -->

Observed (`format_round_trip_spec.py`).

*Given* ++.context/domain-model.md++ was rendered to drawio, and the drawing to markdown with no markdown file beside it <!-- id:st-p6yqhi -->
*When* Claude Code renders that markdown to drawio again <!-- id:st-hqbh05 -->
*Then* the drawing has the same fourteen arrows, between the same cards, with the same labels <!-- id:st-2dm081 -->

#### Scenario Outline: Name each aggregate in a bounded context's file as a link to the domain model <!-- id:sc-kjgtvg -->

Observed (`cdd_guidance/practices/ddd/model/context_file_spec.py`, `cdd_guidance/practices/ddd/context_links_alignment_heavy_spec.py`). Written after the person's answer of 2026-11-21. The domain model is created in one format, then checked by the same examples.

*Given* the Bookshop's domain model, whose context Ordering holds the aggregates Cart and Order, is <created> <!-- id:st-q7ds9h -->
*When* the Ordering context's own file is written from it <!-- id:st-bnt0r0 -->
*Then* the file is titled Ordering and names, under `Aggregates:`, `[Cart](../../.context/domain-model.md#cart)` and `[Order](../../.context/domain-model.md#order)` <!-- id:st-isbh16 -->
  *And* each link opens a heading the domain model holds <!-- id:st-zt0fj5 -->
  *And* the session's diagnosis reports no edge between the context's file and the domain model that no callout shows <!-- id:st-d1fkv5 -->

| created |
| --- |
| written as markdown |
| taken through a drawing and back |
| taken through a whiteboard and back |
| taken through Python and back |
| taken through TypeScript and back |
| taken through JavaScript and back |

#### Scenario: Keep what a person wrote in a bounded context's file when its aggregates become links <!-- id:sc-sxfoim -->

Observed (`cdd_guidance/practices/ddd/model/context_file_spec.py`).

*Given* `ordering/.context/bounded-context.md` holds a sentence a person wrote, the aggregates Cart and Order named in plain words, and the context mapping `Cart → Catalogue · Book` <!-- id:st-ajpcxl -->
*When* the file is written again from the domain model <!-- id:st-7msnpz -->
*Then* it keeps the sentence and the context mapping <!-- id:st-j6b9is -->
  *And* it names Cart and Order once each, as links to their headings in the domain model <!-- id:st-g2aype -->
