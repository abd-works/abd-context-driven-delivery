import { useEffect, useRef, useState, type MutableRefObject } from 'react';
import type { Held } from './held';
import { reasonOf } from '@cdd/cdd-page-failures';
import { failures, graphs } from '../graph/graph-page';
import { ExplorerTrees } from '../../shared/graph/explorer-trees';
import type { LoadStatus } from './load-status';

// What the guidance panel's selection narrows every view of the graph to (session.graph_filter); null when no
// node is in it.
type PanelFilter = Record<string, string[]> | null;

interface ExplorerFilterState {
  trees: Held<ExplorerTrees>;
  // The filter the trees on the page were read with, which a branch opened later is read with too; null with no trees.
  shown: MutableRefObject<Record<string, unknown> | null>;
  // The panel's filter as one text.
  panelFilter: MutableRefObject<string>;
  // Whether a load has read the trees yet, so a filter the panel answers after it is read on its own.
  hasRead: MutableRefObject<boolean>;
  status: LoadStatus;
}

// The trees the pane keeps and the filter they are read with: what the guidance panel has chosen, its only filter (the
// person, 2026-12-15: "you can kill this we dont need connectors any more").
export class ExplorerFilter {
  constructor(private readonly state: ExplorerFilterState) {}

  get trees(): ExplorerTrees {
    return this.state.trees[0];
  }

  // Whether no node is in what the guidance panel has chosen.
  get isNothingChosen(): boolean {
    return this.state.panelFilter.current === 'null';
  }

  // Reads the trees the filter keeps, again when it changed while they were read.
  async show(): Promise<void> {
    this.state.hasRead.current = true;
    for (;;) {
      const asked = this.state.panelFilter.current;
      const wanted = JSON.parse(asked) as PanelFilter;
      const trees = wanted ? ((await graphs.explorerTrees(wanted)) ?? []) : [];
      if (asked !== this.state.panelFilter.current) continue;
      this.state.shown.current = wanted;
      return this.state.trees[1](new ExplorerTrees(trees));
    }
  }

  // Whether the trees were read for a load: until then the load reads them with the newest filter.
  get hasRead(): boolean {
    return this.state.hasRead.current;
  }

  // Reads the trees again for a change of the filter or of the graph; a failure is shown in the pane.
  async showAgain(): Promise<void> {
    try {
      await this.show();
    } catch (cause) {
      this.state.status.failed(cause, 'Reading the trees of the Knowledge Graph app');
    }
  }

  // The entries a closed entry left out, read with the filter the trees were read with, put in its place. An answer for
  // trees read with another filter since is dropped: the tree asks again for each open entry of the new ones.
  async openBranch(nodeId: string): Promise<void> {
    try {
      const { current } = this.state.shown;
      const branch = current && (await graphs.explorerBranch(nodeId, current));
      if (branch && current === this.state.shown.current) this.state.trees[1]((trees) => trees.withBranch(branch));
    } catch (cause) {
      failures.fail(reasonOf(cause), `Opening ${nodeId} in the Graph app's tree`);
    }
  }
}

// panelFilter is the panel's filter as one text, null until the panel has read it: the trees are read again when it
// changes, the first answer too when a load read them before it came, and a load under way or still to start reads
// them with it.
export function useExplorerFilter(status: LoadStatus, panelFilter: string | null): ExplorerFilter {
  const latest = useRef('null');
  const readFor = useRef(panelFilter);
  latest.current = panelFilter ?? 'null';
  const filter = new ExplorerFilter({
    trees: useState<ExplorerTrees>(ExplorerTrees.NONE),
    shown: useRef<Record<string, unknown> | null>(null),
    panelFilter: latest,
    hasRead: useRef(false),
    status,
  });
  useEffect(() => {
    if (readFor.current === panelFilter) return;
    readFor.current = panelFilter;
    if (filter.hasRead && !status.loadingNow) void filter.showAgain();
  }, [panelFilter]);
  return filter;
}
