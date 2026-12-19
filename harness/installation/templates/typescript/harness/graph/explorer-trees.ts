import type { EntriesBelowData, ExplorerEntryData, NodeData, RuleOnNodeData } from './graph';
import { pathMoved, type CarriedOnRead, type Drawing, type EditSending, type MovedDrawing } from './drawn-edits';

// What an edit draws on the Knowledge Graph's trees (Drawing, of the base node's sending).
export type TreeDrawing = Drawing<ExplorerTrees>;

// How the Knowledge Graph's tree, and the Node Editor while the tree shows, send an edit: drawn on the trees at once.
export type TreeSending = EditSending<ExplorerTrees>;

// What a read of the trees keeps of the drawings on it: the first id of each node a rename gave another, so a renamed
// node the person had open stays open.
export const carryFirstIds: CarriedOnRead<ExplorerTrees> = (read, drawn) => read.withFirstIdsOf(drawn);

// How a pane of trees draws a place the page gave while it was off the page (DrawnEdits' moved).
export const placeGiven: MovedDrawing<ExplorerTrees> = (trees, from, to) => trees.withPlaceGiven(from, to);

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
  // the entry of a node, drawn with the path it was read at: the page's sending names it, and every node below it,
  // where the graph's answer put it (NodePlaces). As they were when the trees do not show the node or where it goes.
  withMoved(nodeId: string, to: TreePlace): ExplorerTrees {
    const moved = found(this.entries, nodeId);
    const target = 'under' in to ? to.under : 'before' in to ? to.before : to.after;
    if (!moved || target === nodeId || !found(this.entries, target)) return this;
    const rest = without(this.entries, nodeId);
    if ('under' in to) {
      const parent = found(rest, to.under);
      if (!parent) return this;
      const into = (held: ExplorerEntryData) => (held.children_left_out > 0 && held.children.length === 0 ? { ...held, children_left_out: held.children_left_out + 1 } : { ...held, children: [...held.children, moved] });
      return new ExplorerTrees(changed(rest, to.under, into), this.firstRead, this.firstIds);
    }
    const beside = (entries: ExplorerEntryData[]): ExplorerEntryData[] => {
      const index = entries.findIndex((each) => each.node.node_id === target);
      if (index < 0) return entries.map((each) => ({ ...each, children: beside(each.children) }));
      const place = 'before' in to ? index : index + 1;
      return [...entries.slice(0, place), moved, ...entries.slice(place)];
    };
    return new ExplorerTrees(beside(rest), this.firstRead, this.firstIds);
  }

  // These trees with the entry of nodeId named name.
  withRenamed(nodeId: string, name: string): ExplorerTrees {
    return new ExplorerTrees(changed(this.entries, nodeId, (held) => ({ ...held, label: name, node: { ...held.node, name } })), this.firstRead, this.firstIds);
  }

  // These trees with each node at the path from, or under it, named at to instead, as the page's record of places gave it
  // while the pane drawing them was off the page (DrawnEdits' moved), so the pane names it where the graph does.
  withPlaceGiven(from: string, to: string): ExplorerTrees {
    const placed = (entries: ExplorerEntryData[]): ExplorerEntryData[] => entries.map((entry) => {
      const path = pathMoved(entry.node.path, from, to);
      return { ...entry, node: path === entry.node.path ? entry.node : { ...entry.node, path }, children: placed(entry.children) };
    });
    return new ExplorerTrees(placed(this.entries), this.firstRead, this.firstIds);
  }

  // These trees with entry in place of the entry of nodeId, wherever it sits, as the graph answered a node an edit
  // changed (EditAnswered.changed): a rename gives the node another id and path, which its next edit names. The graph
  // answers the entry closed (Graph.changed_in_tree), so the children shown under it stay, drawn as they were read,
  // while its branch is read again, as the children the answer left out say; the page's sending names each where the
  // answer put it (NodePlaces; card f997629e01a8: a story under an epic nested two deep left the tree on the epic's
  // rename, and was named by its old path).
  withReplaced(nodeId: string, entry: ExplorerEntryData): ExplorerTrees {
    const firstIds = new Map(this.firstIds).set(entry.node.node_id, this.firstIdOf(nodeId));
    const kept = (held: ExplorerEntryData): ExplorerEntryData => (entry.children.length || !held.children.length ? entry : { ...entry, children: held.children });
    return new ExplorerTrees(changed(this.entries, nodeId, kept), this.firstRead, firstIds);
  }

  // These trees as the guidance panel shows them, with no read: each practice's root only while its practice is on
  // (practices, every practice while null), and each entry only while its node is in what the panel chose (chosen, the
  // filter its selection answers, GuidanceSelection.graph_filter): of a type it names, read from or written in a file it
  // names (written_in), and in a format group it names (formats), as the entry names its own files and their groups
  // (ExplorerEntry.files, format_groups); a kind it names none of keeps every node. Which types, files and formats a
  // choice names is the server's to say: the page only asks whether an entry is among them. An entry not chosen stays
  // as the way to one that is, or while it holds entries not read yet, which may be; a practice's root always stays.
  // The first read stays the same, so an entry the person had open stays open and is not read again (the person,
  // 2026-12-17: "we just add or remove what we need not redraw the whole tree"; card 9b39e3b56078: the trees are read
  // once, whole, and a stage or a format pressed reads nothing).
  keptTo(chosen: TreesChoice, practices: string[] | null): ExplorerTrees {
    const isChosen = choiceOf(chosen);
    const mayHold = belowChosen(chosen, practices);
    const kept = (entry: ExplorerEntryData): ExplorerEntryData | null => {
      const children = entry.children.map(kept).filter((child): child is ExplorerEntryData => child !== null);
      const isWay = WAY_TYPES.has(entry.node.type);
      const leftOut = entry.children.length === 0 && entry.children_left_out > 0 && mayHold(entry.below) ? entry.children_left_out : 0;
      const stays = (entry.node.type === 'Practice' && !chosen.written_in?.length) || (!isWay && isChosen(entry)) || children.length > 0 || leftOut > 0;
      return stays ? { ...entry, children, children_left_out: leftOut } : null;
    };
    const roots = this.entries.filter((root) => practices === null || !root.node.practice || practices.includes(root.node.practice));
    return new ExplorerTrees(roots.map(kept).filter((root): root is ExplorerEntryData => root !== null), this.firstRead, this.firstIds);
  }

  // The practices whose roots these trees hold, by key.
  get practicesHeld(): string[] {
    return this.entries.map((root) => root.node.practice).filter(Boolean);
  }

  // The id of every node these trees hold, which their counts are read again for.
  get nodeIds(): string[] {
    return [...walkedEntries(this.entries)].map((entry) => entry.node.node_id).filter(Boolean);
  }

  // The ids of the entries whose children these trees hold, below the practices' roots and their areas, which come
  // with the roots: what a read with another filter reads again, each in its place, so nothing the person opened closes.
  // A parent comes before the entries under it.
  get branchesHeld(): string[] {
    return [...walkedEntries(this.entries)].filter((entry) => entry.children.length > 0 && !WAY_TYPES.has(entry.node.type)).map((entry) => entry.node.node_id);
  }

  // These trees with each entry counting the violations totals gives its node, the count drawn beside it; an entry
  // totals does not name keeps its count.
  withTotals(totals: Record<string, number>): ExplorerTrees {
    const counted = (entry: ExplorerEntryData): ExplorerEntryData => ({ ...entry, violation_total: totals[entry.node.node_id] ?? entry.violation_total, children: entry.children.map(counted) });
    return new ExplorerTrees(this.entries.map(counted), this.firstRead, this.firstIds);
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

  // The entry of nodeId, with the entries below it as the trees hold them; none for a node the trees do not hold.
  entryOf(nodeId: string): ExplorerEntryData | null {
    return found(this.entries, nodeId);
  }

  // The entry of nodeId where it is placed under its parent, never where a relationship shows it; none for a node the
  // trees do not place.
  placedEntryOf(nodeId: string): ExplorerEntryData | null {
    return entryPlaced(this.entries, (entry) => entry.node.node_id === nodeId);
  }

  // The ids of the entries the trees hold at places, wherever they show.
  idsAt(places: NodePlace[]): string[] {
    if (!places.length) return [];
    return [...walkedEntries(this.entries)].filter((entry) => places.some((place) => isAt(entry, place))).map((entry) => entry.node.node_id);
  }

  // The keys of the entries to open so the nodes at places show: each entry above one of them that the trees hold now. An
  // entry opened reads the entries below it, and those above a place are opened in turn once they arrive.
  keysAbove(places: NodePlace[]): string[] {
    if (!places.length) return [];
    return [...walkedEntries(this.entries)].filter((entry) => places.some((place) => isAbove(entry, place))).map((entry) => entry.node.node_id || entry.node.name);
  }
}

