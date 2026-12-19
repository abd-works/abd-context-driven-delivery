// The open session's guidance selection as every page follows it, written once here beside the session's generated
// client, so no app follows it, reads its graph filter or counts its rules itself (card b4ff53a63098, step 5 (b)).
import type { CddApi } from '../../cdd-shared';
import { ReadInTurn } from '../../cdd-browser-api';
import { SessionGraphReads } from '../../harness/graph/session-graph-reads';
import { SessionClientGenerated, type GuidanceSelectionData, type SessionData } from './session';

// How the page makes a call of the selection and tells it changed: each call made with what it does in words, its
// failure told by the page and answered as whether it worked, and every change drawn (the guidance panel's PanelCalls).
export interface SelectionCalls {
  attempt(doing: string, call: () => Promise<void>): Promise<boolean>;
  changed(): void;
}

// The reads of the choice the panes that show the graph wait on, each by what it is, as its failure says it.
const STAGES_READ = 'Reading the stages and practices';
const FILTER_READ = 'Reading what the stages, practices and formats show';

/**
 * The open session's guidance selection as the panel last read it, followed with one waiting read after another, and the graph filter and rule counts it narrows every view of the graph to.
 */
export class SelectionFollowed {
  guidance: GuidanceSelectionData | null = null;
  // What the selection narrows every view of the graph to (session.graph_filter), as one text, so a pane that reads it
  // can tell when it changed; null until it is read for the selection drawn.
  graphFilter: string | null = null;
  // What the selection whose graph filter is graphFilter counts, each collection of rules by its key with its count, one
  // to a line: the Knowledge Graph reads its trees again when it changes, so each node's count stands beside the chips,
  // even while every file shows and a stage pressed leaves the filter as it was (card c77daee41733). Set with
  // graphFilter, so a press read again changes both at once and the trees are read once; null with it.
  graphCounted: string | null = null;
  // The session whose selection is followed; null until one is open.
  private session: SessionData | null = null;
  // Counts the sessions followed, so an answer about the session before is dropped.
  private generation = 0;
  // The session's graph as the panel reads it beside the trees: here, the filter it narrows its graph to.
  private readonly graphReads = new SessionGraphReads(() => this.sessionClient());
  // The version of the selection whose graph filter was asked for last, so an answer about an older one is dropped.
  private filterAskedFor = -1;
  // The read of the graph filter under way, so a Retry waits on it rather than asking again; null while none runs.
  private filterReading: Promise<void> | null = null;
  // The read of the stages and practices under way, so a Retry waits on it rather than asking again; null while none runs.
  private stagesReading: Promise<boolean> | null = null;
  // The reads of the session followed, one in turn (ReadInTurn): each waits for the next change once the stages are read,
  // the next made as one answers, and longer after each that failed, as while the cdd server restarts.
  private stagesReads: ReadInTurn | null = null;

  constructor(
    private readonly api: CddApi,
    private readonly calls: SelectionCalls,
  ) {}

  // The practices on, as one text, so a pane that reads them can tell when they changed; null until they are read.
  get practicesOn(): string | null {
    return this.guidance?.practices.filter((practice) => practice.is_selected).map((practice) => practice.key).join(',') ?? null;
  }

  // The fidelities of practice whose rules the selection counts, by their names, empty for the practice's shared rules,
  // as a count of the practice opens its violations (RightPanel.openPractice).
  fidelitiesCountedOf(practice: string): string[] {
    return (this.guidance?.rules ?? []).map((rules) => rules.key.split('/')).filter(([key]) => key === practice).map(([, fidelity = '']) => fidelity);
  }

  // Follows session's guidance selection from its start, in place of the session followed before.
  follow(session: SessionData): void {
    this.session = session;
    this.guidance = null;
    this.graphFilter = null;
    this.graphCounted = null;
    this.stagesReading = null;
    const generation = ++this.generation;
    this.stagesReads?.stop();
    this.stagesReads = new ReadInTurn(() => this.readStages(generation), 0);
    void this.stagesReads.asked();
  }

