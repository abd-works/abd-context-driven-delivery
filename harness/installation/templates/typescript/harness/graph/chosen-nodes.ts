// The nodes a person chose on a page, in any of its panes, as the base keeps them for every app that shows them: each
// read from the session's graph with its own lines, the file it is written in named from the project as the page lists
// it (session.graph_source), kept by its place, read again when an edit changed it, and followed where a rename or a
// move put it, or let go once it was removed. Written once here, so no app reads, keeps or follows a chosen node itself;
// the page only says where the chosen nodes show and how its panes choose them (ChosenNodesPage).
import { reasonOf } from '../../cdd-page-failures';
import type { CddApi } from '../../cdd-shared';
import { ReadAgainOnAnswer, type PageSending, type SaidSending } from './drawn-edits';
import { ExplorerTrees } from './explorer-trees';
import { GraphClientGenerated, blankExplorerEntryData, type BatchAnsweredData, type ExplorerEntryData, type NodeData, type NodeSourceData, type RuleOnNodeData } from './graph';
import { ShownNodesFollowed, changesAtOrUnder } from './graph-changes-followed';
import type { NodeChanged } from './tree-reading';

const NO_SOURCE = 'The graph holds no source for this node. Load the graph again if it should.';
// How many files of a folder's node show open, and are read; the rest show their names, to press.
export const OPEN_PARTS = 10;

// Lines of a file, as the session answers a node's lines in it (its Range).
export type LinesOfFile = { path: string; start_line: number; end_line: number; content: string; anchor: string };

// Where a node stands: its practice and the path its tools name it by, as the change log tells an edit of it.
export type NodePlace = { practice: string; path: string };

// A node as a pane hands it over when it is pressed: its id and name, the rules it runs, the one pressed under it, if
// any, and the node as the pane holds it, which the Node Editor edits; a pane that holds no more than its id leaves it out,
// and gives where the node stands (place) when it knows, by which the node is followed when the graph no longer holds its
// id, as when a rename of it lands as it is pressed (card db4eb3ba1918).
export type PressedNode = { nodeId: string; name: string; rules: RuleOnNodeData[]; rule?: string; node?: NodeData; place?: NodePlace };

// The node a tree hands over when one of its entries is pressed: the node as the tree holds it, with the rules the graph
// sent with it and, when a rule under it was pressed, that rule. Every pane that draws a tree hands it over the same way.
export function pressedOf(node: NodeData, rules: RuleOnNodeData[], rule?: string): PressedNode {
  const pressed: PressedNode = { nodeId: node.node_id, name: node.name, rules, node };
  return rule === undefined ? pressed : { ...pressed, rule };
}

// A node chosen, one part of what the page shows for it: its id, name and rules, the rule chosen on it, the file the
// part shows (named from the project), its practice and the path its tools name it by, by which it is followed, its
// source as the graph answered it, the file as the page reads it for its comments and links (File, the session's),
// whether that read is out, and why it does not show.
export type ChosenNode<File> = { nodeId: string; name: string; rules: RuleOnNodeData[]; rule: string; path: string; practice: string; nodePath: string; source: NodeSourceData | null; file: File | null; isReadingFile: boolean; note: string };

// A node pressed in a pane: its id, and the path its tools name it by, empty when the pane handed over no more than its
// id, so a node removed above it leaves the pane's marks (nodeRemoved).
export type PressedPlace = { nodeId: string; nodePath: string };

// The node the Node Editor edits: its id and name, the node as the graph answered it, none until it is read, and, until
// then, where the pane that pressed it said it stands, by which it is followed.
export type EditedNode = { nodeId: string; name: string; node: NodeData | null; place: NodePlace | null };

// What the base keeps of the chosen nodes in the page's one store: the nodes, the one edited, the nodes pressed in each
// pane by the id it joins the project's windows with, and the parts collapsed to their names (partKeyOf).
export type ChosenState<File> = { nodes: ChosenNode<File>[]; edited: EditedNode | null; pressed: Record<string, PressedPlace[]>; collapsedFiles: string[] };

export interface ChosenStore<File> {
  readonly state: ChosenState<File>;
  change(change: (state: ChosenState<File>) => Partial<ChosenState<File>>): void;
  // Tells listener each time the state changes; answers what stops it.
  subscribe(listener: () => void): () => void;
}

