import type { BatchEdit, CddApi } from '../../cdd-shared';
import type { BatchAnsweredData, ExplorerEntryData, MadeInTreeData, NodeCreationData, NodeData } from './graph';
import type { NodeEntered, NodeEntry } from './node-view';
import { GraphClientGenerated, blankExplorerEntryData } from './graph';
import type { TreeDrawing, TreePlace, TreeSending } from './explorer-trees';
import type { NodeGraphViews } from './node-graph-views';

// What a tree entry, a node's name or the Node Editor edits its node with: the views each practice registered, the
// page's API, how an edit is sent, which draws it on the trees at once and reads them again once it answers; where the
// tree offers the ✎ on an entry, what it does: choose the node and turn the Node Editor on; and what is told of a node an
// edit gave another id, such as a rename, so what holds it takes the node as it is now (ChosenNodes.nodeChanged); and
// what is told of a node removed, so what holds it lets it go (ChosenNodes.nodeRemoved).
// caught is the one place the page catches what the person entered (EntriesCaughtBy), given each add, rename, remove and
// move before it is sent.
// failed is where the page sends a failure that is no refusal, such as the Knowledge Graph's failure pane or the Files
// app's notices: the page gives it, since the base knows no page.
export type NodeEditing = { views: NodeGraphViews; api: CddApi; sending: TreeSending; edit?: (node: NodeData) => void; changed?: (nodeId: string, node: NodeData) => void; removed?: (node: NodeData) => void; caught?: (entered: NodeEntered) => void; failed: (failure: unknown, context: string) => void };

// One child the + of an entry or of the Node Editor offers to add: what a person calls it, and the edit graph.batch is
// sent to add one called name.
export type ChildAdding = { label: string; edit: (name: string) => BatchEdit };

// A refusal the graph wrote for the person, such as a name the map already holds, which the page shows beside the +
// rather than in the failure pane.
export class NodeEditRefused extends Error {}

// What an edit that threw tells, once: a refusal written for the person is said by Not saved beside the edits
// (DrawnEdits, the base node's sending), so it goes nowhere else; any other failure goes where the page sends failures
// (NodeEditing.failed), such as the failure pane, which sends it to the chat to fix.
// Handed to the failure pane as well, a refusal was said twice and sent the chat a failure to fix that was the person's
// to read (card c2edf049b896, from the review of 087f5bcfa356).
export function editFailed(editing: NodeEditing, failure: unknown, context: string): void {
  if (failure instanceof NodeEditRefused) return;
  editing.failed(failure, context);
}

// What the person entered on node in the tree, given to the one place the page catches what is entered (NodeEditing.caught,
// EntriesCaughtBy), as a node's view gives what is entered in it, before the edit is sent; kind is the node's kind's tools,
// such as epic, and nothing is given for a node of no kind.
function entered(editing: NodeEditing, node: { type: string; practice?: string }, entry: NodeEntry): void {
  const kind = editing.views.ofType(node.type);
  if (!kind || !editing.caught) return;
  editing.caught({ node, kind: kind.tools, practice: node.practice ?? '', entry });
}

// Adds a node of adding's kind called name under the entry of under, through graph.batch, as every + of the tree
// and the Node Editor adds one: drawn under it at once, last, by its name alone, then, once the graph answers, drawn
// whole where the graph put it (EditAnswered.made), with the path and file its tools name it by, so it can be moved,
// renamed or removed before the trees are read again. A tree gives shownUnder, told the entries to open so the new node
// shows: the entry it is added under at once, and the one the graph put it under once it answers, which can be another,
// as the Story Map is for an epic added through the + of the Stories practice. A refusal written for the person is
// thrown as NodeEditRefused; any other failure by its kind.
export function added(editing: NodeEditing, parent: NodeData, adding: ChildAdding, name: string, shownUnder: (nodeIds: string[]) => void = () => undefined): Promise<BatchAnsweredData | null> {
  const under = parent.node_id;
  entered(editing, parent, { operation: 'add', values: { child: adding.label, name } });
  const drawn = drawnEntry(under, adding.label, name);
  const send = () => batchSent(editing, adding.edit(name));
  const drawing: TreeDrawing = (trees) => trees.withAdded(under, drawn, null);
  shownUnder([under]);
  return editing.sending.sent(drawing, send, (answer) => {
    const made = answer?.edits.flatMap((each) => each.made ?? []) ?? [];
    shownUnder(made.map((place) => place.under));
    return made.length === 0 ? drawing : (trees) => made.reduce((each, place) => each.withAdded(place.under, place.entry, place.after), trees);
  }, toldOf);
}