// A node of the graph by its place: the practice it is of and its path, as session.file_nodes names the nodes a file
// holds. A tree is joined to it by that path identity alone, never by a node's name (graph-identity).
export type NodePlace = { practice: string; path: string };

// The first entry isIt answers, where it is placed under its parent, never where a relationship shows it.
export function entryPlaced(entries: ExplorerEntryData[], isIt: (entry: ExplorerEntryData) => boolean): ExplorerEntryData | null {
  for (const entry of entries) {
    if (entry.edge) continue;
    if (isIt(entry)) return entry;
    const below = entryPlaced(entry.children, isIt);
    if (below) return below;
  }
  return null;
}

const isAt = ({ node }: ExplorerEntryData, place: NodePlace): boolean => node.practice === place.practice && node.path === place.path;

// Whether entry stands above the node at place in its practice's tree: the practice's root, whose entries are read when
// it opens; an entry whose path the place's path goes on from; or an entry of no path of its own, such as the Story Map,
// while an entry read below it is the node or stands above it.
function isAbove(entry: ExplorerEntryData, place: NodePlace): boolean {
  const { node } = entry;
  if (node.practice !== place.practice || isAt(entry, place)) return false;
  if (node.path) return place.path.startsWith(`${node.path}/`);
  if (node.type === 'Practice') return true;
  return entry.children.some((child) => isAt(child, place) || isAbove(child, place));
}

