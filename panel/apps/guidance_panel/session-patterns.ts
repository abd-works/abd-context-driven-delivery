import { PatternOverlayClientGenerated, type PatternOverlayData } from '../../../harness/graph/web/generated/pattern-overlay';
import { PatternOverlaysClientGenerated } from '../../../harness/graph/web/generated/pattern-overlays';
import { SessionClientGenerated } from '../../../space/session/web/generated/session';

import type { PageApi } from '@cdd/cdd-page-api';

// The pattern overlays of the session open in the page, such as LERN: every pattern its project works with, each laid
// over the session's graph or not (session.pattern_overlays). The session keeps the choice, which the chat bar shows and
// changes too.
export class SessionPatterns {
  constructor(
    private readonly api: PageApi,
    private readonly session: string,
    // Each pattern overlay as the session last answered it; null until read.
    readonly overlays: PatternOverlayData[] | null = null,
  ) {}

  private get patternOverlays(): PatternOverlaysClientGenerated {
    return PatternOverlaysClientGenerated.named(this.api, this.session);
  }

  // The patterns on, as one text, so a pane that reads them can tell when they changed; null until they are read.
  get on(): string | null {
    return this.overlays && this.applied.join(',');
  }

  private get applied(): string[] {
    return (this.overlays ?? []).filter((overlay) => overlay.applied).map((overlay) => overlay.name);
  }

  async read(): Promise<SessionPatterns> {
    return this.answered((await this.patternOverlays.show())?.every ?? []);
  }

  // Lays pattern on beside those on when it is off, or takes it off when it is on (pattern-overlay.apply), then reads the
  // overlays as the session keeps them.
  async toggled(pattern: string): Promise<SessionPatterns> {
    await PatternOverlayClientGenerated.named(this.api, this.session, pattern).apply(!this.applied.includes(pattern));
    return this.read();
  }

  // Lays on the pattern kept in a folder the person picks in the folder chooser the session opens; this one again when
  // they pick none. The session names the pattern by the folder, keeps one already on, and refuses a folder that is no
  // pattern of its project (pattern-overlays.add_from_folder).
  async withFolder(): Promise<SessionPatterns> {
    const picked = await SessionClientGenerated.named(this.api, this.session).chooseFolder('Select a pattern overlay folder (contains practices/)');
    if (!picked) return this;
    await this.patternOverlays.addFromFolder(picked);
    return this.read();
  }

  private answered(overlays: PatternOverlayData[]): SessionPatterns {
    return new SessionPatterns(this.api, this.session, overlays);
  }
}
