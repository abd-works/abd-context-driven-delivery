import { useRef, type MutableRefObject } from 'react';
import type { ExplorerFilter } from './explorer-filter';
import { reasonOf } from '@cdd/cdd-page-failures';
import { api } from '../graph/graph-page';
import { failures } from '@guidance-panel/shared/page-failures';
import type { LoadStatus } from './load-status';

// Each load of the pane's graph: the trees of the session open in the page, for the files the page lists, holding only
// the practices it works on and the patterns laid over them. The session makes its graph current as it answers, so a
// load is one read of the trees.
export class GraphLoad {
  constructor(
    // The newest load, so a load overtaken by a later one shows nothing.
    private readonly generation: MutableRefObject<number>,
    private readonly status: LoadStatus,
    private readonly filter: ExplorerFilter,
  ) {}

  async load(): Promise<void> {
    const { status } = this;
    const generation = ++this.generation.current;
    status.begin(this.filter.readingLabel);
    status.clearLog();
    try {
      const said = await this.filter.show();
      if (generation !== this.generation.current) return;
      status.say(said);
      status.clearLog();
    } catch (cause) {
      this.failed(cause, generation);
    } finally {
      // Each load ends the read it began, an overtaken one too, so the pane shows it reads until the newest ends.
      status.end();
    }
  }

  private failed(cause: unknown, generation: number): void {
    if (generation !== this.generation.current) {
      failures.fail(reasonOf(cause), `Loading the graph of ${api.project}, a load the page has since started again`);
      return;
    }
    this.status.failed(cause, `Loading the graph of ${api.project}`);
  }
}

// The pane's Force reload: the trees read whole again when the person asks. When else they are read, on opening and
// for a change of the guidance panel's practices, patterns or filter, the base decides (NodeTree.wantChecked); an edit
// moves the change log, which the tree follows entry by entry (GraphChangesFollowed); a return to the window reads
// nothing (card e7d15976627e).
export function useGraphLoad(filter: ExplorerFilter, status: LoadStatus): GraphLoad {
  return new GraphLoad(useRef(0), status, filter);
}