// The node types kept only as the way to the nodes below them, never by what is chosen: a practice's root and an area of
// it (ExplorerLevel, harness/graph/explorer.py).
const WAY_TYPES = new Set(['Practice', 'Area']);

// What the guidance panel chose to show of the trees, as its selection answers it (GuidanceSelection.graph_filter): the
// node types, the files a node is read from or written in, and the format groups; a kind named by none keeps every
// node. The folders it names for the server to read (paths) say nothing of a tree read whole.
export type TreesChoice = { types?: string[]; written_in?: string[]; formats?: string[] };

// Whether an entry is in choice: of a type it names, in a file it names, in a format group it names.
function choiceOf({ types = [], written_in = [], formats = [] }: TreesChoice): (entry: ExplorerEntryData) => boolean {
  const shownTypes = new Set(types.map(typeWords));
  const files = new Set(written_in);
  const groups = new Set(formats);
  const isAmong = (named: Set<string>, held: string[] | undefined): boolean => named.size === 0 || (held ?? []).some((each) => named.has(each));
  return (entry) => (shownTypes.size === 0 || shownTypes.has(typeWords(entry.node.type))) && isAmong(files, entry.files) && isAmong(groups, entry.format_groups);
}

// Whether the entries a closed entry left out may hold one in choice, from what the server says lies below it
// (EntriesBelow): of a node type it names, of a practice on, and, while that is all that lies below, in a format group
// and a file it names. Past the few files it names, the files below are not known, so a files choice keeps the entry,
// which may then open to nothing. An entry that says nothing of what lies below may hold anything.
function belowChosen({ types = [], formats = [], written_in = [] }: TreesChoice, practices: string[] | null): (below: EntriesBelowData | null | undefined) => boolean {
  const shownTypes = new Set(types.map(typeWords));
  const groups = new Set(formats);
  const files = new Set(written_in);
  return (below) => {
    if (!below) return true;
    if (practices !== null && below.practices.length > 0 && !below.practices.some((practice) => practices.includes(practice))) return false;
    if (shownTypes.size > 0 && !below.types.some((type) => shownTypes.has(typeWords(type)))) return false;
    if (!below.is_whole) return true;
    if (groups.size > 0 && below.format_groups.length > 0 && !below.format_groups.some((group) => groups.has(group))) return false;
    return files.size === 0 || !below.are_files_named || below.files.some((file) => files.has(file));
  };
}

// A node type in the words a filter names it by, in any case: OoadClass, ooad-class and ooad_class are one type, as the
// server's Filter.is_of_chosen_type reads them.
function typeWords(type: string): string {
  return type.replace(/([a-z0-9])([A-Z])/g, '$1_$2').replace(/[-\s]+/g, '_').toLowerCase();
}

function* walkedEntries(entries: ExplorerEntryData[]): Generator<ExplorerEntryData> {
  for (const entry of entries) {
    yield entry;
    yield* walkedEntries(entry.children);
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

function found(entries: ExplorerEntryData[], nodeId: string): ExplorerEntryData | null {
  for (const entry of entries) {
    if (entry.node.node_id === nodeId) return entry;
    const below = found(entry.children, nodeId);
    if (below) return below;
  }
  return null;
}


// The trees a pane draws: those held, kept to what the guidance panel chose and the practices it has on, in the page,
// with no read (ExplorerTrees.keptTo); the same trees handed back until the trees held, the choice or the practices
// change, so the tree is handed the same trees and draws nothing again for nothing. Every pane that draws the
// session's trees, the Knowledge Graph's and the File Explorer's graph, keeps them here, so a practice turned off leaves
// every pane alike.
export class TreesKept {
  #view: { held: ExplorerTrees; key: string; shown: ExplorerTrees } | null = null;
  #practicesOn: string | null = null;

  // Says the practices the guidance panel has on, as the one text it keeps them as (SelectionFollowed.practicesOn), null
  // until it has read them; answers whether they changed, so a pane that holds its trees draws them again only then.
  practicesShown(practicesOn: string | null): boolean {
    if (practicesOn === this.#practicesOn) return false;
    this.#practicesOn = practicesOn;
    return true;
  }

  // The practices the guidance panel has on, by key; null until it has read them, so every practice's tree shows.
  get practices(): string[] | null {
    return this.#practicesOn === null ? null : this.#practicesOn.split(',').filter(Boolean);
  }

  // The trees held kept to chosen, what the panel chose, and to the practices it has on; no practice while nothing is
  // chosen (chosen null), so the trees read before are kept for when something is chosen again but never drawn beside
  // the word that nothing is.
  of(held: ExplorerTrees, chosen: TreesChoice | null): ExplorerTrees {
    const practices = chosen === null ? [] : this.practices;
    const key = `${JSON.stringify(chosen)};${practices?.join(',') ?? ''}`;
    if (this.#view?.held !== held || this.#view.key !== key) this.#view = { held, key, shown: held.keptTo(chosen ?? {}, practices) };
    return this.#view.shown;
  }
}
