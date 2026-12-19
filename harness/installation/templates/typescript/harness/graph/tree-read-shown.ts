// What a pane shows of its whole reads of the trees, and what it wants them read with, the same for every pane that
// draws them (the Knowledge Graph's tree, the File Explorer's graph list): what each read said, the pane's reading status
// while it is out, and the count that drops a read a later one overtook. Written once here, so no pane words a read or
// counts its reads itself.
import type { TreeReadSaid, TreeReadWith } from './tree-reading';

// How a pane shows its reads: one begun, with what it shows while it is out; what it said once it landed; its failure,
// overtaken when a later read began after it; and its end. Each read begun ends, an overtaken one too, so a pane that
// counts its reads shows it reads until the newest ends.
export interface TreeReadStatus {
  begin(label: string): void;
  say(said: string): void;
  failed(cause: unknown, isOvertaken: boolean): void;
  end(): void;
}

// What the reads are of: whether the guidance panel has chosen any node, so a read that answers none says the choice
// holds nothing.
export type TreeReadsOf = { isChosen: boolean };

// The whole reads of a pane's trees as it shows them.
export class TreeReadsShown {
  // The newest read begun, so a read overtaken by a later one says nothing.
  #newest = 0;

  constructor(
    private readonly status: TreeReadStatus,
    private readonly of: () => TreeReadsOf,
  ) {}

  // What the pane shows while a read is out.
  get label(): string {
    return "Reading the session's graph…";
  }

  // What a read said of the session's graph: why it was read whole again, or that it holds no node of the practices on;
  // empty when neither.
  saidOf(said: TreeReadSaid): string {
    if (said.rebuiltBecause) return `The session's graph was read whole again: ${said.rebuiltBecause}`;
    return this.of().isChosen && !said.trees.length ? "The session's graph holds no node of the practices on." : '';
  }

  // A whole read, the base's or the person's (reading), shown as the pane reading until it lands (the person, 2026-12-16:
  // "need some kind of indication when a ui is loading"), then what it said or its failure; a read a later one overtook
  // says nothing, and its failure is told as overtaken.
  async shown(reading: Promise<TreeReadSaid>): Promise<void> {
    const read = ++this.#newest;
    this.status.begin(this.label);
    try {
      const said = await reading;
      if (read === this.#newest) this.status.say(this.saidOf(said));
    } catch (cause) {
      this.status.failed(cause, read !== this.#newest);
    } finally {
      this.status.end();
    }
  }
}

// What the guidance panel has chosen for a pane's trees that a read depends on: the patterns laid over the graph and the
// practices on, each null until the panel has read them, the practices left out by a pane that holds every practice; and
// whether nothing is chosen, when no node is shown and nothing is read. What it chose of stages, formats and files is
// kept to in the page (TreesKept), never read for.
export type TreesChosen = { patterns: string | null; practices?: string[] | null; isNothingChosen?: boolean };

// What the guidance panel has chosen, from the one text it keeps it as (SelectionFollowed.graphFilter), so a pane
// compares the text to tell a change and never reads the filter out of it itself: the filter, null when no node is in
// it, and the node types it shows, none when it names none.
export class PanelFilter {
  constructor(readonly text: string) {}

  get chosen(): Record<string, string[]> | null {
    try {
      return JSON.parse(this.text) as Record<string, string[]> | null;
    } catch (cause) {
      throw new Error(`The guidance panel's filter is no filter: ${this.text} (${cause instanceof Error ? cause.message : String(cause)})`);
    }
  }

  get types(): string[] {
    return this.chosen?.types ?? [];
  }

  get isNothingChosen(): boolean {
    return this.chosen === null;
  }
}

// What the trees are wanted read for: the patterns the session's answer depends on and the practices on, so a change of
// either reads them again; none before the panel has answered its practices and patterns, so nothing is read before it
// does. Nothing chosen keeps the trees as they were read (held), reading none, since no node of them is shown.
export function treesWantedWith({ patterns, practices, isNothingChosen = false }: TreesChosen, held: TreeReadWith | null = null): TreeReadWith | null {
  if (patterns === null || practices === null) return null;
  if (isNothingChosen) return held;
  return practices ? { answeredFor: patterns, practices } : { answeredFor: patterns };
}
