import { chatOfPage } from '@cdd/cdd-shared';
import type { SessionData } from '../../../space/session/web/generated/session';
import { SessionClientGenerated } from '../../../space/session/web/generated/session';
import { SessionsClientGenerated } from '../../../space/session/web/generated/sessions';

import type { PageApi } from '@cdd/cdd-page-api';
import type { PageLink } from './page-link';
import { PanelCalls } from './panel-calls';
import { PanelFixSending } from './panel-fix-sending';
import { PanelPanes } from './panel-panes';
import { PanelPatterns } from './panel-patterns';
import { SelectionFollowed } from '@cdd/space/session/selection-followed';

// What the guidance panel shows: the sessions a person can open and the one open, the open session's stages, practices
// and formats, and the panes. Each of them is the domain object's own, read and changed through its generated client;
// the panel only holds the last answers, and tells its views when one arrives. It opens the session and hands it to its
// parts: the panes, where messages go, the patterns and the guidance selection followed.
export class GuidancePanel {
  readonly sessions: SessionsClientGenerated;
  readonly panes: PanelPanes;
  // Where messages go, as the panel reads and changes it; named apart from the generated client every pane sends
  // through (fixSending), whose every call the page's server must answer (files-routes.spec).
  readonly panelFixSending: PanelFixSending;
  readonly patterns: PanelPatterns;
  readonly selection: SelectionFollowed;
  // The session being opened, until its checkout answers; empty otherwise.
  opening = '';
  private readonly calls: PanelCalls;
  // The read of the sessions, or the open of one, under way, so a Retry waits on it rather than reading the sessions
  // again (card 95738975cad4); null while none runs.
  private sessionReading: Promise<void> | null = null;
  // The read of what is missing under way (readMissingChoice), so two presses of Retry start one read; null while none runs.
  private missingRead: Promise<void> | null = null;
  private openSession: SessionData | null = null;
  // Whether the server has answered the sessions a person can open: a session the address names opens beside that read,
  // and may show first.
  private areSessionsRead = false;
  // Whether what the page's address asks for was opened, which the panel does once.
  private isLinkOpened = false;

  // link is what the page's address asks to open; failed is told each failure, so the chat that opened the page hears of it.
  constructor(
    private readonly api: PageApi,
    private readonly link: PageLink,
    failed: (failure: string, context: string) => void,
  ) {
    this.calls = new PanelCalls(failed);
    this.sessions = new SessionsClientGenerated(api);
    this.panes = new PanelPanes(api, this.calls);
    this.panelFixSending = new PanelFixSending(api, this.calls);
    this.patterns = new PanelPatterns(api, this.calls);
    this.selection = new SelectionFollowed(api, this.calls);
  }

  // The session the page shows, once the server has answered it.
  get session(): SessionData | null {
    return this.openSession;
  }

  // The sessions a person can open, once the server has answered them; before, only the session the page shows.
  get sessionNames(): string[] {
    if (this.areSessionsRead) return this.sessions.names;
    return this.openSession ? [this.openSession.name] : [];
  }

  onChanged(listener: () => void): () => void {
    return this.calls.onChanged(listener);
  }

  // Opens the session the page's address names, and the panes it names; the session open in the checkout the page was
  // opened on shows when the address names none, or one that cannot be opened, such as a closed ticket's. The session
  // may work in a checkout of its own, which the page names from then on.
  async open(): Promise<void> {
    if (this.isLinkOpened) return this.refresh();
    const { session, panes } = this.link;
    this.isLinkOpened = true;
    await Promise.all([this.openSessionOf(session), this.panes.open(panes), this.panelFixSending.read(chatOfPage())]);
    this.link.opened();
  }

  // Reads again only what the panes that show the graph still wait on, one read at a time: a call while one runs waits on
  // that one (the Knowledge Graph's Retry, card c7d58f31ef90). The session is opened when none is, or the read or open of
  // one under way waited on; then the selection reads what it misses (SelectionFollowed.readMissing). The patterns are
  // left to their own read, after which a failure counts as none on.
  readMissingChoice(): Promise<void> {
    this.missingRead ??= this.readMissing().finally(() => {
      this.missingRead = null;
    });
    return this.missingRead;
  }

  // Reads the page's own session again by its name when the page is opened again with its address already opened, so
  // another page or chat opening a session on the same checkout leaves this one as it is; a graph filter whose read failed is read again, since
  // the panes that show the graph wait for it, once however often it is asked (readMissingChoice).
  async refresh(): Promise<void> {
    if (this.opening) return;
    const filterUnread = this.openSession ? this.readMissingChoice() : Promise.resolve();
    await Promise.all([this.readOwnSession(), this.panes.open([]), this.panelFixSending.read(), filterUnread]);
    await this.patterns.read();
  }

  // Opens the session called name, which the person chose, so every pane shows it.
  async openNamed(name: string): Promise<void> {
    this.link.left();
    await this.openSessionNamed(name);
  }

  private async readMissing(): Promise<void> {
    if (this.sessionReading) return this.sessionReading;
    if (!this.openSession) return this.openSessionOf('');
    await this.selection.readMissing();
  }

  // Reads the sessions a person can open beside opening the one called name; the session open in the checkout shows
  // when no name is given or the one named does not open.
  private openSessionOf(name: string): Promise<void> {
    return this.keptAsSessionReading(this.readSessionsOpening(name));
  }

  private async readSessionsOpening(name: string): Promise<void> {
    const reading = this.calls.attempt('Reading the sessions', async () => {
      await this.sessions.show();
      this.areSessionsRead = true;
    });
    if (name) await this.openSessionNamed(name);
    if ((await reading) && !this.openSession) this.show(this.sessions.openSession);
  }

  // Keeps reading as the read or open of a session under way until it ends, so a Retry meanwhile waits on it.
  private keptAsSessionReading(reading: Promise<void>): Promise<void> {
    const kept = reading.finally(() => {
      if (this.sessionReading === kept) this.sessionReading = null;
    });
    this.sessionReading = kept;
    return kept;
  }

  private async readOwnSession(): Promise<void> {
    const name = this.openSession?.name;
    if (!name) return this.openSessionOf('');
    await this.calls.attempt(`Reading the session ${name}`, async () => this.show((await SessionClientGenerated.named(this.api, name).show())?.toJSON() ?? null));
  }

  private openSessionNamed(name: string): Promise<void> {
    return this.keptAsSessionReading(this.openingNamed(name));
  }

  private async openingNamed(name: string): Promise<void> {
    this.opening = name;
    this.calls.changed();
    await this.calls.attempt(`Opening the session ${name}`, async () => this.show(await this.sessions.open(name)));
    this.opening = '';
    this.calls.changed();
  }

  // Shows the session opened, which the page keeps by its name in its address and works on in the checkout it works in.
  private show(opened: SessionData | null): void {
    if (!opened || (opened.root === this.openSession?.root && opened.name === this.openSession.name)) return;
    this.api.openOn(opened.root);
    this.link.kept(opened.name);
    this.openSession = opened;
    this.patterns.openFor(opened.name);
    this.selection.follow(opened);
    this.calls.changed();
  }
}
