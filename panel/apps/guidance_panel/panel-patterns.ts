import type { PageApi } from '@cdd/cdd-page-api';
import type { PanelCalls } from './panel-calls';
import { SessionPatterns } from './session-patterns';

/**
 * The open session's patterns as the panel shows them, asked one after another so two presses at once are both kept.
 */
export class PanelPatterns {
  // The open session's patterns; null until a session is open.
  shown: SessionPatterns | null = null;
  private asked: Promise<void> = Promise.resolve();
  // The name of the session whose patterns these are.
  private session = '';

  constructor(
    private readonly api: PageApi,
    private readonly calls: PanelCalls,
  ) {}

  // Starts on the patterns of the session called session, and reads them.
  openFor(session: string): void {
    this.session = session;
    this.shown = new SessionPatterns(this.api, session);
    void this.read();
  }

  // Patterns that did not read count as none on, so the panes that wait for them still show the graph.
  async read(): Promise<void> {
    const { shown } = this;
    const isRead = await this.calls.attempt('Reading the patterns', () => this.accept((open) => open.read()));
    if (!isRead && shown && this.shown === shown && !shown.overlays) this.shown = new SessionPatterns(this.api, this.session, []);
    this.calls.changed();
  }

  async toggle(pattern: string): Promise<void> {
    await this.calls.attempt(`Changing the pattern ${pattern}`, () => this.accept((patterns) => patterns.toggled(pattern)));
  }

  async addFolder(): Promise<void> {
    await this.calls.attempt('Adding a pattern folder', () => this.accept((patterns) => patterns.withFolder()));
  }

  // Asks one after another, so two presses at once are both kept; an answer about the session before is dropped.
  private accept(asked: (patterns: SessionPatterns) => Promise<SessionPatterns>): Promise<void> {
    const ask = async () => {
      const { shown } = this;
      if (!shown) return;
      const answer = await asked(shown);
      if (this.shown === shown) this.shown = answer;
    };
    const asking = this.asked.then(ask, ask);
    this.asked = asking;
    return asking;
  }
}
