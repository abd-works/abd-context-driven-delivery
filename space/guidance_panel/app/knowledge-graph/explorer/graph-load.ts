import { useEffect, useRef, type MutableRefObject } from 'react';
import type { ExplorerFilter } from './explorer-filter';
import { reasonOf } from '@cdd/cdd-page-failures';
import { api, failures } from '../graph/graph-page';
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

// loadedFor names the practices and the patterns the guidance panel has on, null until it has read them: the graph holds
// those only, so it loads once they are read and again when they change, but for practices turned off, or turned on
// again while the trees still hold them, which the tree hides and shows in the page with no read (card 23e0d20ab2a5).
export function useGraphLoad(filter: ExplorerFilter, status: LoadStatus, loadedFor: { practices: string[]; patterns: string } | null): GraphLoad {
  const loader = new GraphLoad(useRef(0), status, filter);
  const last = useRef<string | null>(null);
  const lastPatterns = useRef<string | null>(null);
  const key = loadedFor === null ? null : `${loadedFor.practices.join(',')};${loadedFor.patterns}`;
  // React.StrictMode runs this effect twice on the same component, and the graph loads once.
  useEffect(() => {
    if (loadedFor === null || last.current === key) return;
    const isShownInPage = lastPatterns.current === loadedFor.patterns && filter.holdsPractices(loadedFor.practices);
    last.current = key;
    lastPatterns.current = loadedFor.patterns;
    if (!isShownInPage) void loader.load();
  }, [key]);
  // The session's files can change while the page is open, so the pane reads its graph again whenever the person comes
  // back to it; nothing is pushed to it.
  useEffect(() => {
    const reread = () => {
      if (last.current !== null && !status.loadingNow) void loader.load();
    };
    window.addEventListener('focus', reread);
    return () => window.removeEventListener('focus', reread);
  }, []);
  return loader;
}
