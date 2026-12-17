import type { ExplorerEntryData, NodeData, RuleOnNodeData } from '@cdd/harness/graph/graph';
import type { CarriedOnRead, Drawing, EditSending } from '@cdd/harness/graph/drawn-edits';

// What an edit draws on the Knowledge Graph's trees (Drawing, of the base node's sending).
export type TreeDrawing = Drawing<ExplorerTrees>;

// How the Knowledge Graph's tree, and the Node Editor while the tree shows, send an edit: drawn on the trees at once.
export type TreeSending = EditSending<ExplorerTrees>;

// What a read of the trees keeps of the drawings on it: the first id of each node a rename gave another, so a renamed
// node the person had open stays open.
export const carryFirstIds: CarriedOnRead<ExplorerTrees> = (read, drawn) => read.withFirstIdsOf(drawn);

// What a row shows for entry: the label Python gave it, which tells it apart from the entries beside it.
export function labelOf(entry: ExplorerEntryData): string {
  return entry.label;
}

// One row below an entry: an entry placed straight under it, or the entries one relationship puts there, together
// under the relationship's kind, as each carries the edge that placed it.
export type BelowRow = { entry: ExplorerEntryData } | { relation: string; entries: ExplorerEntryData[] };

// The rows below entry: each part in its place, and each relationship's entries under one row, where the first of
// them comes.
export function rowsBelow(entry: ExplorerEntryData): BelowRow[] {
  const rows: BelowRow[] = [];
  const relations = new Map<string, ExplorerEntryData[]>();
  for (const child of entry.children) {
    if (!child.edge) {
      rows.push({ entry: child });
      continue;
    }
    const held = relations.get(child.edge.kind);
    if (held) {
      held.push(child);
      continue;
    }
    const entries = [child];
    relations.set(child.edge.kind, entries);
    rows.push({ relation: child.edge.kind, entries });
  }
  return rows;
}

// The practice trees the explorer shows, as Python answered them, with each branch read later in the place of the entry
// that left it out. It answers what the page asks of the trees: the rules a node runs, whether an entry breaks one.
export class ExplorerTrees {
  static readonly NONE = new ExplorerTrees([]);

  // firstRead is the same for trees a branch was put in as for those they came from, and another for trees read again.
  // firstIds holds, for each node an edit gave another id since these trees were read, the id it was read with.
  constructor(
    readonly entries: ExplorerEntryData[],
    readonly firstRead: object = {},
    private readonly firstIds: ReadonlyMap<string, string> = new Map(),
  ) {}

  // The id the node of nodeId had when these trees were read: a renamed node gets another id, and the tree opens it
  // under that id when it was open under the first, so a branch the person had open is read again at once under the
  // new path, such as a story test that moved with its story.
  firstIdOf(nodeId: string): string {
    return this.firstIds.get(nodeId) ?? nodeId;
  }

  // These trees with branch in place of the closed entry it opens: the one that left its children out, its home place.
  withBranch(branch: ExplorerEntryData): ExplorerTrees {
    return new ExplorerTrees(this.entries.map((entry) => opening(entry, branch)), this.firstRead, this.firstIds);
  }

  // These trees with entry drawn under the entry under, after the entry after there: first when after is empty, last
  // when it is null or the trees do not show it. As they were when they show entry's node already, or not under. An entry under
  // whose children are left out counts one more left out, so it reads them, the new one too, once opened.
  withAdded(under: string, entry: ExplorerEntryData, after: string | null): ExplorerTrees {
    if (!found(this.entries, under) || found(this.entries, entry.node.node_id)) return this;
    return this.#changedUnder(under, (held) => (held.children_left_out > 0 && held.children.length === 0 ? { ...held, children_left_out: held.children_left_out + 1 } : { ...held, children: placed(held.children, entry, after) }));
  }

  // These trees without the entry of nodeId, wherever it sits, and every entry below it.
  withRemoved(nodeId: string): ExplorerTrees {
    // A node removed keeps no first id, so a node a later read gives its id is never taken for it.
    const firstIds = new Map(this.firstIds);
    firstIds.delete(nodeId);
    return new ExplorerTrees(without(this.entries, nodeId), this.firstRead, firstIds);
  }

  // These trees with the entry of nodeId moved before or after the entry of another node, beside it, or last under
  // the entry of a node. A move to another parent gives the node, and every node below it, the path it has there, so
  // the next edit of it names it where it now is. As they were when the trees do not show the node or where it goes.
  withMoved(nodeId: string, to: TreePlace): ExplorerTrees {
    const moved = found(this.entries, nodeId);
    const target = 'under' in to ? to.under : 'before' in to ? to.before : to.after;
    if (!moved || target === nodeId || !found(this.entries, target)) return this;
    const rest = without(this.entries, nodeId);
    if ('under' in to) {
      const parent = found(rest, to.under);
      if (!parent) return this;
      const into = (held: ExplorerEntryData) => (held.children_left_out > 0 && held.children.length === 0 ? { ...held, children_left_out: held.children_left_out + 1 } : { ...held, children: [...held.children, repathed(moved, held.node.path)] });
      return new ExplorerTrees(changed(rest, to.under, into), this.firstRead, this.firstIds);
    }
    const holder = holderOf(rest, target);
    const at = holder ? holder.node.path : '';
    const beside = (entries: ExplorerEntryData[]): ExplorerEntryData[] => {
      const index = entries.findIndex((each) => each.node.node_id === target);
      if (index < 0) return entries.map((each) => ({ ...each, children: beside(each.children) }));
      const place = 'before' in to ? index : index + 1;
      return [...entries.slice(0, place), repathed(moved, at), ...entries.slice(place)];
    };
    return new ExplorerTrees(beside(rest), this.firstRead, this.firstIds);
  }