  // A press on a stage, practice, collection or format group. The session decides what it changes: a format group is
  // chosen alone, in place of the others, while a pane other than the File Explorer is the parent (Session.toggle_guidance,
  // PaneLayout.chooses_one_format), so a parent chosen in another window or by a chat counts.
  async toggle(part: string, name: string): Promise<void> {
    const generation = this.generation;
    await this.calls.attempt(`Changing the ${part} ${name}`, async () => this.accept(await this.sessionClient().toggleGuidance(part, name), generation));
  }

  // A press on a format's count: the session writes what the format has not written, switching it on first when off
  // (Session.synch_format).
  async synch(format: string): Promise<void> {
    const generation = this.generation;
    await this.calls.attempt(`Writing the changes the ${format} has not written`, async () => this.accept(await this.sessionClient().synchFormat(format), generation));
  }

  // The stages and practices are read when they are missing, at once rather than at the next try, or their read under way
  // waited on; the graph filter is read when it is missing, or waited on while its read runs.
  async readMissing(): Promise<void> {
    if (!this.guidance) return void (await (this.stagesReading ?? this.stagesReads?.asked()));
    if (this.graphFilter !== null) return;
    await (this.filterReading ?? this.readGraphFilter(this.guidance.version, this.generation));
  }

  private sessionClient(): SessionClientGenerated {
    return new SessionClientGenerated(this.api, this.session);
  }

  // Reads the open session's stages and practices, waiting for the next change once they are read; kept as the read under
  // way until it ends (stagesReading).
  private readStages(generation: number): Promise<boolean> {
    const reading = this.calls.attempt(STAGES_READ, async () => {
      const session = this.sessionClient();
      this.accept(this.guidance ? await session.guidanceSelectionAfter(this.guidance.version, this.guidance.changes_mark, this.guidance.changes_at) : await session.guidanceSelection(), generation);
    }).finally(() => {
      if (this.stagesReading === reading) this.stagesReading = null;
    });
    this.stagesReading = reading;
    return reading;
  }

  // An answer older than the selection drawn is one a press has already moved past; one of the same version tells how
  // far each format has written after an edit, or which files changed since the last commit, so it is drawn. The graph
  // filter is read again for another version, or for other files named: other changed files while only the changes
  // show, or a file made or removed while the session's files show, since the filter names them, so a scenario added in
  // a new scenarios file is among the files shown (card e7d17b341253); an edit of a file already counted leaves it.
  private accept(answer: GuidanceSelectionData | null, generation: number): void {
    if (!answer || generation !== this.generation) return;
    const drawn = this.guidance;
    if (drawn && (answer.version < drawn.version || (answer.version === drawn.version && answer.changes_at === drawn.changes_at && answer.changes_mark === drawn.changes_mark))) return;
    this.guidance = answer;
    this.calls.changed();
    if (!drawn || answer.version !== drawn.version || namesOtherFiles(drawn, answer)) void this.readGraphFilter(answer.version, generation);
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
    await this.calls.attempt(FILTER_READ, async () => {
      const filter = await this.graphReads.filter();
      if (generation !== this.generation || version !== this.filterAskedFor) return;
      this.graphFilter = JSON.stringify(filter ?? null);
      this.graphCounted = (this.guidance?.rules ?? []).map((rules) => `${rules.key}:${rules.violation_count}`).join('\n');
    });
  }
}

// Whether the files the graph filter names may differ between the selection drawn and answer, of one version: while
// only the changes show, any other changed file; while the session's files show, a file made or removed since, which
// moves the count of files changed since the last commit; never while every file shows, since the filter names none.
function namesOtherFiles(drawn: GuidanceSelectionData, answer: GuidanceSelectionData): boolean {
  if (answer.files_shown === 'changes') return answer.changes_mark !== drawn.changes_mark;
  return answer.files_shown === 'session' && answer.change_count !== drawn.change_count;
}
