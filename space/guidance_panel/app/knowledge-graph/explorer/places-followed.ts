import type { ExplorerEntryData } from '@cdd/harness/graph/graph';
import type { AreaNodeData } from '@cdd/space/session/session';

// A node of the graph by its place: the practice it is of and its path, as session.file_nodes names the nodes a file
// holds. The tree is joined to it by that path identity alone, never by a node's name (graph-identity).
export type NodePlace = Pick<AreaNodeData, 'practice' | 'path'>;

const isAt = ({ node }: ExplorerEntryData, place: NodePlace): boolean => node.practice === place.practice && node.path === place.path;

// Whether entry stands above the node at place in its practice's tree: the practice's root, whose entries are read when it
// opens; an entry whose path the place's path goes on from; or an entry of no path of its own, such as the Story Map, while
// an entry read below it is the node or stands above it.
function isAbove(entry: ExplorerEntryData, place: NodePlace): boolean {
  const { node } = entry;
  if (node.practice !== place.practice || isAt(entry, place)) return false;
  if (node.path) return place.path.startsWith(`${node.path}/`);
  if (node.type === 'Practice') return true;
  return entry.children.some((child) => isAt(child, place) || isAbove(child, place));
}

function* walked(entries: ExplorerEntryData[]): Generator<ExplorerEntryData> {
  for (const entry of entries) {
    yield entry;
    yield* walked(entry.children);
  }
}

// The ids of the entries the trees hold at places.
export function idsAt(entries: ExplorerEntryData[], places: NodePlace[]): string[] {
  if (!places.length) return [];
  return [...walked(entries)].filter((entry) => places.some((place) => isAt(entry, place))).map((entry) => entry.node.node_id);
}

// The keys of the entries to open so the nodes at places show: each entry above one of them that the trees hold now. An
// entry opened reads the entries below it, and those above a place are opened in turn once they arrive.
export function keysAbove(entries: ExplorerEntryData[], places: NodePlace[]): string[] {
  if (!places.length) return [];
  return [...walked(entries)].filter((entry) => places.some((place) => isAbove(entry, place))).map((entry) => entry.node.node_id || entry.node.name);
}
