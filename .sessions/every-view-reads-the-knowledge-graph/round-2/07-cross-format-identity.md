# Enforcing cross-format identity: knowing one graph equals another read from a different format

2026-12-02. Follows the person's correction: each format stays its own source, worked on at different times and rendered onto the others. What has to be enforced is that a node read from one format is known to be the same node read from another, so that two graphs read from two formats can be compared and judged equal.

## Today

- **A node's id is its name.** `GraphPractice.unused_node_id` (`harness/graph/graph.py:1018-1025`) makes `practice:type:name`, numbered `:2`, `:3` in reading order when a name repeats. Rename a story in the markdown and its id changes. Two stories with one name get ids that depend on which was read first.
- **No format carries an id.** No markdown anchor, drawio attribute, whiteboard id, JSON field or code marker holds the node's identity. Whiteboard element ids are hashes of names.
- **Comparing two formats throws ids away.** `GraphReading` (`cdd_guidance/align/format_alignment.py:283-310`) reduces each node to `(type, name)` and each edge to `(kind, "Type 'name'", "Type 'name'")`. Its own docstring says formats are compared "never by the lines or ids a format happens to give them". A rename reads as one node missing plus one extra. Two nodes with one name collapse into one.
- **Merges match by text.** `KeptDocument` and the drawing's hidden markdown copy (`document_kept_in`) merge back by line text and cell words. Render merges onto existing files match by name (U-01, U-13, U-14, B-05).
- **Validate drops mirrors by path.** It drops findings from the other formats by declared path (A-10), instead of knowing the findings are about one node.

## What enforcing it means

1. **An identity minted once, carried by every format.** When a node is first read and has no identity, the reader mints one. It is short and stable, such as `st-4k2p`, and is not derived from the name. Every format stores it in a place that survives editing in that format:

   | Format | Where the identity lives |
   |---|---|
   | Markdown (story map, scenarios, model docs, module context) | A trailing comment on the node's heading or row: `## Story: Pay invoice <!-- id:st-4k2p -->` |
   | drawio | An attribute on the cell's `<object>` (`cdd_id="st-4k2p"`); the cell `id` may stay drawio's own |
   | Whiteboard / miro | The element's id, or its metadata, set to the identity, not to a name hash |
   | JSON / YAML (`story-graph.json`, `ux.json`, CE JSON, seeds) | An `id` field on every entity |
   | Code (tests, classes, members) | The qualified name is the identity, as the code reading already places it. A rename found by the code reading is recorded as a rename, not as a new node. |
   | HTML mockups, canvas | A `data-node-id` attribute on the element |

2. **Every reader records it as the node's identity.** A reader puts the format's id into `NodeIdentity`, keeping `node_id` as the graph key within one format reading and adding an `identity` field. A node read without one gets one minted, and the next write puts it into that format.
3. **Every render and merge carries it and matches on it.** Rendering format A onto format B writes A's identities into B. Merging onto an existing file matches elements by identity first; name matching is only a fallback for elements that have none yet, and minting closes that gap. Then a rename is a rename, and moved or duplicated names stay distinct.
4. **Graph equality across formats.** Two readings of one fidelity, from two formats, are *the same graph* when:
   - every identity in one is in the other, apart from what the format declares it leaves out (`leaves_out` stays legitimate);
   - each pair of nodes with one identity agrees on type, name and the facts both formats show;
   - every edge, keyed `(kind, parent identity, child identity)`, is in both.

   `GraphReading` / `GraphDifference` compare by identity in that way, and alignment gaps name identities and `Source`s, not names.
5. **A rule enforces it.** One new graph rule per practice, `formats-share-identity`, run by validate on every fidelity with more than one format on disk. It fails on:
   - a node with no identity in a format that should carry one;
   - an identity present in one format and absent from another, unless left out;
   - one identity with a different type in two formats;
   - one identity used twice in one format;
   - an edge in one format missing between the same identities in another.

   Its violations sit on the node, with each format's `Source`, so the Graph app, Files app and board show them like any other.
6. **The graph knows the instances are one node.** In the session graph, nodes that share an identity across formats are linked by a `sameAs` edge, or merged into one node with one `Source` per format. A finding against one instance is a finding against the node: validate reports it once (replacing A-10's path filter), and the Fix prompt lists every format's location.

## Order of work

1. Add `identity` to `NodeIdentity`, the saved graph and the TS graph types. Mint an identity when none is read.
2. Readers and writers for each format carry it. Markdown first, since every practice has it; then drawio and whiteboard; then JSON; code last (qualified names, with renames).
3. Make `GraphReading` / `GraphDifference` compare by identity, add `sameAs`, and have validate report findings once per identity.
4. Add the `formats-share-identity` rule to every practice, with a failing and a repaired example each (`rules/rule_examples.py`).
5. Make `KeptDocument`, `document_kept_in` and the render merges match by identity.
6. Migration: one pass that mints identities into existing files, matching by name once. After that pass, names are never used for matching again.
