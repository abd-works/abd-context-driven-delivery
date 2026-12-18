import type { ExplorerEntryData } from '@cdd/harness/graph/graph';
import type { ChangedNodeData } from '@cdd/space/session/session';
import { DrawnEdits } from '@cdd/harness/graph/drawn-edits';
import { ExplorerTrees, carryFirstIds } from '@cdd/harness/graph/explorer-trees';
import { NodeTree } from '@cdd/harness/graph/node-tree';
import type { TreeReadWith, TreeReads } from '@cdd/harness/graph/tree-reading';

// The examples of the base's tree of nodes (NodeTree) share: a fake session and the trees it answers, and a tree on it
// that a pane joined.
// An entry of the stories practice at path, with the entries below it, and how many it left out.
export function entry(path: string, children: ExplorerEntryData[] = [], leftOut = 0, name = path.split('/').pop() || 'stories'): ExplorerEntryData {
  return { node: { node_id: `id:${path}`, name, type: path ? 'Node' : 'Practice', type_label: 'Node', removal_question: '', source: null, practice: 'stories', path, file_named_by_tools: '' }, label: name, children, rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: null, files_changed_since_check: 0, edge: null, children_left_out: leftOut, creations: [], violation_total: 0 };
}

export function changed(path: string, path_after: string | null): ChangedNodeData {
  return { practice: 'stories', path, path_after, files: [] };
}

// The stories tree: the epic sell-books, with the sub-epic fill-cart holding the story add-book, and the sub-epic
// check-out, its children left out until it is opened.
export const ROOTS = [entry('', [entry('sell-books', [entry('sell-books/fill-cart', [entry('sell-books/fill-cart/add-book')]), entry('sell-books/check-out', [], 1)])])];

// A session whose reads answer trees whole, and each branch as branches says (null: the graph no longer holds it; an
// Error: the read fails), counting each call.
export class FakeReads implements TreeReads {
  readonly asked: string[] = [];
  // The trees a whole read answers, and the nodes it says the page read for shows open, none said when null.
  trees: ExplorerEntryData[] = ROOTS;
  openNodeIds: string[] | null = null;
  constructor(public branches: Record<string, ExplorerEntryData | null | Error> = {}) {}

  async graphTrees(_paths?: string[], _filter?: Record<string, unknown>, page?: string): Promise<unknown> {
    this.asked.push(page ? `graph_trees for ${page}` : 'graph_trees');
    return this.openNodeIds === null ? { trees: this.trees } : { trees: this.trees, open_node_ids: this.openNodeIds };
  }

  async graphBranch(nodeId: string, _paths?: string[], _filter?: Record<string, unknown>, openedOn?: string): Promise<ExplorerEntryData | null> {
    this.asked.push(openedOn ? `graph_branch ${nodeId} on ${openedOn}` : `graph_branch ${nodeId}`);
    const answer = this.branches[nodeId];
    if (answer instanceof Error) throw answer;
    return answer === undefined ? null : answer;
  }

  async graphViolationTotals(nodeIds: string[]): Promise<Record<string, number> | null> {
    this.asked.push(`graph_violation_totals ${nodeIds.length}`);
    return {};
  }

  // The open nodes of each page the session keeps, by practice and path, answered to a page that asks its own.
  openPlaces: Record<string, { practice: string; path: string }[]> = {};
  // The id of each node the graph holds at those places, answered with them as the session answers them now; a cdd
  // server older than that answers the places alone, as a page given none is.
  openIds: Record<string, string[]> | null = null;

  async graphNodesShown(page: string, opened: string[], closed: string[]): Promise<unknown> {
    this.asked.push(`graph_nodes_shown ${page} opened [${opened.join(', ')}] closed [${closed.join(', ')}]`);
    const places = this.openPlaces[page] ?? [];
    return this.openIds ? { open_nodes: places, open_node_ids: this.openIds[page] ?? [] } : { page, open_nodes: places, position: 0 };
  }
}

// Fake reads whose read of the trees is held until answered, so a change while it is out can be made.
export class HeldReads extends FakeReads {
  readonly out: (() => void)[] = [];

  async graphTrees(): Promise<unknown> {
    this.asked.push('graph_trees');
    await new Promise<void>((answer) => this.out.push(answer));
    return { trees: ROOTS };
  }
}

// Fake reads whose read of a branch is held until answered, and answered with what branches held when it was asked, as
// the server reads the graph as it stands when the call reaches it.
export class HeldBranchReads extends FakeReads {
  readonly out: (() => void)[] = [];

  async graphBranch(nodeId: string): Promise<ExplorerEntryData | null> {
    this.asked.push(`graph_branch ${nodeId}`);
    const answer = this.branches[nodeId];
    await new Promise<void>((answered) => this.out.push(answered));
    if (answer instanceof Error) throw answer;
    return answer === undefined ? null : answer;
  }

  answerAll(): void {
    for (const answer of this.out.splice(0)) answer();
  }
}

export const settled =() => new Promise((resolve) => setTimeout(resolve, 0));

// A tree that reads what a pane joined wants (want), never read yet, counting how many times it read whole; the pane
// shows while shownPane says so, and counts what counted says.
export function treeWanting(reads: FakeReads, want: { current: TreeReadWith | null }, counted = { current: '' }) {
  let shown = ExplorerTrees.NONE;
  const whole = { count: 0 };
  const shownPane = { current: true };
  const drawn = new DrawnEdits<ExplorerTrees>(ExplorerTrees.NONE, (trees) => void (shown = trees), carryFirstIds);
  const tree = new NodeTree<ChangedNodeData>(drawn, () => shown, () => reads, () => undefined, 'the tree');
  tree.joinedBy({ wanted: () => want.current, isShown: () => shownPane.current, counted: () => counted.current, readsWhole: async (reading) => { whole.count += 1; await reading; } });
  return { tree, whole, shownPane };
}

export const STORIES = { filter: { types: ['Story'], stages: ['scenarios'] }, paths: ['story-map.md'] };
