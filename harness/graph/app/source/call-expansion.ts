import type { NodeSourceData } from "@cdd/harness/graph/graph";

import type { SourceCallout } from "./source-callouts";

// The marker the graph puts after a line for each call on it, `/* call:isinstance */`, which is no code and never shows.
const CALL_MARKER = /[ \t]*\/\* call:[^*]*\*\//g;

// A stretch of a file a source view shows: the file, the line of the file its text starts on, and the text.
export type SourceSpan = { file: string; startLine: number; text: string };

type Body = { id: string; label: string; text: string; file: string; start: number; end: number };

// What a source reaches on one line of its file, as the graph's edge to it keeps the line (NodeSourceData.reaches).
type Reach = { file: string; line: number; id: string; kind: SourceCallout["kind"] };

// The members of a graph a source view opens calls and classes from, each a node the graph holds with its text
// (NodeSourceData), and what each reaches on the lines of its file: the members a member calls (its invokes edges) and
// the classes a class reaches (its dependsOn edges), each on the line the edge keeps. The graph decides every call and
// class a line opens; a name the code writes that the graph joined to nothing opens nothing.
export class CallCatalog {
  private readonly bodies = new Map<string, Body>();
  private readonly reaches: Reach[] = [];

  constructor(sources: NodeSourceData[]) {
    for (const source of sources) this.hold(source);
  }

  // The callouts of each line of span, in line order: each call, then each class, a class once per span. stack holds
  // the members already open around it, which never open again inside, and no line opens a class or member whose own
  // lines of the file hold it: a definition never opens itself.
  calloutsIn(span: SourceSpan, stack: string[] = []): SourceCallout[] {
    const end = span.startLine + span.text.split("\n").length - 1;
    const seen = new Set<string>(stack);
    const found: SourceCallout[] = [];
    for (const reach of this.reachedWithin(span.file, span.startLine, end)) {
      const body = this.bodies.get(reach.id);
      const key = reach.kind === "class" ? reach.id : `${reach.line}:${reach.id}`;
      if (!body || seen.has(key) || stack.includes(reach.id) || holds(body, { file: span.file, line: reach.line })) continue;
      seen.add(key);
      found.push(calloutOf(body, reach.line, reach.kind));
    }
    return found;
  }

  // What the sources reach on the lines from start to end of file, by line, each line's calls before its classes.
  private reachedWithin(file: string, start: number, end: number): Reach[] {
    const within = this.reaches.filter((reach) => sameFile(reach.file, file) && start <= reach.line && reach.line <= end);
    return within.sort((one, other) => one.line - other.line || kindOrder(one) - kindOrder(other));
  }

  private hold(source: NodeSourceData): void {
    const file = source.node.source?.file ?? "";
    for (const reach of source.reaches ?? []) this.reaches.push({ file, line: reach.line, id: reach.node_id, kind: reach.kind });
    if (source.text && !this.bodies.has(source.node.node_id)) this.bodies.set(source.node.node_id, bodyOf(source));
  }
}

// A call opens before a class on the same line.
function kindOrder(reach: Reach): number {
  return reach.kind === "call" ? 0 : 1;
}

// The text without the marker the graph puts after a line for each call on it, which is no code.
export function withoutCallMarkers(text: string): string {
  return text.replace(CALL_MARKER, "");
}

function bodyOf(source: NodeSourceData): Body {
  const text = withoutCallMarkers(source.text);
  const { node } = source;
  const start = node.source?.start_line || 1;
  const label = source.owner && source.owner !== MODULE_OWNER ? `${source.owner}.${node.name}` : node.name;
  return { id: node.node_id, label, text, file: node.source?.file ?? "", start, end: node.source?.end_line || start + text.split("\n").length - 1 };
}

// The owner the graph gives a module's own function (Clean Engineering's MODULE_FUNCTION_HOLDER), which no class is.
const MODULE_OWNER = "_module";

// A line of a file, from 1, which a callout is found on.
type FileLine = { file: string; line: number };

// Whether body's own lines of its file hold the line at: its definition, and every line inside it.
function holds(body: Body, at: FileLine): boolean {
  return sameFile(body.file, at.file) && body.start <= at.line && at.line <= body.end;
}

// Whether two names of a file name the same file: one may be named from the project and the other from its practice's
// root below it, as harness/diagnostics/app.py and diagnostics/app.py are.
function sameFile(one: string, other: string): boolean {
  if (!one || !other) return false;
  const [shorter, longer] = one.length <= other.length ? [one, other] : [other, one];
  return longer === shorter || longer.endsWith(`/${shorter}`);
}

function calloutOf(body: Body, line: number, kind: SourceCallout["kind"]): SourceCallout {
  return { id: body.id, kind, line, title: body.label, path: body.file, startLine: body.start, endLine: body.end, text: body.text };
}