  // These trees with the entry of nodeId named name.
  withRenamed(nodeId: string, name: string): ExplorerTrees {
    return new ExplorerTrees(changed(this.entries, nodeId, (held) => ({ ...held, label: name, node: { ...held.node, name } })), this.firstRead, this.firstIds);
  }

  // These trees with entry in place of the entry of nodeId, wherever it sits, as the graph answered a node an edit
  // changed (EditAnswered.changed): a rename gives the node another id and path, which its next edit names.
  withReplaced(nodeId: string, entry: ExplorerEntryData): ExplorerTrees {
    const firstIds = new Map(this.firstIds).set(entry.node.node_id, this.firstIdOf(nodeId));
    return new ExplorerTrees(changed(this.entries, nodeId, () => entry), this.firstRead, firstIds);
  }

  // These trees, read again, keeping the first id of each node an edit gave another id in shown, the trees shown
  // until now, so a renamed node the person had open stays open after the whole read.
  withFirstIdsOf(shown: ExplorerTrees): ExplorerTrees {
    return new ExplorerTrees(this.entries, this.firstRead, new Map([...shown.firstIds, ...this.firstIds]));
  }

  #changedUnder(under: string, change: (held: ExplorerEntryData) => ExplorerEntryData): ExplorerTrees {
    return new ExplorerTrees(changed(this.entries, under, change), this.firstRead, this.firstIds);
  }

  // The rules the node nodeId runs, as its entry sends them; none for a node the trees do not hold.
  rulesOf(nodeId: string): RuleOnNodeData[] {
    return found(this.entries, nodeId)?.rules ?? [];
  }

  // The same, telling a node of no rules from a node the trees do not hold, which answers null.
  rulesHeldBy(nodeId: string): RuleOnNodeData[] | null {
    return found(this.entries, nodeId)?.rules ?? null;
  }

  // The node nodeId as its entry sends it; none for a node the trees do not hold.
  nodeOf(nodeId: string): NodeData | null {
    return found(this.entries, nodeId)?.node ?? null;
  }
}

function opening(entry: ExplorerEntryData, branch: ExplorerEntryData): ExplorerEntryData {
  if (entry.node.node_id === branch.node.node_id && entry.children_left_out > 0) return branch;
  return { ...entry, children: entry.children.map((child) => opening(child, branch)) };
}

// Where a node is drawn moved to: before or after the node of another entry, beside it, or last under one.
export type TreePlace = { before: string } | { after: string } | { under: string };

function changed(entries: ExplorerEntryData[], nodeId: string, change: (held: ExplorerEntryData) => ExplorerEntryData): ExplorerEntryData[] {
  return entries.map((entry) => (entry.node.node_id === nodeId ? change(entry) : { ...entry, children: changed(entry.children, nodeId, change) }));
}

function without(entries: ExplorerEntryData[], nodeId: string): ExplorerEntryData[] {
  return entries.filter((entry) => entry.node.node_id !== nodeId).map((entry) => ({ ...entry, children: without(entry.children, nodeId) }));
}

function placed(children: ExplorerEntryData[], entry: ExplorerEntryData, after: string | null): ExplorerEntryData[] {
  if (after === '') return [entry, ...children];
  const index = children.findIndex((each) => each.node.node_id === after);
  return index < 0 ? [...children, entry] : [...children.slice(0, index + 1), entry, ...children.slice(index + 1)];
}

function holderOf(entries: ExplorerEntryData[], nodeId: string): ExplorerEntryData | null {
  for (const entry of entries) {
    if (entry.children.some((child) => child.node.node_id === nodeId)) return entry;
    const below = holderOf(entry.children, nodeId);
    if (below) return below;
  }
  return null;
}

// entry with the path it has under a parent at the path at, empty for an area or a practice's root, as a node's path
// is its parent's and its own last part; each entry below it takes its new path the same way.
function repathed(entry: ExplorerEntryData, at: string): ExplorerEntryData {
  const own = entry.node.path.slice(entry.node.path.lastIndexOf('/') + 1);
  const path = at ? `${at}/${own}` : own;
  if (path === entry.node.path) return entry;
  const before = entry.node.path;
  const moved = (each: ExplorerEntryData): ExplorerEntryData => ({ ...each, node: { ...each.node, path: each.node.path.startsWith(`${before}/`) ? `${path}${each.node.path.slice(before.length)}` : path }, children: each.children.map(moved) });
  return moved(entry);
}

function found(entries: ExplorerEntryData[], nodeId: string): ExplorerEntryData | null {
  for (const entry of entries) {
    if (entry.node.node_id === nodeId) return entry;
    const below = found(entry.children, nodeId);
    if (below) return below;
  }
  return null;
}
