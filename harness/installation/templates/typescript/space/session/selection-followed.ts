// The open session's guidance selection as every page follows it, written once here beside the session's generated
// client, so no app follows it, reads its graph filter or counts its rules itself (card b4ff53a63098, step 5 (b)).
import type { CddApi } from '../../cdd-shared';
import { ReadInTurn } from '../../cdd-browser-api';
import { SessionGraphReads } from '../../harness/graph/session-graph-reads';
import { FormatsClientGenerated, type FormatsData } from '../../harness/guidance/formats';
import { PracticeClientGenerated, type PracticeData } from '../../harness/guidance/practice';
import { SessionStageClientGenerated, type SessionStageData } from '../../harness/guidance/session-stage';
import { FilesFilterClientGenerated, type FilesFilterData } from './practices/files-filter';
import { SessionRulesChosenClientGenerated, type SessionRulesChosenData } from './practices/session-rules-chosen';
import { SessionClientGenerated, type GuidanceSelectionData, type SessionData } from './session';

// What a press changes: a stage (SessionStage), a practice (Practice), a format group or the master format (Formats),
// the files every pane shows (FilesFilter), or whether rules are counted and Cross-file (SessionRulesChosen).
export type SelectionPart = 'stage' | 'practice' | 'format' | 'master' | 'files' | 'cross_file' | 'rules_counted';

// A resource a press answers, as the press left it.
type Pressed =
  | { part: 'stage'; answer: SessionStageData }
  | { part: 'practice'; answer: PracticeData }
  | { part: 'formats'; answer: FormatsData }
  | { part: 'files'; answer: FilesFilterData }
  | { part: 'rules'; answer: SessionRulesChosenData };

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
    return this.guidance?.practices.filter((practice) => practice.enabled).map((practice) => practice.name).join(',') ?? null;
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

  // A press on a stage, practice, format group, the master format, the files shown, Cross-file or Rules, sent to the
  // resource it changes the other way from the selection drawn. The session decides what it changes: a format group is
  // chosen alone, in place of the others, while a pane other than the File Explorer is the parent (Formats.enable,
  // PaneLayout.chooses_one_format), so a parent chosen in another window or by a chat counts. The resource's answer is
  // drawn into the selection at once; the waiting read draws the rest, such as the fidelities a stage covers, at the
  // version the press raised.
  async toggle(part: SelectionPart, name: string): Promise<void> {
    const generation = this.generation;
    await this.calls.attempt(`Changing the ${part} ${name}`, async () => this.drawPressed(await this.press(part, name), generation));
  }

  // A press on a format's count: the session writes what the format has not written, switching it on first when off
  // (Formats.synch).
  async synch(format: string): Promise<void> {
    const generation = this.generation;
    await this.calls.attempt(`Writing the changes the ${format} has not written`, async () => this.drawPressed(await this.answered('formats', this.formats().synch(format)), generation));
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

  // The session's session.json, which names it to every resource a press changes.
  private get sessionFile(): string {
    return this.session?.session_file ?? '';
  }

  private formats(): FormatsClientGenerated {
    return FormatsClientGenerated.named(this.api, this.sessionFile);
  }

  private rules(): SessionRulesChosenClientGenerated {
    return SessionRulesChosenClientGenerated.named(this.api, this.sessionFile);
  }

  // Sends a press of part to the resource it changes, turned the other way from the selection drawn.
  private press(part: SelectionPart, name: string): Promise<Pressed | null> {
    const drawn = this.guidance;
    if (part === 'stage') return this.answered('stage', SessionStageClientGenerated.named(this.api, this.sessionFile, name).enable(!drawn?.stages.some((stage) => stage.name === name && stage.enabled)));
    if (part === 'practice') return this.answered('practice', PracticeClientGenerated.named(this.api, this.sessionFile, name).enable(!drawn?.practices.some((practice) => practice.name === name && practice.enabled)));
    if (part === 'format') return this.answered('formats', this.formats().enable(name, !drawn?.formats.enabled.includes(name)));
    if (part === 'master') return this.answered('formats', this.formats().makeMaster(name));
    if (part === 'files') return this.answered('files', FilesFilterClientGenerated.named(this.api, this.sessionFile).show(name));
    if (part === 'cross_file') return this.answered('rules', this.rules().turnCrossFileOn(!drawn?.is_cross_file));
    return this.answered('rules', this.rules().count(!drawn?.are_rules_counted));
  }

  private async answered<Part extends Pressed['part']>(part: Part, call: Promise<{ toJSON(): Extract<Pressed, { part: Part }>['answer'] } | null>): Promise<Pressed | null> {
    const client = await call;
    return client ? ({ part, answer: client.toJSON() } as Pressed) : null;
  }

  // Draws the resource a press answered into the selection drawn, at the version drawn, so the waiting read's answer at
  // the version the press raised is drawn after it.
  private drawPressed(pressed: Pressed | null, generation: number): void {
    const drawn = this.guidance;
    if (!pressed || !drawn || generation !== this.generation) return;
    this.guidance = withPressed(drawn, pressed);
    this.calls.changed();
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

// The selection drawn with the resource a press answered in place of what it showed of it.
function withPressed(drawn: GuidanceSelectionData, { part, answer }: Pressed): GuidanceSelectionData {
  if (part === 'stage') return { ...drawn, stages: drawn.stages.map((stage) => (stage.name === answer.name ? answer : stage)) };
  if (part === 'practice') return { ...drawn, practices: drawn.practices.map((practice) => (practice.name === answer.name ? answer : practice)) };
  if (part === 'formats') return { ...drawn, formats: answer };
  if (part === 'files') return { ...drawn, files_shown: answer.value };
  return { ...drawn, rules: answer.shown, is_cross_file: answer.is_cross_file, are_rules_counted: answer.are_counted };
}

// Whether the files the graph filter names may differ between the selection drawn and answer, of one version: while
// only the changes show, any other changed file; while the session's files show, a file made or removed since, which
// moves the count of files changed since the last commit; never while every file shows, since the filter names none.
function namesOtherFiles(drawn: GuidanceSelectionData, answer: GuidanceSelectionData): boolean {
  if (answer.files_shown === 'changes') return answer.changes_mark !== drawn.changes_mark;
  return answer.files_shown === 'session' && answer.change_count !== drawn.change_count;
}
