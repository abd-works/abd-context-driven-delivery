import type { BatchAnsweredData, ExplorerEntryData, NodeCreationData, NodeData } from '@cdd/harness/graph/graph';
import { GraphClientGenerated } from '@cdd/harness/graph/graph';
import type { TreeDrawing } from '../../shared/graph/drawn-edits';
import type { NodeEditing } from './node-graph-view';
import type { ChildAdding } from './node-graph-views';

// A refusal the graph wrote for the person, such as a name the map already holds, which the page shows beside the +
// rather than in the failure pane.
export class NodeEditRefused extends Error {}

// Adds a node of creation's kind called name under the entry of under, through graph.batch, as every + of the tree
// and the Node Editor adds one: drawn under it at once, last, by its name alone, then, once the graph answers, drawn
// whole where the graph put it (EditAnswered.made), with the path and file its tools name it by, so it can be moved,
// renamed or removed before the trees are read again. A tree gives shownUnder, told the entries to open so the new node
// shows: the entry it is added under at once, and the one the graph put it under once it answers, which can be another,
// as the Story Map is for an epic added through the + of the Stories practice. A refusal written for the person is
// thrown as NodeEditRefused; any other failure by its kind.
export function added(editing: NodeEditing, under: string, creation: NodeCreationData, name: string, shownUnder: (nodeIds: string[]) => void = () => undefined): Promise<BatchAnsweredData | null> {
  const drawn = drawnEntry(under, creation.label, name);
  const send = async () => {
    const answer = await new GraphClientGenerated(editing.api).batch([{ tool: creation.tool, arguments: { ...creation.arguments, name } }]);
    const failed = answer?.failed ? answer.edits.find((each) => each.failure) : undefined;
    if (failed?.refusal) throw new NodeEditRefused(failed.refusal);
    if (failed) throw new Error(failed.failure);
    return answer;
  };
  const drawing: TreeDrawing = (trees) => trees.withAdded(under, drawn, null);
  shownUnder([under]);
  return editing.sending.sent(drawing, send, (answer) => {
    const made = answer?.edits.flatMap((each) => each.made ?? []) ?? [];
    shownUnder(made.map((place) => place.under));
    return made.length === 0 ? drawing : (trees) => made.reduce((each, place) => each.withAdded(place.under, place.entry, place.after), trees);
  });
}

// What the + of node offers to add under it: each child its practice registered, sent through graph.batch to the
// node's own tool with the node's file and path.
export function childCreations(node: NodeData, children: ChildAdding[]): NodeCreationData[] {
  const file = node.file_named_by_tools;
  return children.map((child): NodeCreationData => ({ label: child.label, tool: child.tool, arguments: child.byFileAlone ? { file } : { file, read_path: node.path } }));
}

// The entry a node being added is drawn as until the graph answers it: its name, under the entry it is added to, and no
// path, so no edit is offered on it until it is whole.
function drawnEntry(under: string, label: string, name: string): ExplorerEntryData {
  return {
    node: { node_id: `drawn:${under}/${name}`, name, type: label.replace(/[^A-Za-z]/g, ''), source: null, type_label: label, practice: '', path: '', file_named_by_tools: '' },
    label: name,
    children: [],
    rules: [],
    outdated_rules: [],
    rule_texts: {},
    metrics: [],
    warnings: [],
    is_unread: false,
    has_unread_links: false,
    unread_files_naming_it: null,
    files_changed_since_check: 0,
    edge: null,
    children_left_out: 0,
    creations: [],
    violation_total: 0,
  };
}
