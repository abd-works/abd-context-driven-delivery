import { reasonOf } from '@cdd/cdd-page-failures';
import { chatOfPage } from '@cdd/cdd-shared';
import { FixSendingClientGenerated } from '@cdd/space/session/fix-sending';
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

// How often the panel reads where messages go again, as the CDD Kanban reads its chats.
const FIX_SENDING_READ_MILLISECONDS = 2_000;

const wait = (milliseconds: number) => new Promise((resolve) => setTimeout(resolve, milliseconds));

// The reads of the choice the panes that show the graph wait on, each by what it is, as its failure says it.
const STAGES_READ = 'Reading the stages and practices';
const FILTER_READ = 'Reading what the stages, practices and formats show';

// What the guidance panel shows: the sessions a person can open and the one open, the open session's stages, practices
// and formats, and the panes. Each of them is the domain object's own, read and changed through its generated client;
// the panel only holds the last answers, and tells its views when one arrives.
export class GuidancePanel {
  readonly sessions: SessionsClientGenerated;
  readonly layout: PaneLayoutClientGenerated;
  // Where every window's messages go: the chat chosen and Send directly, which the panes send through too.
  readonly fixSending: FixSendingClientGenerated;
  guidance: GuidanceSelectionData | null = null;
  // What the selection narrows every view of the graph to (session.graph_filter), as one text, so a pane that reads it
  // can tell when it changed; null until it is read for the selection drawn.
  graphFilter: string | null = null;
  // What the selection whose graph filter is graphFilter counts, each collection of rules by its key with its count, one
  // to a line: the Knowledge Graph reads its trees again when it changes, so each node's count stands beside the chips,
  // even while every file shows and a stage pressed leaves the filter as it was (card c77daee41733). Set with
  // graphFilter, so a press read again changes both at once and the trees are read once; null with it.
  graphCounted: string | null = null;
  // The failure of each read of the choice the panes that show the graph wait on, by what the read is, the last failed
  // last: each read clears its own once its answer is used (card 95738975cad4).
  private readonly choiceFailures = new Map<string, string>();
  // The version of the selection whose graph filter was asked for last, so an answer about an older one is dropped.
  private filterAskedFor = -1;
  // The read of the graph filter under way, so a Retry waits on it rather than asking again; null while none runs.
  private filterReading: Promise<void> | null = null;
  // The read of the stages and practices under way, so a Retry waits on it rather than asking again; null while none runs.
  private stagesReading: Promise<boolean> | null = null;
  // The read of the sessions, or the open of one, under way, so a Retry waits on it rather than reading the sessions
  // again (card 95738975cad4); null while none runs.
  private sessionReading: Promise<void> | null = null;
  // The read of what is missing under way (readMissingChoice), so two presses of Retry start one read; null while none runs.
  private missingRead: Promise<void> | null = null;
  // The open session's patterns; null until a session is open.
  patterns: SessionPatterns | null = null;
  private patternsAsked: Promise<void> = Promise.resolve();
  // The session being opened, until its checkout answers; empty otherwise.
  opening = '';
  private openSession: SessionData | null = null;
  private shownPanes: PaneData[] | null = null;
  // Whether the server has answered the sessions a person can open: a session the address names opens beside that read,
  // and may show first.
  private areSessionsRead = false;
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
    this.fixSending = new FixSendingClientGenerated(api);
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

  // The panes, each on or off; null until they are read.
  get panes(): PaneData[] | null {
    return this.shownPanes;
  }