// Whether node's kind renames it: its generated edits hold a rename. A practice's root, an area, or a node whose practice
// registered no views does not.
export function renames(editing: NodeEditing, node: NodeData): boolean {
  return Boolean(editsOf(editing, node)?.rename);
}

// node's generated edits, naming it where the graph names it now (NodePlaces, kept by the page's sending), which is
// another path than the tree shows it at when an edit of a node above it moved or renamed it since the tree was read.
function editsOf(editing: NodeEditing, node: NodeData) {
  const kind = editing.views.of(node);
  if (!kind) return undefined;
  const now = editing.sending.places.placeOf(node);
  return kind.client(editing.api, now.file, now.read_path).edits;
}

// Renames node name through its own node tool's rename, built by its client's edits and sent through graph.batch: drawn under its new name at once,
// then, once the graph answers, drawn as the graph holds it now (EditAnswered.changed), with the id and path a rename
// gives it, so its next edit names it where it is (GitHub #271: a second rename named the old path). The node's id and
// what the page holds of it change too (NodeEditing.changed), so the Node Editor and the chosen nodes take the renamed
// node. A refusal written for the person is thrown as NodeEditRefused; any other failure by its kind.
export function renamed(editing: NodeEditing, node: NodeData, name: string): Promise<BatchAnsweredData | null> {
  const edits = editsOf(editing, node);
  // Bound before the send, which TypeScript does not narrow edits in; each generated edit reads its node's place from its edits.
  const rename = edits?.rename?.bind(edits);
  if (!rename) return Promise.resolve(null);
  entered(editing, node, { field: 'name', value: name });
  const send = async () => {
    const answer = await batchSent(editing, rename(name));
    editing.sending.places.answered(node.path, answer);
    const now = changedOf(answer)[0];
    if (now) editing.changed?.(node.node_id, now.entry.node);
    return answer;
  };
  return editing.sending.sent((trees) => trees.withRenamed(node.node_id, name), send, (answer) => {
    const now = changedOf(answer)[0];
    return now ? (trees) => trees.withReplaced(node.node_id, now.entry) : (trees) => trees.withRenamed(node.node_id, name);
  }, toldOf);
}

// Removes node through its own node tool's remove, sent through graph.batch as a rename is: taken off the tree at once,
// and once the graph answers, what holds the node lets it go (NodeEditing.removed), and what the remove left for the
// person is said on the panel (toldOf, PanelSavingView), such as a story test in a language the session did not choose that still holds
// the scenario, so a node that stays says why (card 087f5bcfa356). A refusal written for the person is thrown as
// NodeEditRefused; any other failure by its kind; either throws before anything is told, so a remove that answers,
// with or without anything in its answer, removed the node (card d0bd7ea6b8b4).
export function removed(editing: NodeEditing, node: NodeData): Promise<BatchAnsweredData | null> {
  const edits = editsOf(editing, node);
  // Bound before the send, which TypeScript does not narrow edits in; each generated edit reads its node's place from its edits.
  const remove = edits?.remove?.bind(edits);
  if (!remove) return Promise.resolve(null);
  entered(editing, node, { operation: 'remove', values: {} });
  const send = async () => {
    const answer = await batchSent(editing, remove());
    editing.removed?.(node);
    return answer;
  };
  return editing.sending.sent((trees) => trees.withRemoved(node.node_id), send, undefined, toldOf);
}

