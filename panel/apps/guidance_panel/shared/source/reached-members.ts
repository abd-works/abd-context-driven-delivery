import type { NodeSourceData, ReachedOnData } from '../../../../../harness/graph/web/generated/graph';

import type { CalloutsWithin, SourceCallout } from './source-callouts';

// The owner the graph gives a module's own function (Clean Engineering's MODULE_FUNCTION_HOLDER), which no class is.
const MODULE_OWNER = '_module';
// The kind of edge a call follows; a class is reached by a dependsOn edge.
const INVOKES = 'invokes';

// The classes and members of the graph a source view was sent (NodeSourceData.members), each with what its own lines open
// in place as the graph answered it (reaches: each invokes and dependsOn edge on the line it keeps, in line order, a class once,
// never a node on its own lines). A reach opens the member it names, drawn as the graph sent it; what is open around it
// (stack) never opens again inside it, and a reach of a node the view was not sent opens nothing.
export class ReachedMembers {
  private readonly sources = new Map<string, NodeSourceData>();

  constructor(sources: NodeSourceData[]) {
    for (const source of sources) if (!this.sources.has(source.node.node_id)) this.sources.set(source.node.node_id, source);
  }

  // The callouts of reaches, each the member it reaches, under the line the graph reaches it on.
  calloutsOf(reaches: ReachedOnData[], stack: string[] = []): SourceCallout[] {
    return reaches.flatMap((reach) => {
      const reached = this.sources.get(reach.edge.child);
      return reached && !stack.includes(reach.edge.child) ? [calloutOf(reached, reach)] : [];
    });
  }

  // The callouts inside an open callout: what the lines of the member it shows open; none for a section a link opens,
  // whose own file holds its callouts, or for a missing one.
  readonly within: CalloutsWithin = (callout, stack) => {
    if (callout.kind === 'section' || callout.kind === 'missing') return [];
    return this.calloutsOf(this.sources.get(callout.id)?.reaches ?? [], stack);
  };
}

function calloutOf(reached: NodeSourceData, reach: ReachedOnData): SourceCallout {
  const { node, owner, text } = reached;
  const startLine = node.source?.start_line || 1;
  const endLine = node.source?.end_line || startLine + text.split('\n').length - 1;
  const title = owner && owner !== MODULE_OWNER ? `${owner}.${node.name}` : node.name;
  return { id: node.node_id, kind: reach.edge.kind === INVOKES ? 'call' : 'class', line: reach.line, title, path: node.source?.file ?? '', startLine, endLine, text };
}
