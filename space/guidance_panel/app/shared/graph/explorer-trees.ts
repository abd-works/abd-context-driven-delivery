import type { ExplorerEntryData, NodeData, RuleOnNodeData } from '@cdd/harness/graph/graph';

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
  constructor(
    readonly entries: ExplorerEntryData[],
    readonly firstRead: object = {},
  ) {}

  // These trees with branch in place of the closed entry it opens: the one that left its children out, its home place.
  withBranch(branch: ExplorerEntryData): ExplorerTrees {
    return new ExplorerTrees(this.entries.map((entry) => opening(entry, branch)), this.firstRead);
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

  // Whether a rule the entry runs is broken.
  isViolating(entry: ExplorerEntryData): boolean {
    return entry.rules.some((rule) => rule.status === 'violating');
  }

  // Whether a rule that requires a judge listed the entry as a candidate: a place for a judge or a person to read,
  // which nothing has decided is wrong, so the tree marks it apart from an entry that breaks a rule.
  hasCandidate(entry: ExplorerEntryData): boolean {
    return entry.rules.some((rule) => rule.status === 'candidate');
  }
}

function opening(entry: ExplorerEntryData, branch: ExplorerEntryData): ExplorerEntryData {
  if (entry.node.node_id === branch.node.node_id && entry.children_left_out > 0) return branch;
  return { ...entry, children: entry.children.map((child) => opening(child, branch)) };
}

function found(entries: ExplorerEntryData[], nodeId: string): ExplorerEntryData | null {
  for (const entry of entries) {
    if (entry.node.node_id === nodeId) return entry;
    const below = found(entry.children, nodeId);
    if (below) return below;
  }
  return null;
}
