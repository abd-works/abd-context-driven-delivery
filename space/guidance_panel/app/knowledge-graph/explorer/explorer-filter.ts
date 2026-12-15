import { useEffect, useRef, useState, type MutableRefObject } from 'react';
import type { Held } from './held';
import type { FilterChoicesData } from '@cdd/harness/graph/graph';
import { NO_CHOICES, NO_FILTER, chosen, narrowedTo, nodeFilter, type FilterSelection } from '../../shared/filter/filter-selection';
import { reasonOf } from '@cdd/cdd-page-failures';
import { failures, graphs } from '../graph/graph-page';
import { ExplorerTrees } from '../../shared/graph/explorer-trees';
import type { LoadStatus } from './load-status';


interface ExplorerFilterState {
  selection: Held<FilterSelection>;
  trees: Held<ExplorerTrees>;
  choices: Held<FilterChoicesData>;
  // The filter the trees on the page were read with, which a branch opened later is read with too.
  shown: MutableRefObject<Record<string, unknown>>;
  // What the guidance panel's selection narrows the trees to, as one text.
  narrowedTo: MutableRefObject<string>;
  status: LoadStatus;
}

// What the explorer's filter chooses and the trees it keeps. Python's Filter works out what the filter offers and which
// nodes it keeps; the page shows what it answers.
export class ExplorerFilter {
  constructor(private readonly state: ExplorerFilterState) {}

  get selection(): FilterSelection {
    return this.state.selection[0];
  }

  get trees(): ExplorerTrees {
    return this.state.trees[0];
  }

  // The node types, relationships, and rules the filter offers for the selection.
  get offered(): FilterChoicesData {
    return this.state.choices[0];
  }

  // The node types the practices hold, and the relationships and rules of the node types chosen. practicesBefore names
  // the practices chosen before a change of practice.
  async offerChoices(next: FilterSelection, practicesBefore?: string[]): Promise<FilterChoicesData> {
    const choices = (await graphs.filterChoices(next.practices, next.node_types, practicesBefore)) ?? NO_CHOICES;
    this.state.choices[1](choices);
    return choices;
  }

  // The nodes the selection matches, with the way to each, in every practice it names.
  async show(resolved: FilterSelection): Promise<void> {
    this.state.selection[1](resolved);
    for (;;) {
      const shown = this.state.narrowedTo.current;
      const wanted = narrowedTo(JSON.parse(shown) as Record<string, string[]>, nodeFilter(resolved));
      const trees = wanted ? ((await graphs.explorerTrees(wanted)) ?? []) : [];
      // A press in the panel while the trees were read asks for other trees.
      if (shown !== this.state.narrowedTo.current) continue;
      this.state.shown.current = wanted ?? {};
      return this.state.trees[1](new ExplorerTrees(trees));
    }
  }

  // The entries a closed entry left out, read with the filter the trees were read with, put in its place.
  async openBranch(nodeId: string): Promise<void> {
    try {
      const branch = await graphs.explorerBranch(nodeId, this.state.shown.current);
      if (branch) this.state.trees[1]((current) => current.withBranch(branch));
    } catch (cause) {
      failures.fail(reasonOf(cause), `Opening ${nodeId} in the Graph app's tree`);
    }
  }

  // A person's change of the filter: a change of practice or node type asks Python's Filter what the new choice offers
  // first.
  async apply(next: FilterSelection): Promise<void> {
    try {
      await this.show(await this.resolved(next));
    } catch (cause) {
      this.state.status.failed(cause, 'Changing the filter in the Graph app');
    }
  }

  private async resolved(next: FilterSelection): Promise<FilterSelection> {
    const current = this.selection;
    if (joined(next.practices) !== joined(current.practices)) return chosen(next, await this.offerChoices(next, current.practices));
    if (joined(next.node_types) !== joined(current.node_types)) return chosen(next, await this.offerChoices(next));
    return next;
  }
}

// shown is what the guidance panel's selection narrows the graph to, as one text, null until the panel has read it: the
// trees are read again when it changes, and the load under way reads them with it.
export function useExplorerFilter(status: LoadStatus, shown: string | null): ExplorerFilter {
  const narrowing = useRef('{}');
  narrowing.current = shown ?? '{}';
  const filter = new ExplorerFilter({
    selection: useState<FilterSelection>(NO_FILTER),
    trees: useState<ExplorerTrees>(ExplorerTrees.NONE),
    choices: useState<FilterChoicesData>(NO_CHOICES),
    shown: useRef<Record<string, unknown>>({}),
    narrowedTo: narrowing,
    status,
  });
  const readFor = useRef(narrowing.current);
  useEffect(() => {
    if (readFor.current === narrowing.current) return;
    readFor.current = narrowing.current;
    if (!status.loadingNow) void filter.apply(filter.selection);
  }, [shown]);
  return filter;
}

function joined(values: string[]): string {
  return values.join('\n');
}