// The reads of the session's graph a chosen node is read with (SessionGraphReads): its source, its files named from the
// project, and the lines a node of no lines of its own covers in each file listed.
export interface ChosenNodeReads {
  sourceOf(nodeId: string): Promise<NodeSourceData | null>;
  rangesOf(nodeId: string, paths: string[]): Promise<LinesOfFile[]>;
}

// What the page does around its chosen nodes: where they are kept and what its sending draws on them, the files it lists,
// how it shows them, opens a part and reads a file's comments and links, and how it tells a failure.
export interface ChosenNodesPage<File> {
  readonly store: ChosenStore<File>;
  readonly edits: PageSending<ExplorerTrees>;
  // The files the page lists, among which a node of no lines of its own shows the lines it covers.
  listedPaths(): string[];
  // The nodes whose whole file the page shows, marked while no node is chosen.
  wholeFileNodeIds(): string[];
  showNodesOnly(nodes: ChosenNode<File>[]): void;
  showViewer(): void;
  showEditor(): void;
  showLines(lines: { nodeId: string; lines: LinesOfFile }[]): Promise<void>;
  open(path: string): Promise<void>;
  isCollapsed(partKey: string): boolean;
  toggle(partKey: string): void;
  // The file at path for its comments and links; none when it does not read, which the page tells.
  fileOf(path: string): Promise<File | null>;
  // An edit the page sent was answered, before the chosen nodes weigh it.
  ownEditAnswered(answer: unknown): void;
  sendFix(prompt: string): Promise<void>;
  failed(reason: string, doing: string): void;
}

// What tells one part of a node from another: a folder's node shows one part for each file.
export const partKeyOf = (node: { nodeId: string; path: string }): string => `${node.nodeId}\n${node.path}`;

const placeOf = ({ node, place }: PressedNode): NodePlace | null => (node ? { practice: node.practice, path: node.path } : place ?? null);

const started = <File>(pressed: PressedNode): ChosenNode<File> => {
  const { nodeId, name, rules, rule = '' } = pressed;
  const { practice, path } = placeOf(pressed) ?? { practice: '', path: '' };
  return { nodeId, name, rules, rule, path: '', practice, nodePath: path, source: null, file: null, isReadingFile: true, note: '' };
};

// Lines of a file a folder's node covers, as a source of that node.
const sourceOfRange = <File>(node: ChosenNode<File>, range: LinesOfFile): NodeSourceData => ({
  node: { node_id: node.nodeId, name: node.name, type: '', type_label: '', removal_question: '', practice: '', path: '', file_named_by_tools: '', source: { file: range.path, start_line: range.start_line, end_line: range.end_line } },
  owner: '',
  files: [range.path],
  text: range.content,
  members: [],
  heading_folds: [],
  reaches: [],
  whole_part: null,
});

// A chosen node as an entry of a tree, so an edit's tree drawing, such as a rename's, is drawn on it as on a tree: its
// node as the graph answered it, else its id, name and path.
const entryOfChosen = <File>({ nodeId, name, nodePath, source }: ChosenNode<File>): ExplorerEntryData => {
  const blank = blankExplorerEntryData();
  const node = source?.node ?? { ...blank.node, node_id: nodeId, name, path: nodePath };
  return { ...blank, node: { ...node, name }, label: name };
};

// The chosen nodes of a page, in the order they were pressed: the one place the page keeps them, which every pane marks
// and the Content Viewer shows, each with its own lines and rules. A node shows once the graph answers its lines and the
// page its file, which says whether the lines render and holds their comments and links. A node no file's lines hold,
// such as a folder, shows the lines it covers in each file listed, the first OPEN_PARTS open and read.
export class ChosenNodes<File> {
  protected readonly graph: GraphClientGenerated;
  // How the Node Editor sends an edit: through the page's one sending, drawn at once on every pane of the page, the
  // chosen nodes included, and said Saving, Saved, or why it was not saved, in the Node Editor.
  readonly editorSending: SaidSending<ExplorerTrees>;
  // How the Content Viewer sends an edit of a chosen node, through the same sending, said in the Content Viewer.
  readonly viewerSending: SaidSending<ExplorerTrees>;
  // The edits the page sent and the graph has not answered yet, drawn on the chosen nodes (shown).
  readonly #edits: ReadAgainOnAnswer<ExplorerTrees>;
  // The chosen nodes and the node the Node Editor edits, followed by their places through edits made elsewhere.
  readonly #following: ShownNodesFollowed;

