# Overlay node tools are made from the overlay schema alone, by plain substitution

**Status:** Proposed by the Overlay robot from the spike on card 7b3f260fdab3 (2026-12-19), for the person to accept or correct.

## Context

`cdd_overlay.md` proposes two ways to make and change an overlay's node types: the generic node tools `SchemaNodeTools`
makes from the CDD overlay's own schema (run by `PatternNode`, written by `PatternedFiles` from templates), and the
hand-written overlay editing tools (`Overlay.new_node_type`, `NodeType.new_field`, `NodeType.new_link`, …). Build plan
step 4 left open whether templates need a template engine.

The spike built the generic route in `cdd_guidance/patterns/cdd_overlay/spike/` and rebuilt the real `cdd_tool` overlay
with it in a scratch folder, calling only its node tools (60 calls). All 43 node types came back with every field value,
cardinality, meaning, `where:` line and `rules:` slug; the 11 rule classes came back with their slugs, class names and
judged node types. What did not come back is what the CDD overlay's schema has no field or owner for: every prose
section, the Participants entries and Shared rules bullets, the per-type comments, a `refines:` that differs from `is:`,
the rule files' names, and 21 files (reading helpers, examples, specs, rule registries).

## Decision

- Use one route: the generic node tools made from the overlay schema. Drop the hand-written `Overlay` / `NodeType`
  editing tools from the design; a `new_<child>` takes the child's fields as well as its name and links, so a node is
  written whole in one call, and each list field gets an `add_to_<field>`.
- Fill templates by plain substitution (`{{field}}`, `{{field|pascal}}`, `{{field*}}` one line per item, a line with an
  empty value and an empty block heading left out). No template engine.
- Amend the CDD overlay's schema before build plan step 5: say a field's kind (owns, link, value) in a key rather than in
  its comment; give `cddOverlaySection` its text and its entries, `cddOverlayNodeType` its comments and one ordered list of
  fields and links with `refines` apart from `is`, `cddOverlayRule` its text and its file, `cddOverlayTemplate` its
  content and extension; give the root a way to be made; and have `harness/guidance/schema.py` keep `where:` lines.

## Consequences

- A new overlay node type needs a schema entry and a template, no Python, as the design intends.
- Prose stays hand-written or needs section node tools; until the schema gives sections their text, a rebuilt overlay
  has the document's headings and none of its guidance.
- The spike code is not merged as it is: its templates and substitution move to `harness/graph/patterned_files.py`, its
  tool naming to `harness/graph/schema_node_tools.py`, when Lock's area is free.

## Served (card 698ed55ecc93, branch overlay-served-tools)

- `harness/graph/overlay_node_tools.py` serves the tools on the cdd server: *OverlayNodeTools*, an annotated toolset,
  holds one toolset per node type of every overlay whose `templates/<practice>/` holds a template named after one of its
  schema's node types (today the CDD overlay alone), so nothing in `harness/mcp` changes and `graph.batch` finds them by
  name. Only show, new and new_<child> are built; the other verbs are listed by `overlay-node-tools.node_types`.
- A type nothing owns whose path has a placeholder is a root and gets `new`, made with its name.
- A new_<child> takes the child's value fields, its link: fields as lists of path identities, and each placeholder of its
  path that neither a field nor a node above fills, such as a rule's `{file}`.
- *PatternNode* keeps no nodes: each call finds them by path identity in the project's files, so a restart loses
  nothing. A folder node's own file is written where its field ending in the template's extension says
  (`schema: model/schema.yaml`).
- Not yet: the nodes are not on the knowledge graph and their edits are not kept in the change log (each edit of a
  `graph.batch` answers position 0).