  /** why the choice the panes that show the graph wait on is still missing, in the panel's own words: the failure of its last read that has not answered since, each read clearing its own once its answer is used; the Knowledge Graph says it beside Retry */
  get choiceFailure(): string {
    return [...this.choiceFailures.values()].at(-1) ?? '';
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

  // Opens the session the page's address names, and the panes it names; the session open in the checkout the page was
  // opened on shows when the address names none, or one that cannot be opened, such as a closed ticket's. The session
  // may work in a checkout of its own, which the page names from then on.
  async open(): Promise<void> {
    if (this.isLinkOpened) return this.refresh();
    const { session, panes } = this.link;
    this.isLinkOpened = true;
    await Promise.all([this.openSessionOf(session), this.openPanes(panes), this.readFixSending(chatOfPage())]);
    this.link.opened();
  }

  // Reads again only what the panes that show the graph still wait on, one read at a time: a call while one runs waits on
  // that one (the Knowledge Graph's Retry, card c7d58f31ef90). The session is opened when none is, or the read or open of
  // one under way waited on; the stages and practices are read when they are missing, at once rather than at follow's
  // next try, or their read under way waited on; the graph filter is read when it is missing, or waited on while its
  // read runs. The patterns are left to their own read, after which a failure counts as none on.
  readMissingChoice(): Promise<void> {
    this.missingRead ??= this.readMissing().finally(() => {
      this.missingRead = null;
    });
    return this.missingRead;
  }

  private async readMissing(): Promise<void> {
    if (this.sessionReading) return this.sessionReading;
    if (!this.openSession) return this.openSessionOf('');
    if (!this.guidance) return void (await (this.stagesReading ?? this.readStages(this.generation)));
    if (this.graphFilter !== null) return;
    await (this.filterReading ?? this.readGraphFilter(this.guidance.version, this.generation));
  }

  // Where every window's messages go; the chat that opened the page, the one its address names, is chosen for them while
  // no chat is chosen yet (FixSending.open_from).
  private readFixSending(openedFrom = ''): Promise<boolean> {
    return this.attempt('Reading where messages go', async () => void (openedFrom ? await this.fixSending.openFrom(openedFrom) : await this.fixSending.show()));
  }

  // Reads where messages go every interval while the page is open, so a chat that checks in, starts or ends a turn, or is
  // chosen in the CDD Kanban shows in the panel; answers how to stop.
  watchFixSending(interval = FIX_SENDING_READ_MILLISECONDS): () => void {
    const timer = setInterval(() => void this.fixSending.show().catch(() => undefined), interval);
    return () => clearInterval(timer);
  }

  // Chooses chat for every window's messages, so the CDD Kanban's picker shows it too.
  async chooseChat(chat: string): Promise<void> {
    await this.attempt(`Choosing the chat ${chat} for messages`, async () => void (await this.fixSending.chooseChat(chat)));
  }

  // Turns Send directly on or off for every window.
  async sendDirectly(isOn: boolean): Promise<void> {
    await this.attempt(`Turning Send directly ${isOn ? 'on' : 'off'}`, async () => void (await this.fixSending.sendDirectly(isOn)));
  }

  // Reads the sessions a person can open beside opening the one called name; the session open in the checkout shows
  // when no name is given or the one named does not open.
  private openSessionOf(name: string): Promise<void> {
    return this.keptAsSessionReading(this.readSessionsOpening(name));
  }

  private async readSessionsOpening(name: string): Promise<void> {
    const reading = this.attempt('Reading the sessions', async () => {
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

  private async openPanes(kinds: string[]): Promise<void> {
    await this.readPanes();
    for (const pane of (this.shownPanes ?? []).filter(({ kind, is_on }) => kinds.includes(kind) && !is_on)) await this.turnPaneOn(pane.kind, true);
  }

  // Reads the page's own session again by its name when the person comes back to the page, so another page or chat
  // opening a session on the same checkout leaves this one as it is; a graph filter whose read failed is read again, since
  // the panes that show the graph wait for it, once however often it is asked (readMissingChoice).
  async refresh(): Promise<void> {
    if (this.opening) return;
    const filterUnread = this.openSession ? this.readMissingChoice() : Promise.resolve();
    await Promise.all([this.readOwnSession(), this.openPanes([]), this.readFixSending(), filterUnread]);
    await this.readPatterns();
  }

  private async readOwnSession(): Promise<void> {
    const name = this.openSession?.name;
    if (!name) return this.openSessionOf('');
    await this.attempt(`Reading the session ${name}`, async () => this.show((await SessionClientGenerated.named(this.api, name).show())?.toJSON() ?? null));
  }

  // Opens the session called name, which the person chose, so every pane shows it.
  async openNamed(name: string): Promise<void> {
    this.link.left();
    await this.openSessionNamed(name);
  }

  private openSessionNamed(name: string): Promise<void> {
    return this.keptAsSessionReading(this.openingNamed(name));
  }

  private async openingNamed(name: string): Promise<void> {
    this.opening = name;
    this.changed();
    await this.attempt(`Opening the session ${name}`, async () => this.show(await this.sessions.open(name)));
    this.opening = '';
    this.changed();
  }

  // A format group is chosen alone, in place of the others, while a pane other than the File Explorer is the parent:
  // only the File Explorer takes several formats at once (the person, 2026-12-07). The panes are read first, so a parent
  // chosen in another window or by a chat counts.
  async toggleGuidance(part: SelectionPart, name: string): Promise<void> {
    const generation = this.generation;
    if (part === 'format') await this.readPanes();
    const pressed = () => (part === 'format' ? this.sessionClient().toggleGuidance(part, name, this.choosesOneFormat) : this.sessionClient().toggleGuidance(part, name));
    await this.attempt(`Changing the ${part} ${name}`, async () => this.accept(await pressed(), generation));
  }

  // Whether a format pressed is chosen alone: while a pane other than the File Explorer is the parent.
  private get choosesOneFormat(): boolean {
    const parent = this.shownPanes?.find((pane) => pane.is_parent);
    return parent !== undefined && parent.kind !== 'file-explorer';
  }

  // Makes the pane of kind the parent the other panes follow, or a parent no longer, for every checkout of the repository;
  // the panes are read again, since the pane that was the parent is one no longer.
  async makePaneParent(kind: string, isParent: boolean): Promise<void> {
    const isMade = await this.attempt(`Making the ${kind} pane ${isParent ? 'the parent' : 'a parent no longer'}`, async () => void (await PaneClientGenerated.named(this.api, kind).makeParent(isParent)));
    if (isMade) await this.readPanes();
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

  // Shows the session opened, which the page keeps by its name in its address and works on in the checkout it works in.
  private show(opened: SessionData | null): void {
    if (!opened || (opened.root === this.openSession?.root && opened.name === this.openSession.name)) return;
    this.api.openOn(opened.root);
    this.link.kept(opened.name);
    this.openSession = opened;
    this.guidance = null;
    this.graphFilter = null;
    this.graphCounted = null;
    this.choiceFailures.clear();
    this.stagesReading = null;
    this.generation += 1;
    this.patterns = new SessionPatterns(this.api, opened.name);
    void this.readPatterns();
    void this.follow(this.generation);
    this.changed();
  }

  // The panes as the layout holds them now, each on or off and which is the parent.
  private async readPanes(): Promise<boolean> {
    return this.attempt('Reading the panes', async () => this.showPanes((await this.layout.show())?.panes ?? []));
  }

  private showPanes(panes: PaneData[]): void {
    this.shownPanes = panes;
    this.changed();
  }

  // Follows the open session's guidance selection with one waiting read after another, so a press made on the chat bar
  // or in another window draws here at once; it stops when the page opens another session. A read a Retry started
  // meanwhile is waited on rather than asked again (readMissing).
  private async follow(generation: number): Promise<void> {
    while (generation === this.generation) {
      const isRead = await (this.stagesReading ?? this.readStages(generation));
      if (!isRead) await wait(RETRY_MILLISECONDS);
    }
  }

  // Reads the open session's stages and practices, waiting for the next change once they are read; kept as the read under
  // way until it ends (stagesReading). A read that answers about the session open says its failure no longer.
  private readStages(generation: number): Promise<boolean> {
    const reading = this.attempt(STAGES_READ, async () => {
      const session = this.sessionClient();
      this.accept(this.guidance ? await session.guidanceSelectionAfter(this.guidance.version) : await session.guidanceSelection(), generation);
      if (generation === this.generation) this.choiceFailures.delete(STAGES_READ);
    }, (failure) => this.keepChoiceFailure(STAGES_READ, failure, generation)).finally(() => {
      if (this.stagesReading === reading) this.stagesReading = null;
    });
    this.stagesReading = reading;
    return reading;
  }

  // An answer older than the selection drawn is one a press has already moved past.
  private accept(answer: GuidanceSelectionData | null, generation: number): void {
    if (!answer || generation !== this.generation || (this.guidance && answer.version <= this.guidance.version)) return;
    this.guidance = answer;
    this.changed();
    void this.readGraphFilter(answer.version, generation);
  }

  // Reads what the selection of version narrows the graph to; working it out lists the session's files, so it is asked
  // apart from the selection, whose presses draw at once. The read under way is kept until it ends (filterReading).
  private readGraphFilter(version: number, generation: number): Promise<void> {
    this.filterAskedFor = version;
    const reading = this.readFilterOf(version, generation).finally(() => {
      if (this.filterReading === reading) this.filterReading = null;
    });
    this.filterReading = reading;
    return reading;
  }

  // An answer dropped as about an older selection says nothing of the failure of the read of the one drawn.
  private async readFilterOf(version: number, generation: number): Promise<void> {
    await this.attempt(FILTER_READ, async () => {
      const filter = await this.sessionClient().graphFilter();
      if (generation !== this.generation || version !== this.filterAskedFor) return;
      this.graphFilter = JSON.stringify(filter ?? null);
      this.graphCounted = (this.guidance?.rules ?? []).map((rules) => `${rules.key}:${rules.violation_count}`).join('\n');
      this.choiceFailures.delete(FILTER_READ);
    }, (failure) => this.keepChoiceFailure(FILTER_READ, failure, generation));
  }

  // The failure of read, kept as the last; a failure of a read about the session before says nothing of the choice the
  // panes wait on now.
  private keepChoiceFailure(read: string, failure: string, generation: number): void {
    if (generation !== this.generation) return;
    this.choiceFailures.delete(read);
    this.choiceFailures.set(read, failure);
  }

  // Each failure is told to failed, and to kept, which holds it where a view says it beside what it left missing.
  private async attempt(what: string, work: () => Promise<void>, kept: (failure: string) => void = () => undefined): Promise<boolean> {
    try {
      await work();
      return true;
    } catch (cause) {
      const failure = `${what} failed: ${reasonOf(cause)}`;
      kept(failure);
      this.failed(failure, `${what} in the guidance panel`);
      return false;
    } finally {
      this.changed();
    }
  }

  private changed(): void {
    for (const listener of this.listeners) listener();
  }
}
