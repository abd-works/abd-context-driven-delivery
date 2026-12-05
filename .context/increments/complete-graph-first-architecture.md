---
fidelity: [discovery]
artifact: [story-map]
format: md
section: body
---

# Increment: Complete Graph-First Architecture

**Sources / context:** [record-every-change-to-the-graph.md](../../.sessions/record-every-change-to-the-graph/record-every-change-to-the-graph.md), [consistent-linked-model-rendering-across-formats.md](../../.sessions/consistent-linked-model-rendering-across-formats/consistent-linked-model-rendering-across-formats.md), [story-map.md](../story-map.md), [thin-slice.md](../thin-slice.md), `harness/graph/.context/cdr/0002-graph-readers-read-saved-facts.md`

**Outcome:** the knowledge graph is the one source the work is read from and changed through. Every change to it is one delta: previewed before it is applied, recorded after, and saved into a saved graph split by source file, so the saved graph is never behind the code. Every view takes its links from the graph's edges, so the story explorer, the class boxes and the Files app show the same links, and a person reaches a story's classes and back from a class to its stories.

**Slicing notes:** the graph-fixes ticket, holding Record Every Change To The Graph and Consistent Linked Model Rendering Across Formats. Graph first: the change record and the split saved graph come before the views that read from them. The diagram artboards of Draw Linked Models On The Canvas (arrows, the bounded context map, the domain and module class models, links between them, rule marks) stay in that increment, now the last in the thin slice. Each story stays under its own epic on the map; this file lists the ones this increment delivers.

---

# (E) Map Work Into Knowledge Graph <!-- id:ep-9vn70f -->

On the map: [Map Work Into Knowledge Graph](../story-map.md#e-map-work-into-knowledge-graph)

## (E) Record Graph Changes <!-- id:ep-0kna5g -->

Requested (record-every-change-to-the-graph.md, 2026-11-22, merged with Review Proposed Map Changes on 2026-11-30): one delta for each change to the graph, seen before it is applied and recorded after.

### (S:system) Knowledge Graph --> Compute Delta Of Graph Change <!-- id:st-6g2ctj -->

Intended (What to build, "One delta for each change to the graph"): the nodes a change adds, removes and changes, the facts whose value changed, and the violations it opens and closes. Partly built: a refresh's worker answers *GraphChanges* (`harness/graph/saved_graph.py`), each practice's *PracticeChanges* between two saved graphs (nodes and edges dropped, nodes and edges new or changed, each node's violations now, the root's facts), which the server takes in place; nothing outside the worker build reads it, it holds the violations a node has now rather than those opened and closed, and a load or an edit that is not a refresh makes none.

### (S) Person --> Review Proposed Graph Change <!-- id:st-bctosj -->

Intended (What to build, "Preview a proposed change"; Review Proposed Graph Changes in Author Story Maps): before an action or an AI request applies a change, its delta is shown for the person to accept or reject, such as the stories an AI story change would add or move and the violations it would open or close.

### (S:system) Knowledge Graph --> Record Applied Graph Change <!-- id:st-4jqo1t -->

Intended (What to build, "One record for each change applied" and "an append-only log beside the session"): each applied change leaves one record of its delta, tagged with the practice, the fidelity, the action, the paths, the git commit and the session, widening what *ViolationHistory* (`space/session/validation/violation_history.py`, `violation-history.jsonl` in the session's folder) records today for each validate run's hits.

### (S:system) Knowledge Graph --> Save Change Into Split Saved Graph <!-- id:st-yde3eo -->

Intended (What to build, "The saved graph is updated by that same change" and "split by source file or by module"): the change that is recorded also writes the parts of the saved graph it touched, so the saved graph is never behind the code and a save writes only those parts, not the whole 56 MB file.

### (S) Person --> Scan Graph Changes Over Commits <!-- id:st-6cauno -->

Intended (What it makes possible: a quick scan, impact on quality, provenance, trend analysis): read what each command changed, which practice, fidelity and action wrote each node, and violations and metrics over commits, from the records alone, without loading the graph or checking out old code.

### (S:system) Knowledge Graph --> Report Often-Changed Modules Many Import <!-- id:st-ah6fv9 -->

Intended (A rule that waits on this, decided 2026-11-22): a module that many others import and that also changes often is reported with both counts, its change count read from the change records.

# (E) Explore Stories In Story UI <!-- id:ep-tx6s91 -->

On the map: [Explore Stories In Story UI](../story-map.md#e-explore-stories-in-story-ui)

## (E) Read Classes In Class Boxes <!-- id:ep-8id69f -->

On the map: [Read Classes In Class Boxes](../story-map.md#e-read-classes-in-class-boxes)

### (S:system) Story Explorer --> Read Class Box Links From Graph Edges <!-- id:st-tpumzo -->

Intended (Read Links From The Graph): a story's classes, screens and bounded contexts come from the graph's `specifiedBy`, `invokes` and `shownOn` edges, not from the markdown links of step terms alone (`class_cards.py` today), so a class a scenario's code calls shows even without a linked term, and every view shows the same links. Only the edges needed are exported.

# (E) Build Design Canvas Screens <!-- id:ep-7cnldi -->

On the map: [Build Design Canvas Screens](../story-map.md#e-build-design-canvas-screens)

## (E) Draw Linked Models On The Canvas <!-- id:ep-x4ct44 -->

On the map: [Draw Linked Models On The Canvas](../story-map.md#e-draw-linked-models-on-the-canvas)

### (S) Person --> See The Classes A Scenario Touches <!-- id:st-tdher4 -->

On the map: [See The Classes A Scenario Touches](../story-map.md#s-person----see-the-classes-a-scenario-touches)

### (S) Person --> See The Stories That Exercise A Class <!-- id:st-xdm2lm -->

On the map: [See The Stories That Exercise A Class](../story-map.md#s-person----see-the-stories-that-exercise-a-class)

# (E) Review Generated Work In File Viewer <!-- id:ep-cetvsv -->

On the map: [Review Generated Work In File Viewer](../story-map.md#e-review-generated-work-in-file-viewer)

## (E) Explore Graph In Files App <!-- id:ep-i33ekp -->

On the map: [Explore Graph In Files App](../story-map.md#e-explore-graph-in-files-app)

### (S) Person --> Filter And Fold Graph In File Viewer <!-- id:st-qpxavh -->

Intended (One Component For The Story Explorer And The File Viewer): in the Files app's file viewer, a person filters, follows links between and folds classes, members, stories, scenarios and steps, and sees what the story explorer shows for the same nodes. Building one component behind both views is how this gets done, and which of the two becomes it, and whether the design canvas page (`explorer.dc.html`) uses it, is a design choice for that work, not part of the story.

---

## Scope boundary

**In scope:** the graph change delta, its preview, record and split save; views reading links from graph edges; one explorer for the story explorer and the file viewer.
**Out of scope:** the diagram artboards and arrows of Draw Linked Models On The Canvas, which stay in that increment.
