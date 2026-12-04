import type { ExplorerEntryData, GraphRuleData, GraphRulesCollectionData, NodeData } from '@cdd/harness/graph/graph';

// One item of the explorer tree as Python sends it: a node's entry, the rules collection under it, or one rule.
export type TreeItem = ExplorerEntryData | GraphRulesCollectionData | GraphRuleData;

// Whether item is one rule, which carries its status.
export function isRule(item: TreeItem): item is GraphRuleData {
  return 'status' in item;
}

// The node item shows: an entry's node, as the graph holds it; a rules collection or a rule, which are no nodes of the
// graph, name themselves.
export function nodeOf(item: TreeItem): Pick<NodeData, 'node_id' | 'name' | 'type'> {
  return 'node' in item ? item.node : item;
}

// What a person reads item's type as: the label Python sends with an entry's node, else Rules for a rules collection
// and Rule for one rule, which are no nodes of the graph.
export function typeLabelOf(item: TreeItem): string {
  if ('node' in item) return item.node.type_label;
  return isRule(item) ? 'Rule' : 'Rules';
}

// How many entries below item its answer left out; a rules collection and a rule leave none out.
export function leftOutOf(item: TreeItem): number {
  return 'children_left_out' in item ? item.children_left_out : 0;
}

// What a row shows for item: the label Python gave an entry, which tells it apart from the entries beside it, else the
// name of a rules collection or a rule, which carry none.
export function labelOf(item: TreeItem): string {
  return 'label' in item ? item.label : item.name;
}

// The practice trees the explorer shows, as Python answered them, with each branch read later in the place of the entry
// that left it out. It answers what the page asks of the trees: the rules a node runs, whether an entry breaks one.
export class ExplorerTrees {
  static readonly NONE = new ExplorerTrees([]);

  constructor(readonly entries: ExplorerEntryData[]) {}

  // These trees with branch in place of the closed entry it opens: the one that left its children out, its home place.
  withBranch(branch: ExplorerEntryData): ExplorerTrees {
    return new ExplorerTrees(this.entries.map((entry) => opening(entry, branch) as ExplorerEntryData));
  }

  // The rules the node nodeId runs, as the rules collection under it holds them; none for a node the trees do not hold.
  rulesOf(nodeId: string): GraphRuleData[] {
    const node = found(this.entries, nodeId);
    const holder: TreeItem | undefined = node?.children.find((child) => nodeOf(child).type === 'rules');
    return holder ? (holder.children as TreeItem[]).filter(isRule) : [];
  }

  // Whether a rule the entry runs is broken: its rules collection holds a rule that is violating.
  isViolating(entry: TreeItem): boolean {
    return this.holdsRuleWith(entry, 'violating');
  }

  // Whether a rule that requires a judge listed the entry as a candidate: a place for a judge or a person to read,
  // which nothing has decided is wrong, so the tree marks it apart from an entry that breaks a rule.
  hasCandidate(entry: TreeItem): boolean {
    return this.holdsRuleWith(entry, 'candidate');
  }

  private holdsRuleWith(entry: TreeItem, status: string): boolean {
    return entry.children.some((child) => nodeOf(child).name === 'rules' && child.children.some((hit) => isRule(hit) && hit.status === status));
  }
}

function opening(entry: TreeItem, branch: ExplorerEntryData): TreeItem {
  if (nodeOf(entry).node_id === branch.node.node_id && leftOutOf(entry) > 0) return branch;
  if (isRule(entry) || !('children_left_out' in entry)) return entry;
  return { ...entry, children: entry.children.map((child) => opening(child, branch) as ExplorerEntryData | GraphRulesCollectionData) };
}

function found(items: TreeItem[], nodeId: string): TreeItem | null {
  for (const item of items) {
    if (nodeOf(item).node_id === nodeId) return item;
    const below = found(item.children, nodeId);
    if (below) return below;
  }
  return null;
}