// Moves the node of nodeId with edit, its own move sent through graph.batch, as a rename is: drawn where to says at once,
// then, once the graph answers, drawn as the graph holds it now (EditAnswered.changed), with the path a move to another
// parent gives it, so its next edit names it where it is, and what the page holds of it takes it as it is now
// (NodeEditing.changed); a move beside its siblings keeps its path, and is answered with no change. A move to the end of
// an area is the node's own move after the last node, one edit (card f997629e01a8; card dd2a52877138: a drop called the
// node's client, whose answer the tree never drew, so the node kept a path it no longer had). A refusal written for the
// person is thrown as NodeEditRefused; any other failure by its kind.
// node's read_path is the path the tree shows it at, which the page's sending names it by from the answer on.
export function moved(editing: NodeEditing, node: { node_id: string; type: string; practice?: string; read_path: string }, edit: BatchEdit, to: TreePlace): Promise<BatchAnsweredData | null> {
  const nodeId = node.node_id;
  entered(editing, node, { operation: 'move', values: to });
  const drawing: TreeDrawing = (trees) => trees.withMoved(nodeId, to);
  const nowOf = (answer: BatchAnsweredData | null) => answer?.edits[0]?.changed?.[0];
  const send = async () => {
    const answer = await batchSent(editing, edit);
    editing.sending.places.answered(node.read_path, answer);
    const now = nowOf(answer);
    if (now) editing.changed?.(nodeId, now.entry.node);
    return answer;
  };
  return editing.sending.sent(drawing, send, (answer) => {
    const now = nowOf(answer);
    return now ? (trees) => drawing(trees).withReplaced(nodeId, now.entry) : drawing;
  }, toldOf);
}

// What the edits of answer left for the person to look at, as the node each changed tells it with its answer
// (EditAnswered.told, PersistentNode.told_with_answer), each under the name of the field that says it, such as the code a
// remove left as it was under Code left; empty when they told nothing. The base node tells it for every practice, so
// this names no practice's field.
export function toldOf(answer: BatchAnsweredData | null): string {
  const told = (answer?.edits ?? []).flatMap((each) => Object.entries(each.told ?? {}));
  return told.map(([field, lines]) => `${fieldSaid(field)}:\n${lines.join('\n')}`).join('\n');
}

// A field's name as the person reads it: code_left as Code left.
function fieldSaid(field: string): string {
  const words = field.replace(/_/g, ' ');
  return words.charAt(0).toUpperCase() + words.slice(1);
}

// answer, as the graph answered edits sent through graph.batch, made in order, when it made every one; else the first
// edit it did not make is thrown as refused makes it of its refusal, written for the person, and its failure. Every
// edit of the base reads the answer here: a node view's (batchSent) and a root's (RootShownWhole.batched).
export function batchKept(answer: BatchAnsweredData, refused: (refusal: string, failure: string) => Error): BatchAnsweredData {
  const failed = answer.edits.find((each) => each.failure);
  if (failed) throw refused(failed.refusal, failed.failure);
  return answer;
}

// One edit sent through graph.batch, answered as the graph answers it; a refusal written for the person is thrown as
// NodeEditRefused, any other failure by its kind.
async function batchSent(editing: NodeEditing, edit: BatchEdit): Promise<BatchAnsweredData | null> {
  const answer = await new GraphClientGenerated(editing.api).batch([edit]);
  return answer && batchKept(answer, (refusal, failure) => (refusal ? new NodeEditRefused(refusal) : new Error(failure)));
}

// Each node the edits of answer changed, where the tree shows it now.
function changedOf(answer: BatchAnsweredData | null): MadeInTreeData[] {
  return answer?.edits.flatMap((each) => each.changed ?? []) ?? [];
}

// What the + of node offers to add under it: each child its kind declares, none for a node of no kind, sent through
// graph.batch to the node's own tool, which its generated edits name with the node's place as the page's sending names
// it when the child is added.
export function childAddings(editing: NodeEditing, node: NodeData): ChildAdding[] {
  const kind = editing.views.of(node);
  return (kind?.childKinds ?? []).map((child) => ({ label: child.label, edit: (name) => child.edit(editing.sending.places.placeOf(node), name) }));
}

// What the + of an entry no node stands on offers, such as the Stories practice's, which the graph answers with the
// tool that adds each (PracticeReading.explorer_creations).
export function creationAddings(creations: NodeCreationData[]): ChildAdding[] {
  return creations.map((creation) => ({ label: creation.label, edit: (name) => ({ tool: creation.tool, arguments: { ...creation.arguments, name } }) }));
}

// The entry a node being added is drawn as until the graph answers it: its name, under the entry it is added to, and no
// path, so no edit is offered on it until it is whole.
function drawnEntry(under: string, label: string, name: string): ExplorerEntryData {
  const blank = blankExplorerEntryData();
  return {
    ...blank,
    node: { ...blank.node, node_id: `drawn:${under}/${name}`, name, type: label.replace(/[^A-Za-z]/g, ''), type_label: label },
    label: name,
  };
}
