import { reasonOf } from '@cdd/cdd-page-failures';
import type { SessionData } from '@cdd/space/session/session';
import { SessionClientGenerated, type GuidanceSelectionData } from '@cdd/space/session/session';
import { SessionsClientGenerated } from '@cdd/space/session/sessions';
import { PaneClientGenerated, type PaneData } from '@cdd/harness/panes/pane';
import { PaneLayoutClientGenerated } from '@cdd/harness/panes/pane-layout';
import type { SelectionPart } from '@session-practices/guidance-selection-view';

import type { PageApi } from './page-api';
import type { PageLink } from './page-link';
import { SessionPatterns } from './session-patterns';

// How long the panel waits before it reads the guidance selection again after a read failed, as while the cdd server
// restarts, so a server that is down is not asked many times a second.
const RETRY_MILLISECONDS = 1_000;

const wait = (milliseconds: number) => new Promise((resolve) => setTimeout(resolve, milliseconds));

// What the guidance panel shows: the sessions a person can open and the one open, the open session's stages, practices
// and formats, and the panes. Each of them is the domain object's own, read and changed through its generated client;
// the panel only holds the last answers, and tells its views when one arrives.
export class GuidancePanel {
  readonly sessions: SessionsClientGenerated;
  readonly layout: PaneLayoutClientGenerated;
  guidance: GuidanceSelectionData | null = null;
  // What the selection narrows every view of the graph to (session.graph_filter), as one text, so a pane that reads it
  // can tell when it changed; null until it is read for the selection drawn.
  graphFilter: string | null = null;
  // The version of the selection whose graph filter was asked for last, so an answer about an older one is dropped.
  private filterAskedFor = -1;
  // The open session's patterns; null until a session is open.
  patterns: SessionPatterns | null = null;
  private patternsAsked: Promise<void> = Promise.resolve();
  // The session being opened, until its checkout answers; empty otherwise.
  opening = '';
  // The last thing the panel could not do, shown under it until the panel next does something.
  failure = '';
  private openSession: SessionData | null = null;
  private shownPanes: PaneData[] | null = null;
  // Whether what the page's address asks for was opened, which the panel does once.
  private isLinkOpened = false;
  // Counts the sessions opened, so an answer about the session before is dropped.
  private generation = 0;
  private readonly listeners = new Set<() => void>();

  // link is what the page's address asks to open; failed is told each failure, so the chat that opened the page hears of it.
  constructor(
    private readonly api: PageApi,
    private readonly link: PageLink,
    private readonly failed: (failure: string, context: string) => void,
  ) {
    this.sessions = new SessionsClientGenerated(api);
    this.layout = new PaneLayoutClientGenerated(api);
  }

  // The session the page shows, once the server has answered it.
  get session(): SessionData | null {
    return this.openSession;
  }

  // The panes, each on or off; null until they are read.
  get panes(): PaneData[] | null {
    return this.shownPanes;
  }

  // The practices on, as one text, so a pane that reads them can tell when they changed; null until they are read.
  get practicesOn(): string | null {
    return this.guidance?.practices.filter((practice) => practice.is_selected).map((practice) => practice.key).join(',') ?? null;
  }

