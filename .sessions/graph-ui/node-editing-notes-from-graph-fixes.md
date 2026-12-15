# Node editing: what graph-fixes reported on 2026-12-15

For card 7b577c6c43cc, Edit Node In Practice Explorer. It is on main at 63ec67122, so merge main into graph-ui before that card starts. This is graph-fixes' report; try each call before building on it.

## Reading a node's values

`graph.editable_facts(node_id)`, in the generated client `editableFacts(nodeId)`, answers a list of `EditableFactData` or null: one entry for each value a person can change, in the practice's order.

- Each entry has `name`, `label`, `value`, `is_read`, `value_type` (string, number, boolean, list, object), `choices`, `tool` (such as `story.change_kind`), `arguments` (`file`, `read_path` and others), `value_argument` and `is_sent_as_json`.
- To save, call `tool` with `arguments` plus the new value under `value_argument`. When `is_sent_as_json` is true, send the value as JSON text.
- When `is_read` is false, show "not read yet", not an empty box. Empty `choices` means any value may be given.
- Ask again after a save, since a rename changes `read_path` in every entry.
- A step has no `name`; its words are `text`, with their markup.
- A story with no scenarios file offers notes, terms, evidence and front matter as empty. The tool refuses a change and says to add a scenario first: show that text.
- An empty list means no tool of its own writes anything on the node. Every Stories kind answers fully; a class's members are not in it yet.
- Not judged yet. Measured at 0.01 to 0.54 s.

## Findings that may be out of date

`ExplorerEntry` has `outdated_rules` (the rules of that node whose finding may be out of date), `files_changed_since_check` (a number on the practice's root, 0 elsewhere) and `has_unread_links`. `graph.return_nodes` gives `may_be_outdated` on each rule.

## Rules for now

- After `scenario.move_under`, call `graph.refresh` with the scenarios file it left, before any other edit. Otherwise the next edit can change another scenario. graph-fixes is fixing this first.
- Renaming or moving an epic or sub-epic leaves nothing at the old path now, but the judge has not checked it again: commit before one. The largest takes 11 to 13 s.
- `session.graph_trees` reads at most ten unread files a call and does not say the rest wait. Ask for the files on screen, or call until nothing new comes. Open the tree with it, not with `graph.load_practice_roots`.
- After a rename or a story move, list the scenarios files from disk again: old paths bring back fewer scenarios with no message.
- Removing a story or epic leaves its scenarios in their file: say so to the person.
- Leave links out of the page: `step.link` refuses many class names, and `step.unlink` can leave the link in the file.
- Stay on markdown and Python for scenarios. Do not choose TypeScript for a session yet: it slowed the shared server for every chat.
