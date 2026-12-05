---
fidelity: [discovery]
artifact: [story-map]
format: md
section: body
---

# Increment: Complete Graph-First Architecture

**Sources / context:** the person's scoping answers of 2026-12-05 (confirmed in chat), [record-every-change-to-the-graph.md](../../.sessions/record-every-change-to-the-graph/record-every-change-to-the-graph.md), [consistent-linked-model-rendering-across-formats.md](../../.sessions/consistent-linked-model-rendering-across-formats/consistent-linked-model-rendering-across-formats.md), [story-map.md](../story-map.md)

**Outcome:** the knowledge graph is the core of generation. A practice is built from one structure, viewed through apps whose components render its nodes, and changed and generated through graph tools. The earlier graph-fixes work (recording each graph change, the saved graph split by file, views reading links from edges) moves toward the same goal and sits in this common area.

**Point of view:** a user, in generic language every practice reuses: a user builds a practice, a user views a practice through an app, the app renders nodes using components, a user changes nodes through graph tools, a user generates formats from nodes.

**Slicing notes:** in order, building a practice, viewing it, then generating. Every node kind implements the object model, subtyped or decorated as needed. Formats come in three kinds: code; documents, including diagrams, the whiteboard, markdown and the canvas; and TypeScript components.

---

# (E) Build Practice From Graph Definition <!-- id:ep-lrucxl -->

A user builds a practice, pattern or overlay; the builder reads its structure and checks it is complete.

## (E) Declare Practice Structure <!-- id:ep-nwpbx6 -->
## (E) Check Practice Is Complete <!-- id:ep-hvudp5 -->
## (E) Create Practice Pattern Or Overlay <!-- id:ep-dbwa5z -->

# (E) View Practice Through App <!-- id:ep-q4a453 -->

A user views a practice through an app; the app renders its nodes using components, and every link comes from the graph's edges.

## (E) Render Nodes Using Components <!-- id:ep-4u3536 -->
## (E) Show Node Kind In Its Own Component <!-- id:ep-m515p4 -->
## (E) List Nodes By Folder <!-- id:ep-oefdhj -->
## (E) Show Node Edges And Facts <!-- id:ep-nmq7yr -->
## (E) Show Node Content With Edge Callouts <!-- id:ep-783ahk -->
## (E) Show Stories And Classes Beside Content <!-- id:ep-ci26zo -->

# (E) Change Nodes Through Graph Tools <!-- id:ep-hgqaeb -->

A user, an action or the AI changes a node through graph tools; each change is recorded and saved into the split saved graph.

## (E) Create Nodes Through Graph Tools <!-- id:ep-obyl93 -->
## (E) Edit Nodes Live Through Graph Tools <!-- id:ep-v9v4d6 -->
## (E) Record Graph Changes <!-- id:ep-0kna5g -->
## (E) Save Changes Into Split Saved Graph <!-- id:ep-zzlq05 -->

# (E) Generate Formats From Nodes <!-- id:ep-fsxg6r -->

A user generates a practice's formats from its nodes: the graph tools create the scaffold, the AI fills it, then each format is rendered.

## (E) Fill Scaffolds With AI <!-- id:ep-rolwak -->
## (E) Generate Code From Nodes <!-- id:ep-1z5up6 -->
## (E) Generate Documents From Nodes <!-- id:ep-m5ox04 -->
## (E) Generate Typescript Components From Nodes <!-- id:ep-8lwvbv -->

---

# Planned tasks (not stories)

Engineering work this increment needs, kept off the map because it defines no new system behaviour:

- Remove the bespoke workarounds in each practice (needs analysis first).
- Join the practices' models from their structure definitions, so object models hold less navigation code.
- Make every node kind implement the object model, subtyped or decorated as needed.
- Look context up in the knowledge graph first.

---

# Existing areas this changes

# (E) Map Work Into Knowledge Graph <!-- id:ep-9vn70f -->

On the map: [Map Work Into Knowledge Graph](../story-map.md#e-map-work-into-knowledge-graph)

## (E) Build Practice Trees From Source <!-- id:ep-n1hh3t -->
## (E) Find Nodes For Agent <!-- id:ep-4r96uv -->
## (E) Explore Graph In Graph App <!-- id:ep-pg4nfq -->

# (E) Deliver Work With Context Guidance <!-- id:ep-02mja7 -->

On the map: [Deliver Work With Context Guidance](../story-map.md#e-deliver-work-with-context-guidance)

## (E) Produce Formal Artifacts <!-- id:ep-y61g6m -->
## (E) Check Artifacts Against Rules <!-- id:ep-xujzey -->
## (E) Deliver Work With Overlays <!-- id:ep-7vcaxr -->

# (E) Register And Install Toolsets <!-- id:ep-jyprz5 -->

On the map: [Register And Install Toolsets](../story-map.md#e-register-and-install-toolsets)

## (E) Register Guidance And Actions <!-- id:ep-k149d6 -->

# (E) Review Generated Work In File Viewer <!-- id:ep-cetvsv -->

On the map: [Review Generated Work In File Viewer](../story-map.md#e-review-generated-work-in-file-viewer)

## (E) View Files In Source View <!-- id:ep-ggfakx -->
## (E) Explore Graph In Files App <!-- id:ep-i33ekp -->

# (E) Explore Stories In Story UI <!-- id:ep-tx6s91 -->

On the map: [Explore Stories In Story UI](../story-map.md#e-explore-stories-in-story-ui)

## (E) Navigate The Story Tree <!-- id:ep-2xaxty -->
## (E) Read Classes In Class Boxes <!-- id:ep-8id69f -->

# (E) Move Work Forward On Session Board <!-- id:ep-lwsoya -->

On the map: [Move Work Forward On Session Board](../story-map.md#e-move-work-forward-on-session-board)

## (E) See Work On Session Board <!-- id:ep-my6vxg -->

# (E) Draw Practice Models On Claude Whiteboard <!-- id:ep-mlfanl -->

On the map: [Draw Practice Models On Claude Whiteboard](../story-map.md#e-draw-practice-models-on-claude-whiteboard)

## (E) Render Practice Models To Whiteboard <!-- id:ep-n8y8qk -->
