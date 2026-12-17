import { GraphClientGenerated } from '@cdd/harness/graph/graph';
import { TicketClientGenerated, type OverlayChoiceData } from '@cdd/space/kanban/ticket';
import { SessionClientGenerated } from '@cdd/space/session/session';

import type { PageApi } from './page-api';

// The patterns of the session open in the page, such as LERN: every pattern its project works with, each laid over the
// session's graph or not. The session keeps the choice, which the chat bar shows and changes too.
export class SessionPatterns {
  constructor(
    private readonly api: PageApi,
    private readonly session: string,
    // Each pattern as the session last answered it; null until read.
    readonly choices: OverlayChoiceData[] | null = null,
  ) {}

  private get ticket(): TicketClientGenerated {
    return TicketClientGenerated.named(this.api, this.session);
  }

  // The patterns on, as one text, so a pane that reads them can tell when they changed; null until they are read.
  get on(): string | null {
    return this.choices && this.chosen.join(',');
  }

  private get chosen(): string[] {
    return (this.choices ?? []).filter((choice) => choice.is_chosen).map((choice) => choice.pattern);
  }

  async read(): Promise<SessionPatterns> {
    return this.answered((await this.ticket.overlayChoices()) ?? []);
  }

  async toggled(pattern: string): Promise<SessionPatterns> {
    const { chosen } = this;
    return this.choose(chosen.includes(pattern) ? chosen.filter((each) => each !== pattern) : [...chosen, pattern]);
  }

  // Turns on the pattern kept in a folder the person picks in the folder chooser the session opens; this one again when they
  // pick none. A pattern is named by its folder, and the session refuses a folder that is no pattern of its project.
  async withFolder(): Promise<SessionPatterns> {
    const picked = await SessionClientGenerated.named(this.api, this.session).chooseFolder('Select a pattern overlay folder (contains practices/)');
    if (!picked) return this;
    const { overlay } = (await new GraphClientGenerated(this.api).overlayOf(picked)) ?? { overlay: picked };
    const pattern = overlay.replace(/[/\\]+$/, '').split(/[/\\]/).pop() ?? overlay;
    return this.chosen.includes(pattern) ? this : this.choose([...this.chosen, pattern]);
  }

  private async choose(patterns: string[]): Promise<SessionPatterns> {
    return this.answered((await this.ticket.chooseOverlays(patterns)) ?? []);
  }

  private answered(choices: OverlayChoiceData[]): SessionPatterns {
    return new SessionPatterns(this.api, this.session, choices);
  }
}