  constructor(
    protected readonly page: ChosenNodesPage<File>,
    readonly api: CddApi,
    private readonly reads: ChosenNodeReads,
  ) {
    this.graph = new GraphClientGenerated(api);
    const changed = () => page.store.change(() => ({}));
    this.editorSending = page.edits.saidBy(changed);
    this.viewerSending = page.edits.saidBy(changed);
    this.#edits = new ReadAgainOnAnswer(page.edits, changed, (answer) => this.#readAfter(answer));
    this.#following = new ShownNodesFollowed(this.graph, {
      moved: (nodeId, node) => this.nodeChanged(nodeId, node),
      removed: (nodeId, path) => this.nodeRemoved({ node_id: nodeId, path }),
      failed: (nodeId, failure) => this.#tell(nodeId, failure),
    });
  }

  get store(): ChosenStore<File> {
    return this.page.store;
  }

  get all(): ChosenNode<File>[] {
    return this.page.store.state.nodes;
  }

  // The node chosen last in any pane of the page, which the Node Editor edits; none until one is chosen.
  get edited(): EditedNode | null {
    return this.page.store.state.edited;
  }

  // Whether an edit the page sent is still drawn, its answer not come yet.
  get isSaving(): boolean {
    return this.#edits.drawings.length > 0;
  }

  // The chosen nodes' ids, which every pane marks; while a node's whole file shows, that node's.
  get ids(): string[] {
    const { nodes } = this.page.store.state;
    return [...new Set(nodes.length ? nodes.map((node) => node.nodeId) : this.page.wholeFileNodeIds())];
  }

  // The chosen nodes as the Content Viewer shows them: each edit sent and not answered yet drawn on them, so a node
  // renamed shows its new name at once and a node removed goes, each named by the path the page's record of places
  // names it by now (NodePlaces), as every pane of the page names a node.
  get shown(): ChosenNode<File>[] {
    const places = this.page.edits.places;
    const named = this.all.map((node) => ({ ...node, nodePath: node.nodePath && places.pathNow(node.nodePath) }));
    if (!this.#edits.drawings.length) return named;
    const drawn = this.#edits.drawings.reduce((trees, drawing) => drawing(trees), new ExplorerTrees(named.map(entryOfChosen)));
    return named.flatMap((node) => {
      const now = drawn.nodeOf(node.nodeId);
      return now ? [{ ...node, name: now.name, nodePath: now.path }] : [];
    });
  }

  // Chooses the node pressed, alone or, with also, after those already chosen, and shows it.
  async choose(pressed: PressedNode, also = false): Promise<void> {
    const kept = also ? this.all.filter((node) => node.nodeId !== pressed.nodeId) : [];
    const before = this.all.filter((node) => node.nodeId === pressed.nodeId && node.source);
    // A node chosen already keeps its lines on show while they are read again.
    const parts = before.length ? before.map((node) => ({ ...node, rules: pressed.rules, rule: pressed.rule ?? '' })) : [started<File>(pressed)];
    this.page.showNodesOnly([...kept, ...parts]);
    this.page.showViewer();
    await this.#read(pressed.nodeId);
  }

  // Chooses the nodes nodeIds another window chose, unless they are chosen already.
  async chooseAll(nodeIds: string[]): Promise<void> {
    if (nodeIds.join('\n') === this.ids.join('\n')) return;
    this.page.showNodesOnly(nodeIds.map((nodeId) => started<File>({ nodeId, name: '', rules: [] })));
    await Promise.all(nodeIds.map((nodeId) => this.#read(nodeId)));
  }

  // The nodes pressed in the pane that joins the project's windows as pane, in the order pressed, which it marks while it
  // drives no Content Viewer.
  pressedIn(pane: string): PressedPlace[] {
    return this.page.store.state.pressed[pane] ?? [];
  }

  // A node pressed in pane, alone or, with also, after those pressed there before, each once: what the pane marks now.
  press(pane: string, pressed: PressedNode, also = false): PressedPlace[] {
    const before = also ? this.pressedIn(pane).filter((place) => place.nodeId !== pressed.nodeId) : [];
    const places = [...before, { nodeId: pressed.nodeId, nodePath: placeOf(pressed)?.path ?? '' }];
    this.page.store.change(({ pressed: inPanes }) => ({ pressed: { ...inPanes, [pane]: places } }));
    return places;
  }

  // The nodes nodeIds another pane of the page selected, marked in pane, which follows it and chooses none, so it says
  // nothing back; their paths are not known.
  markIn(pane: string, nodeIds: string[]): void {
    this.page.store.change(({ pressed }) => ({ pressed: { ...pressed, [pane]: nodeIds.map((nodeId) => ({ nodeId, nodePath: '' })) } }));
  }

  // The node pressed becomes the one the Node Editor edits. A pane that handed over no more than its id leaves the node
  // to be read from the graph; one the graph no longer holds by that id is read where the pane said it stands, and,
  // when the graph holds it there no more either, as when a rename of it landed as it was pressed, followed from there
  // by the edit the change log tells (card db4eb3ba1918). One pressed with no place is let go, so the Node Editor never
  // says it is reading it for ever. The node edited already, pressed again by its id alone, as a double-click in the
  // Story UI presses it twice, is kept as it is, never read again: a rename made as it was pressed has the read find it
  // at a path that is gone, while the edits followed take it there.
  chooseToEdit(pressed: PressedNode): void {
    const { nodeId, name, node } = pressed;
    if (!node && this.edited?.nodeId === nodeId && this.edited.node) return;
    this.page.store.change(() => ({ edited: { nodeId, name, node: node ?? null, place: node ? null : placeOf(pressed) } }));
    if (!node) void this.#readToEdit(nodeId);
  }

  // The chosen nodes read again, as when a comment on one was kept, or the change log names one of them.
  async readAgain(): Promise<void> {
    await Promise.all(this.ids.map((nodeId) => this.#read(nodeId)));
  }

  // The node nodeId as an edit changed it, such as a rename, which gives it another name and id: the Node Editor edits it
  // as the graph answered it, and the chosen and pressed nodes take its new id and name, by which they are read and
  // marked. Their paths stay as pressed or read: each is named where it is now by the page's record of places.
  nodeChanged(nodeId: string, node: NodeData): void {
    const now = (place: PressedPlace): PressedPlace => (place.nodeId === nodeId ? { ...place, nodeId: node.node_id } : place);
    this.page.store.change(({ edited, nodes, pressed }) => ({
      edited: edited?.nodeId === nodeId ? { nodeId: node.node_id, name: node.name, node, place: null } : edited,
      nodes: nodes.map((each) => (each.nodeId === nodeId ? { ...each, nodeId: node.node_id, name: node.name, practice: node.practice } : each)),
      pressed: Object.fromEntries(Object.entries(pressed).map(([window, places]) => [window, places.map(now)])),
    }));
  }

  // The node an edit removed, with every node under it: the Node Editor edits none of them, and no pane shows or marks
  // them, a node still being read included. A node is under it when its path, named where the page's record of places
  // names it now, starts with the removed node's, so a node under one renamed since it was pressed goes too.
  nodeRemoved(removed: Pick<NodeData, 'node_id' | 'path'>): void {
    const places = this.page.edits.places;
    const gone = removed.path && places.pathNow(removed.path);
    const isGone = (nodeId: string, path = '') => nodeId === removed.node_id || (!!gone && !!path && places.pathNow(path).startsWith(`${gone}/`));
    this.page.store.change(({ edited, nodes, pressed }) => ({
      edited: edited && isGone(edited.nodeId, edited.node?.path ?? edited.place?.path) ? null : edited,
      nodes: nodes.filter((each) => !isGone(each.nodeId, each.nodePath)),
      pressed: Object.fromEntries(Object.entries(pressed).map(([window, held]) => [window, held.filter((place) => !isGone(place.nodeId, place.nodePath))])),
    }));
  }

  // The chosen nodes and the node the Node Editor edits as edits made elsewhere, such as a chat's, left them, followed by
  // their places (ShownNodesFollowed): a node moved takes the id and name the graph gives it where it stands now; a node
  // removed is let go, as an edit of the page's own that removed it is. With placesUnsure, as after the cdd server started
  // again, when the change log could not say every edit, each is looked for where it stands too, and let go when the
  // graph holds it there no more, so none is read again at a path that is gone (card db4eb3ba1918).
  async followed(changed: readonly NodeChanged[], placesUnsure = false): Promise<void> {
    const edited = this.#editedPlace();
    const shown = [...this.all.map((node) => ({ nodeId: node.nodeId, practice: node.practice, path: node.nodePath })), ...(edited ? [edited] : [])];
    await this.#following.followed(shown, changed, placesUnsure);
  }

  // Whether changed, an edit the change log tells, is of a chosen node or a node under one, or of the node the Node
  // Editor edits or a node under it, before the edit or after it, so the page follows them through it. Each counts by
  // where it stands, whether its lines were read or not: one chosen by its id as a rename of it landed holds no lines,
  // and only the place its pane handed over says where it is (card db4eb3ba1918).
  isChangedBy(changed: NodeChanged): boolean {
    const edited = this.#editedPlace();
    if (edited && changesAtOrUnder(changed, edited.practice, edited.path)) return true;
    return this.all.some((node) => !!node.practice && !!node.nodePath && changesAtOrUnder(changed, node.practice, node.nodePath));
  }

  // Where the node the Node Editor edits stands: as the graph answered it, else as the pane that pressed it said.
  #editedPlace(): { nodeId: string; practice: string; path: string } | null {
    const edited = this.edited;
    const place = edited?.node ? { practice: edited.node.practice, path: edited.node.path } : edited?.place;
    return edited && place ? { nodeId: edited.nodeId, ...place } : null;
  }

  // The files that hold the nodes nodeIds, as the page lists them: each node's own file, or, for a node of no lines of
  // its own, such as a folder's, every file listed whose lines it covers. A node that does not read is told.
  async filesOf(nodeIds: string[]): Promise<string[]> {
    const held = await Promise.all(nodeIds.map((nodeId) => this.#filesHolding(nodeId)));
    return [...new Set(held.flat())];
  }

  // Chooses the rule called slug on the node nodeId, whose broken places show and can be fixed.
  chooseRule(nodeId: string, slug: string): void {
    this.#change(nodeId, (node) => ({ ...node, rule: slug }));
  }

  // Takes the rules of each chosen node as a tree read again holds them; a node the tree does not hold keeps its own,
  // and one that holds them already is left as it is, with no change told.
  acceptRules(rulesOf: (nodeId: string) => RuleOnNodeData[] | null): void {
    for (const nodeId of this.ids) {
      const rules = rulesOf(nodeId);
      const held = this.all.find((node) => node.nodeId === nodeId);
      if (rules && held && held.rules !== rules) this.#change(nodeId, (node) => ({ ...node, rules }));
    }
  }

  // The other files the node is written in, one for each format beside the one shown.
  othersOf({ path, source }: ChosenNode<File>): string[] {
    return (source?.files ?? []).filter((file) => file !== path);
  }

  // The whole file of a chosen node, with its lines in view.
  async openWholeFile({ nodeId, path, source }: ChosenNode<File>): Promise<void> {
    const lines = source?.node.source;
    if (lines) await this.page.showLines([{ nodeId, lines: { path, start_line: lines.start_line, end_line: lines.end_line, content: '', anchor: '' } }]);
  }

  // Another file the node is written in, named from the project, such as the story test of a scenario its markdown
  // writes, with the node's lines in view.
  async openOther({ nodeId, name }: ChosenNode<File>, file: string): Promise<void> {
    try {
      const ranges = await this.reads.rangesOf(nodeId, [file]);
      if (ranges.length) return await this.page.showLines(ranges.map((lines) => ({ nodeId, lines })));
      await this.page.open(file);
    } catch (failure) {
      this.page.failed(`${file} did not open at ${name}: ${reasonOf(failure)}`, 'Opening another file of a node');
    }
  }

  // Collapses a node's part to its name or opens it again, reading its file when it was not read yet.
  togglePart(node: ChosenNode<File>): void {
    this.page.toggle(partKeyOf(node));
    if (!node.file && node.path) void this.#readFile(node.path);
  }

  // Fix this one on a rule a chosen node breaks: the fix Python writes from the node and the rule goes to the page's
  // chat; whether it was sent.
  async fix(nodeId: string, rule: string): Promise<boolean> {
    const doing = `Fix this one, on ${rule} in the Content Viewer`;
    try {
      const prompt = await this.graph.correctionPrompt(nodeId, rule);
      if (!prompt) {
        this.page.failed(`The graph holds no fix for ${rule} on this node: load the graph again if it should.`, doing);
        return false;
      }
      await this.page.sendFix(prompt);
      return true;
    } catch (failure) {
      this.page.failed(`The fix for ${rule} was not sent: ${reasonOf(failure)}`, doing);
      return false;
    }
  }

  // What the chosen nodes do once an edit from any pane answers: read again when the answer changed one of them, once
  // their pane has given the node as it is now or let it go, and not for an edit of nodes none of them is. Saved is said
  // as the edit answers, so a read again that is slow or fails never holds it back: that read tells its own failure.
  #readAfter(answer: unknown): Promise<unknown> | null {
    this.page.ownEditAnswered(answer);
    if (!this.#changedBy(answer)) return null;
    return this.readAgain().catch((failure: unknown) => this.page.failed(`The chosen nodes were not read again: ${reasonOf(failure)}`, 'Reading the chosen nodes again after an edit'));
  }

  // Whether answer, an edit's answer through graph.batch, changed a chosen node or the node the Node Editor edits: it
  // changed or made a node one of them is, or is under, or wrote a file a chosen node is written in, whose lines it may
  // have moved. The batch names the files it wrote from the project, as the session names a chosen node's files
  // (graph_files_named_alike_spec.py). The edited node is followed by its id and path alone: its fields, not its lines,
  // show, and its tools name its file from the session's own checkout, which in a ticket's worktree is not the project.
  #changedBy(answer: unknown): boolean {
    const batch = answer as Partial<BatchAnsweredData> | null;
    if (!batch?.edits) return false;
    const places = this.page.edits.places;
    const touched = batch.edits.flatMap((edit) => [...edit.made, ...edit.changed]).map(({ entry }) => entry.node);
    const written = new Set(batch.files_written ?? []);
    const edited = this.edited?.node;
    const shown = [...this.all.map((node) => ({ nodeId: node.nodeId, path: node.nodePath, files: node.source?.files ?? [node.path] })), ...(edited ? [{ nodeId: edited.node_id, path: edited.path, files: [] }] : [])];
    return shown.some(({ nodeId, path, files }) => {
      const now = path && places.pathNow(path);
      return touched.some((each) => each.node_id === nodeId || (!!now && !!each.path && (now === each.path || now.startsWith(`${each.path}/`)))) || files.some((file) => written.has(file));
    });
  }

  async #filesHolding(nodeId: string): Promise<string[]> {
    try {
      const source = await this.reads.sourceOf(nodeId);
      const own = source?.node.source && source.node.source.file !== '.' ? source.files[0] : undefined;
      if (own) return [own];
      return (await this.reads.rangesOf(nodeId, this.page.listedPaths())).map((range) => range.path);
    } catch (failure) {
      this.page.failed(`The file that holds a node the File Explorer follows did not read: ${reasonOf(failure)}`, `Finding the file of ${nodeId}`);
      return [];
    }
  }

  async #readToEdit(nodeId: string): Promise<void> {
    try {
      const node = (await this.reads.sourceOf(nodeId))?.node ?? (await this.#atPlace(this.edited?.place))?.node;
      const edited = this.edited;
      if (edited?.nodeId !== nodeId) return;
      if (node) this.page.store.change(() => ({ edited: { nodeId: node.node_id, name: node.name, node, place: null } }));
      else if (!edited.place) this.page.store.change(() => ({ edited: null }));
    } catch (failure) {
      this.page.failed(`The node to edit did not read: ${reasonOf(failure)}`, `Reading ${nodeId} for the Node Editor`);
    }
  }

  // Reads the lines of the node nodeId from the session's graph, its file named from the project, then that file's
  // comments and links.
  async #read(nodeId: string): Promise<void> {
    try {
      const source = await this.reads.sourceOf(nodeId);
      const path = source?.files[0];
      if (!source) return await this.#readAtPlace(nodeId);
      if (!source.text || !source.node.source || !path) return await this.#readBelow(nodeId);
      this.#change(nodeId, (node) => ({ ...node, name: source.node.name, path, practice: source.node.practice || node.practice, nodePath: source.node.path || node.nodePath, source, note: '' }));
      await this.#readFile(path);
    } catch (failure) {
      this.#tell(nodeId, failure);
    }
  }

  // A chosen node the graph no longer holds by its id, read where its pane said it stands, as the page's record of
  // places names it now: found there, it takes the id the graph holds it by and is read by that; not found, as when a
  // rename of it landed as it was pressed, it shows why and waits for the change log to tell where the edit put it.
  async #readAtPlace(nodeId: string): Promise<void> {
    const held = this.all.find((node) => node.nodeId === nodeId);
    const found = (await this.#atPlace(held && { practice: held.practice, path: held.nodePath }))?.node;
    if (!found || found.node_id === nodeId) return await this.#readBelow(nodeId);
    this.nodeChanged(nodeId, found);
    await this.#read(found.node_id);
  }

  // The node the graph holds where place says, named where the page's record of places names it now; none without one.
  async #atPlace(place: NodePlace | null | undefined): Promise<NodeSourceData | null> {
    if (!place?.practice || !place.path) return null;
    return await this.graph.sourceAt(place.practice, this.page.edits.places.pathNow(place.path));
  }

  // The lines a node of no lines of its own covers, in each file listed: one part for each file, in the node's place.
  async #readBelow(nodeId: string): Promise<void> {
    const ranges = await this.reads.rangesOf(nodeId, this.page.listedPaths());
    if (!ranges.length) return this.#change(nodeId, (node) => (node.source ? node : { ...node, note: NO_SOURCE }));
    const closed = ranges.slice(OPEN_PARTS).map((range) => range.path);
    this.page.store.change(({ nodes, collapsedFiles }) => {
      const at = nodes.findIndex((node) => node.nodeId === nodeId);
      const node = nodes[at];
      if (!node) return {};
      const shown = nodes.filter((each) => each.nodeId === nodeId);
      const parts = ranges.map((range) => ({ ...node, path: range.path, source: sourceOfRange(node, range), file: shown.find((each) => each.path === range.path)?.file ?? null, note: '' }));
      // Read again, the parts stay open or collapsed as the person left them.
      const isFirstRead = !shown.some((each) => each.source);
      const collapsed = isFirstRead ? parts.filter((part) => closed.includes(part.path)).map(partKeyOf) : [];
      return { collapsedFiles: [...new Set([...collapsedFiles, ...collapsed])], nodes: [...nodes.slice(0, at), ...parts, ...nodes.slice(at).filter((each) => each.nodeId !== nodeId)] };
    });
    await Promise.all(this.all.filter((node) => node.nodeId === nodeId && !this.page.isCollapsed(partKeyOf(node))).map((node) => this.#readFile(node.path)));
  }

  // The file at path as the page reads it, for its comments, the chat's changes and its links; a file that does not read
  // leaves the node's lines on show.
  async #readFile(path: string): Promise<void> {
    const file = await this.page.fileOf(path);
    this.#ofFile(path, (node) => (file ? { ...node, file, isReadingFile: false } : { ...node, isReadingFile: false }));
  }

  #ofFile(path: string, change: (node: ChosenNode<File>) => ChosenNode<File>): void {
    this.page.store.change(({ nodes }) => ({ nodes: nodes.map((node) => (node.path === path ? change(node) : node)) }));
  }

  #tell(nodeId: string, failure: unknown): void {
    this.#change(nodeId, (node) => ({ ...node, note: `${node.name || 'The node'} did not open: ${reasonOf(failure)}` }));
    this.page.failed(`A chosen node did not open: ${reasonOf(failure)}`, `Showing ${nodeId} in the Content Viewer`);
  }

  // A node no longer chosen when its answer arrives changes nothing.
  #change(nodeId: string, change: (node: ChosenNode<File>) => ChosenNode<File>): void {
    if (!this.all.some((node) => node.nodeId === nodeId)) return;
    this.page.store.change(({ nodes }) => ({ nodes: nodes.map((node) => (node.nodeId === nodeId ? change(node) : node)) }));
  }
}
