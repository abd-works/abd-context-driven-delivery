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

// What the reads are of: the files the page lists, and whether the guidance panel has chosen any node, so a read that
// answers none says the choice holds nothing.
export type TreeReadsOf = { paths: string[]; isChosen: boolean };

// How many files, in words.
const filesNamed = (count: number): string => `${count} ${count === 1 ? 'file' : 'files'}`;

// The whole reads of a pane's trees as it shows them.
export class TreeReadsShown {
  // The newest read begun, so a read overtaken by a later one says nothing.
  #newest = 0;

  constructor(
    private readonly status: TreeReadStatus,
    private readonly of: () => TreeReadsOf,
  ) {}

  // What the pane shows while a read is out: the session's graph, for the files the page lists.
  get label(): string {
    return `Reading the session's graph for ${filesNamed(this.of().paths.length)}…`;
  }

  // What a read said of the session's graph: why it was read whole again, how many of the files listed it has not read
  // yet, or that it holds no node of what is chosen in them; empty when none of these.
  saidOf(said: TreeReadSaid): string {
    if (said.rebuiltBecause) return `The session's graph was read whole again: ${said.rebuiltBecause}`;
    if (said.filesWaiting) return `${said.filesWaiting} files are not read yet`;
    const { paths, isChosen } = this.of();
    return isChosen && !said.trees.length ? `The session's graph holds no node of the chosen stages, practices and formats in the ${filesNamed(paths.length)} the page lists.` : '';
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

// What the guidance panel and the page have chosen for a pane's trees: the panel's node filter, null when no node is in
// it; the files the page lists; the patterns laid over the graph and the practices on, each null until the panel has read
// them, the practices left out by a pane that holds every practice.
export type TreesChosen = { filter: Record<string, unknown> | null; paths: string[]; patterns: string | null; practices?: string[] | null };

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

  // The practices whose trees a pane draws of practicesOn, those the panel has on: none while nothing is chosen, so
  // the trees read before are kept for when something is chosen again but never drawn beside the word that nothing is.
  practicesShown(practicesOn: string[] | null): string[] | null {
    return this.isNothingChosen ? [] : practicesOn;
  }
}

// What the trees are wanted read with: the filter chosen, for the files listed, with the patterns the session's answer
// depends on and the practices on, so a change of any reads them again; none before the panel has answered its practices
// and patterns, so nothing is read before it does, and none while no file is listed. Nothing chosen keeps the trees as
// they were read (held), reading none.
export function treesWantedWith({ filter, paths, patterns, practices }: TreesChosen, held: TreeReadWith | null): TreeReadWith | null {
  if (!paths.length || patterns === null || practices === null) return null;
  if (!filter) return held;
  return practices ? { filter, paths, answeredFor: patterns, practices } : { filter, paths, answeredFor: patterns };
}