  onChanged(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  // Reads the session open in the checkout the page was opened on, and the panes. The session may work in a checkout of
  // its own, which the page names from then on. The first time, the session and the panes the page's address names are
  // opened; the session open in the checkout shows when the one named cannot be, such as a closed ticket's.
  async open(): Promise<void> {
    const { session, panes } = this.isLinkOpened ? { session: '', panes: [] } : this.link;
    this.isLinkOpened = true;
    await Promise.all([this.openSessionOf(session), this.openPanes(panes)]);
    this.link.opened();
  }

  private async openSessionOf(name: string): Promise<void> {
    if (name) await this.openSessionNamed(name);
    if (!name || !this.openSession) await this.attempt('Reading the sessions', async () => this.show(await this.sessions.show()));
  }

  private async openPanes(kinds: string[]): Promise<void> {
    await this.attempt('Reading the panes', async () => this.showPanes((await this.layout.show())?.panes ?? []));
    for (const pane of (this.shownPanes ?? []).filter(({ kind, is_on }) => kinds.includes(kind) && !is_on)) await this.turnPaneOn(pane.kind, true);
  }

  // Reads the open session again when the person comes back to the page: another page or chat may have opened another.
  async refresh(): Promise<void> {
    if (this.opening) return;
    await this.open();
    await this.readPatterns();
  }

  // Opens the session called name, which the person chose, so every pane shows it.
  async openNamed(name: string): Promise<void> {
    this.link.left();
    await this.openSessionNamed(name);
  }

  private async openSessionNamed(name: string): Promise<void> {
    this.opening = name;
    this.changed();
    await this.attempt(`Opening the session ${name}`, async () => this.show(await this.sessions.open(name)));
    this.opening = '';
    this.changed();
  }

  async toggleGuidance(part: SelectionPart, name: string): Promise<void> {
    const generation = this.generation;
    await this.attempt(`Changing the ${part} ${name}`, async () => this.accept(await this.sessionClient().toggleGuidance(part, name), generation));
  }

  // Turns the pane of kind on or off, for every checkout of the repository.
  async turnPaneOn(kind: string, isOn: boolean): Promise<void> {
    await this.attempt(`Turning the ${kind} pane ${isOn ? 'on' : 'off'}`, async () => {
      const turned = await PaneClientGenerated.named(this.api, kind).turnOn(isOn);
      if (turned) this.showPanes((this.shownPanes ?? []).map((pane) => (pane.kind === kind ? turned.toJSON() : pane)));
    });
  }

  async togglePattern(pattern: string): Promise<void> {
    await this.attempt(`Changing the pattern ${pattern}`, () => this.acceptPatterns((patterns) => patterns.toggled(pattern)));
  }

  async addPatternFolder(): Promise<void> {
    await this.attempt('Adding a pattern folder', () => this.acceptPatterns((patterns) => patterns.withFolder()));
  }

  // Patterns that did not read count as none on, so the panes that wait for them still show the graph.
  private async readPatterns(): Promise<void> {
    const { patterns } = this;
    const isRead = await this.attempt('Reading the patterns', () => this.acceptPatterns((open) => open.read()));
    if (!isRead && patterns && this.patterns === patterns && !patterns.choices) this.patterns = new SessionPatterns(this.api, this.openSession?.name ?? '', []);
    this.changed();
  }

  // Asks one after another, so two presses at once are both kept; an answer about the session before is dropped.
  private acceptPatterns(asked: (patterns: SessionPatterns) => Promise<SessionPatterns>): Promise<void> {
    const ask = async () => {
      const { patterns } = this;
      if (!patterns) return;
      const answer = await asked(patterns);
      if (this.patterns === patterns) this.patterns = answer;
    };
    const asking = this.patternsAsked.then(ask, ask);
    this.patternsAsked = asking;
    return asking;
  }

  private sessionClient(): SessionClientGenerated {
    return new SessionClientGenerated(this.api, this.openSession);
  }

  private show(sessions: SessionsClientGenerated | null): void {
    const opened = sessions?.openSession ?? null;
    if (!opened || (opened.root === this.openSession?.root && opened.name === this.openSession.name)) return;
    this.api.openOn(opened.root);
    this.openSession = opened;
    this.guidance = null;
    this.graphFilter = null;
    this.generation += 1;
    this.patterns = new SessionPatterns(this.api, opened.name);
    void this.readPatterns();
    void this.follow(this.generation);
    this.changed();
  }

  private showPanes(panes: PaneData[]): void {
    this.shownPanes = panes;
    this.changed();
  }

  // Follows the open session's guidance selection with one waiting read after another, so a press made on the chat bar
  // or in another window draws here at once; it stops when the page opens another session.
  private async follow(generation: number): Promise<void> {
    while (generation === this.generation) {
      const isRead = await this.attempt('Reading the stages and practices', async () => {
        const session = this.sessionClient();
        this.accept(this.guidance ? await session.guidanceSelectionAfter(this.guidance.version) : await session.guidanceSelection(), generation);
      });
      if (!isRead) await wait(RETRY_MILLISECONDS);
    }
  }

  // An answer older than the selection drawn is one a press has already moved past.
  private accept(answer: GuidanceSelectionData | null, generation: number): void {
    if (!answer || generation !== this.generation || (this.guidance && answer.version <= this.guidance.version)) return;
    this.guidance = answer;
    this.changed();
    void this.readGraphFilter(answer.version, generation);
  }

  // Reads what the selection of version narrows the graph to; working it out lists the session's files, so it is asked
  // apart from the selection, whose presses draw at once.
  private async readGraphFilter(version: number, generation: number): Promise<void> {
    this.filterAskedFor = version;
    await this.attempt('Reading what the stages, practices and formats show', async () => {
      const filter = await this.sessionClient().graphFilter();
      if (generation !== this.generation || version !== this.filterAskedFor) return;
      this.graphFilter = JSON.stringify(filter ?? null);
    });
  }

  private async attempt(what: string, work: () => Promise<void>): Promise<boolean> {
    try {
      await work();
      if (this.failure.startsWith(`${what} failed`)) this.failure = '';
      return true;
    } catch (cause) {
      this.failure = `${what} failed: ${reasonOf(cause)}`;
      this.failed(this.failure, `${what} in the guidance panel`);
      return false;
    } finally {
      this.changed();
    }
  }

  private changed(): void {
    for (const listener of this.listeners) listener();
  }
}
