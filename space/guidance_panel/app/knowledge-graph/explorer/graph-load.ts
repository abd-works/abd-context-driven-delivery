import { useEffect, useRef, useState, type MutableRefObject } from 'react';
import type { Held } from './held';
import type { FilterSelection } from '../../shared/filter/filter-selection';
import type { ExplorerFilter } from './explorer-filter';
import type { Overlays } from './overlays';
import { normalizeInventoryBundle } from './inventory-bundle';
import { reasonOf } from '@cdd/cdd-page-failures';
import { api, failures, graphs } from '../graph/graph-page';
import type { LoadStatus } from './load-status';

interface GraphLoadState {
  status: LoadStatus;
  practices: Held<string[]>;
  // The newest load, so a load overtaken by a later one shows nothing.
  generation: MutableRefObject<number>;
}

// Each load of the pane's graph: the graph of the session open in the page, on the roots its practices name, holding
// only the practices it works on.
export class GraphLoad {
  constructor(
    private readonly state: GraphLoadState,
    private readonly filter: ExplorerFilter,
    private readonly overlays: Overlays,
  ) {}

  get practices(): string[] {
    return this.state.practices[0];
  }

  async load(): Promise<void> {
    const status = this.state.status;
    const generation = ++this.state.generation.current;
    status.begin();
    status.clearLog();
    try {
      this.state.practices[1]((await graphs.practiceNames()) ?? []);
      const loaded = await graphs.loadPracticeRoots();
      if (generation !== this.state.generation.current) return;
      status.say(loaded?.message ?? '');
      await this.showLoaded(generation);
    } catch (cause) {
      this.failed(cause, generation);
    } finally {
      if (generation === this.state.generation.current) status.end();
    }
  }

  private failed(cause: unknown, generation: number): void {
    if (generation !== this.state.generation.current) {
      failures.fail(reasonOf(cause), `Loading the graph of ${api.project}, a load the page has since started again`);
      return;
    }
    this.state.status.failed(cause, `Loading the graph of ${api.project}`);
  }

  // Show the graph a load read, with the overlays it applied, unless a later load started since.
  private async showLoaded(generation: number): Promise<void> {
    const bundle = normalizeInventoryBundle(await graphs.inventory());
    if (generation !== this.state.generation.current) {
      return;
    }
    const next: FilterSelection = this.filter.selection;
    const synced = { ...next, overlays: bundle.overlays?.length ? bundle.overlays : next.overlays };
    this.overlays.offer(bundle.available_overlays ?? []);
    await this.filter.offerChoices(synced);
    await this.filter.show(synced);
    this.state.status.clearLog();
  }
}

// practicesOn names the practices the guidance panel has on, null until it has read them: the graph holds those only, so it loads
// again when they change. The panel reads them while the first load runs, and that load already holds them.
export function useGraphLoad(filter: ExplorerFilter, overlays: Overlays, status: LoadStatus, practicesOn: string | null): GraphLoad {
  const loader = new GraphLoad({ status, practices: useState<string[]>([]), generation: useRef(0) }, filter, overlays);
  const loadedFor = useRef<string | null | undefined>(undefined);
  // The pane loads its graph once as it is made: React.StrictMode runs this effect twice on the same component.
  useEffect(() => {
    if (loadedFor.current === practicesOn) return;
    const isLoadedAlready = loadedFor.current === null;
    loadedFor.current = practicesOn;
    if (!isLoadedAlready) void loader.load();
  }, [practicesOn]);
  useReread(loader, status);
  return loader;
}

// The session's files can change while the page is open, so the pane reads its graph again whenever the person comes
// back to it; nothing is pushed to it.
function useReread(loader: GraphLoad, status: LoadStatus): void {
  useEffect(() => {
    const reread = () => {
      if (!status.loadingNow) void loader.load();
    };
    window.addEventListener('focus', reread);
    return () => window.removeEventListener('focus', reread);
  }, []);
}
