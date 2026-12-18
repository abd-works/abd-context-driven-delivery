// Where the session's nodes are, as every page reads it: the lines of a node in the files a page shows, the members the
// lines of a file reach, which its calls open from, and the nodes a file holds, which a pane following another marks.
// Written once here, so no app reads a node's place from the session itself, and each read that answers no list is
// told the same way everywhere. The session's generated client is handed in as it is; the base names nothing of space,
// so what each read answers is a type parameter.

// The reads of the session's graph their sources are read with, as its generated client makes them.
export interface NodeSourcesRead<Range, Member, Place> {
  graphNodeRanges(nodeId: string, paths: string[]): Promise<Range[] | null>;
  graphMembers(file?: string): Promise<Member[] | null>;
  fileNodes(path: string): Promise<Place[] | null>;
}

// What an answer that is no list says: its own text, the error it names, or the whole answer as JSON.
function saidBy(answer: unknown): string {
  if (typeof answer === 'string') return answer;
  const error = (answer as { error?: unknown } | null)?.error;
  return error !== undefined ? String(error) : JSON.stringify(answer);
}

// The list a read answered: none is an empty list, and anything else, such as the text or error a server lane answers
// for a call it cannot run, fails naming what was read, so the page shows it rather than drawing it as a list.
function listOf<Item>(read: string, answer: unknown): Item[] {
  if (answer === null || answer === undefined) return [];
  if (Array.isArray(answer)) return answer as Item[];
  throw new Error(`${read} did not read: ${saidBy(answer)}`);
}

export class NodeSources<Range, Member, Place> {
  // session is the page's session now, read at each call, since a page can be moved to another.
  constructor(private readonly session: () => NodeSourcesRead<Range, Member, Place>) {}

  // The lines of the node nodeId in each of paths that holds it; none while no path is shown.
  async rangesOf(nodeId: string, paths: string[]): Promise<Range[]> {
    if (!paths.length) return [];
    return listOf<Range>(`The lines of ${nodeId}`, await this.session().graphNodeRanges(nodeId, paths));
  }

  // The classes, operations and properties the lines of the file at path reach.
  async membersOf(path: string): Promise<Member[]> {
    return listOf<Member>(`What the calls in ${path} open`, await this.session().graphMembers(path));
  }

  // The nodes the file at path holds, each at its place.
  async nodesIn(path: string): Promise<Place[]> {
    return listOf<Place>(`The nodes of ${path}`, await this.session().fileNodes(path));
  }
}
