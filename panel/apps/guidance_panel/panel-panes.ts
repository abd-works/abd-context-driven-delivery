import { PaneClientGenerated, type PaneData } from '../../../harness/panes/web/generated/pane';
import { PaneLayoutClientGenerated } from '../../../harness/panes/web/generated/pane-layout';

import type { PageApi } from '@cdd/cdd-page-api';
import type { PanelCalls } from './panel-calls';

/**
 * The panes as the pane layout holds them, each on or off and which is the parent, turned on and off and made the parent for every checkout of the repository.
 */
export class PanelPanes {
  // The panes, each on or off; null until they are read.
  shown: PaneData[] | null = null;
  private readonly layout: PaneLayoutClientGenerated;

  constructor(
    private readonly api: PageApi,
    private readonly calls: PanelCalls,
  ) {
    this.layout = new PaneLayoutClientGenerated(api);
  }

  // The panes as the layout holds them now, each on or off and which is the parent.
  read(): Promise<boolean> {
    return this.calls.attempt('Reading the panes', async () => this.show((await this.layout.show())?.panes ?? []));
  }

  // Reads the panes, then turns on each pane of kinds that is off, as the page's address names them.
  async open(kinds: string[]): Promise<void> {
    await this.read();
    for (const pane of (this.shown ?? []).filter(({ kind, is_on }) => kinds.includes(kind) && !is_on)) await this.turnOn(pane.kind, true);
  }

  // Turns the pane of kind on or off, for every checkout of the repository, and draws it so at once; the layout is then
  // read again, since a pane turned on or off changes every other pane's share of the row.
  async turnOn(kind: string, isOn: boolean): Promise<void> {
    let isTurned = false;
    await this.calls.attempt(`Turning the ${kind} pane ${isOn ? 'on' : 'off'}`, async () => {
      const turned = await PaneClientGenerated.named(this.api, kind).turnOn(isOn);
      if (!turned) return;
      isTurned = true;
      this.show((this.shown ?? []).map((pane) => (pane.kind === kind ? turned.toJSON() : pane)));
    });
    if (isTurned) await this.read();
  }

  // Makes the pane of kind the parent the other panes follow, or a parent no longer, for every checkout of the repository;
  // the panes are read again, since the pane that was the parent is one no longer.
  async makeParent(kind: string, isParent: boolean): Promise<void> {
    const isMade = await this.calls.attempt(`Making the ${kind} pane ${isParent ? 'the parent' : 'a parent no longer'}`, async () => void (await PaneClientGenerated.named(this.api, kind).makeParent(isParent)));
    if (isMade) await this.read();
  }

  isOn(kind: string): boolean {
    return (this.shown ?? []).some((pane) => pane.kind === kind && pane.is_on);
  }

  private show(panes: PaneData[]): void {
    this.shown = panes;
    this.calls.changed();
  }
}
