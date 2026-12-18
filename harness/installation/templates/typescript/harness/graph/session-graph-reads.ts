// What a page reads of the session's knowledge graph beside its trees: the lines of a node in the files a page shows,
// the members the lines of a file reach, which its calls open from, the nodes a file holds, which a pane following
// another marks, the filter the session narrows its graph to, and the fix Python writes for the rules a view shows
// broken. Written once here, so no app reads the session's graph itself, and each read that answers no list is told the
// same way everywhere. The session's generated client is handed in as it is; the base names nothing of space,
// so what each read answers is a type parameter.

// The reads of the session's graph, as its generated client makes them.
export interface SessionGraphRead<Range, Member, Place> {
  graphSource(nodeId: string): Promise<Member | null>;
  graphNodeRanges(nodeId: string, paths: string[]): Promise<Range[] | null>;
  graphMembers(file?: string): Promise<Member[] | null>;
  fileNodes(path: string): Promise<Place[] | null>;
  graphFilter(): Promise<GraphFilter | null>;
  graphFixPrompt(paths: string[], nodeFilter?: Record<string, unknown> | null, rule?: string, nodeId?: string): Promise<string | null>;
}

// The trees a fix is written for are those read with no node filter, as a view reads them for its files.
const NO_NODE_FILTER: Record<string, unknown> = {};

// A fold-out a file view shows: the node it shows, or a section a markdown link opens, which is no node, with the lines
// of the file it names.
export type FoldOutPlace = { kind: string; id: string; path: string; startLine: number; endLine: number; text: string };

// What the session narrows its graph to, by practice, type and path, as its filter answers it.
export type GraphFilter = Record<string, string[]>;

// What a cdd answer that is no result says: its own text, the error it names, or the whole answer as JSON.
function answerSaid(answer: unknown): string {
  if (typeof answer === 'string') return answer;
  const error = (answer as { error?: unknown } | null)?.error;
  return error !== undefined ? String(error) : JSON.stringify(answer);
}

// The list a read answered: none is an empty list, and anything else, such as the text or error a server lane answers
// for a call it cannot run, fails naming what was read, so the page shows it rather than drawing it as a list.
function listOf<Item>(read: string, answer: unknown): Item[] {
  if (answer === null || answer === undefined) return [];
  if (Array.isArray(answer)) return answer as Item[];
  throw new Error(`${read} did not read: ${answerSaid(answer)}`);
}

export class SessionGraphReads<Range, Member, Place> {
  // session is the page's session now, read at each call, since a page can be moved to another.
  constructor(private readonly session: () => SessionGraphRead<Range, Member, Place>) {}

  // The source of the node nodeId, each file it is written in named from the project as the page lists it; none for a
  // node the graph does not hold.
  sourceOf(nodeId: string): Promise<Member | null> {
    return this.session().graphSource(nodeId);
  }

  // The lines of the node nodeId in each of paths that holds it; none while no path is shown.
  async rangesOf(nodeId: string, paths: string[]): Promise<Range[]> {
    if (!paths.length) return [];
    return listOf<Range>(`The lines of ${nodeId}`, await this.session().graphNodeRanges(nodeId, paths));
  }

  // The lines Go to file on a fold-out opens: those of the node it shows in each of paths that holds it, as selecting it at
  // its home in the tree opens it; a section a markdown link opens, which is no node, at the lines it names, read from
  // nothing.
  async linesOf(foldOut: FoldOutPlace, paths: string[]): Promise<Range[]> {
    if (foldOut.kind !== 'section') return this.rangesOf(foldOut.id, paths);
    return [{ path: foldOut.path, start_line: foldOut.startLine, end_line: foldOut.endLine, content: foldOut.text, anchor: '' } as unknown as Range];
  }

  // The classes, operations and properties the lines of the file at path reach.
  async membersOf(path: string): Promise<Member[]> {
    return listOf<Member>(`What the calls in ${path} open`, await this.session().graphMembers(path));
  }

  // The nodes the file at path holds, each at its place.
  async nodesIn(path: string): Promise<Place[]> {
    return listOf<Place>(`The nodes of ${path}`, await this.session().fileNodes(path));
  }

  // The filter the session narrows its graph to now; none while it narrows it to nothing.
  filter(): Promise<GraphFilter | null> {
    return this.session().graphFilter();
  }

  // The fix Python writes for the broken rule on the node nodeId, as the trees read for paths show them; every broken
  // rule shown when neither is named. None when the files show no such rule broken.
  fixPrompt(paths: string[], rule = '', nodeId = ''): Promise<string | null> {
    return this.session().graphFixPrompt(paths, NO_NODE_FILTER, rule, nodeId);
  }
}
