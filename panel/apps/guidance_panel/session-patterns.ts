import { TicketClientGenerated, type OverlayChoiceData } from '@cdd/space/kanban/ticket';
import { SessionClientGenerated } from '@cdd/space/session/session';

import type { PageApi } from '@cdd/cdd-page-api';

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

  // Turns pattern on beside those on, or off, as the session decides (Ticket.toggle_overlay).
  async toggled(pattern: string): Promise<SessionPatterns> {
    return this.answered((await this.ticket.toggleOverlay(pattern)) ?? []);
  }

  // Turns on the pattern kept in a folder the person picks in the folder chooser the session opens; this one again when they
  // pick none. The session names the pattern by the folder, keeps one already on, and refuses a folder that is no pattern
  // of its project (Ticket.add_overlay_folder).
  async withFolder(): Promise<SessionPatterns> {
    const picked = await SessionClientGenerated.named(this.api, this.session).chooseFolder('Select a pattern overlay folder (contains practices/)');
    if (!picked) return this;
    return this.answered((await this.ticket.addOverlayFolder(picked)) ?? []);
  }

  private answered(choices: OverlayChoiceData[]): SessionPatterns {
    return new SessionPatterns(this.api, this.session, choices);
  }
}
