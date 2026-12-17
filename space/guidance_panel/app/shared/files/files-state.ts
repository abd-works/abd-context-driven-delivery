import type { Saving } from '@cdd/harness/graph/drawn-edits'
import type { NodeData, NodeSourceData, RuleOnNodeData } from '@cdd/harness/graph/graph'
import type { ReportData } from '@cdd/space/kanban/ticket'
import type { ExplorerEntryData, FileEntryData, GuidanceSelectionData, RangeData, SessionFileData } from '@cdd/space/session/session'

import type { ShownFailure } from './failure-fixes'

// One fidelity's files as the session answers them, each saying whether the page lists it.

// A node a person chose, as the Content Viewer shows it: its own lines (source), the rules it runs with the one pressed,
// the file they sit in as the page lists it, that file as the session answers it for its form, its comments and its links,
// none until read (isReadingFile) or when it did not read, and why no lines show, when none do. A node that covers lines of several files, such as a folder's, is one of
// these for each file. nodePath is the path its tools name it by, from the press or, once read, the graph, so a node
// removed above it takes it away while it is still read (ChosenNodes.nodeRemoved); empty while neither has said it.
export type ChosenNode = { nodeId: string; name: string; rules: RuleOnNodeData[]; rule: string; path: string; nodePath: string; source: NodeSourceData | null; file: SessionFileData | null; isReadingFile: boolean; note: string }

// A node pressed in a pane: its id, and the path its tools name it by, empty when the pane handed over no more than its
// id, so a node removed above it leaves the pane's marks (ChosenNodes.nodeRemoved).
export type PressedPlace = { nodeId: string; nodePath: string }

// The node the Node Editor edits: its id and name, and the node as the graph answered it, none until it is read.
export type EditedNode = { nodeId: string; name: string; node: NodeData | null }

// Lines of a whole file the page was asked to show, with the node they are of, and whether they are a violation's, which
// only the source view marks.
export type SelectedNode = { nodeId: string; lines: RangeData; isViolation?: boolean }

// The file a link opened beside the open file: its path, the heading anchor the link names, none for the whole file,
// the lines of that section, which a file with no rendered form shows in its source view, and the file as the session
// answers it, none until read.
export type LinkedFileState = { path: string; anchor: string; lines: { start: number; end: number }[]; file: SessionFileData | null }

// The graph view of the file bar: the practice trees of the session's graph holding only the nodes of the files the bar
// lists, read for those files (readFor names them), with the branches a person opened read into them and every edit
// sent drawn on them, the nodes open, the lines asked for in the whole files open (selected), the cdd server's progress
// reports while a read is under way, whether it failed, and what the pane says of the edits sent (saving).
export type FilesGraphState = {
  trees: ExplorerEntryData[] | null
  readFor: string
  openNodes: string[]
  selected: SelectedNode[]
  log: string[]
  isReading: boolean
  saving: Saving
}

export const NO_GRAPH: FilesGraphState = { trees: null, readFor: '', openNodes: [], selected: [], log: [], isReading: false, saving: { state: 'idle' } }

// Which files the page lists, as the session's guidance selection keeps it (files_shown) for every pane: all, every file
// in the session's folders; session, every file of the stages, practices and formats on; changes, those changed since
// the last commit.
export type FilesScope = GuidanceSelectionData['files_shown']

// What the page draws: the session's practices with their toggles, the files its link names, the one open, and what went wrong. The open file is the session's
// answer itself (text, comments, folds, violations, changes), never a copy kept beside it.
export type FilesState = {
  // The session's guidance selection as last drawn: its stages, practices and formats, the chat bar's buttons' too.
  guidance: GuidanceSelectionData | null
  // Where the files are, as the header shows it: the repository, the branch, and the session's folder.
  place: string
  // What the page lists: All files, every file in the session's folders whatever is selected; or of the files its
  // stages, practices and formats select: This session, those the session's branch changed against main; or All session
  // files, every one under the session's workpath, older work included.
  scope: FilesScope
  // Every file in the session's folders, as the session answers them for All files; none until read.
  everyFile: FileEntryData[] | null
  // The rules the reports find broken in the file or folder the file menu displayed the violations of; none while none
  // is displayed.
  violations: { path: string; report: ReportData } | null
  // Every file under the session's workpath, each with its format and the fidelities it belongs to; none until read.
  workpathFiles: FileEntryData[] | null
  // The formats chosen that left out a file the page would list, as the session answered with the list; none when no
  // format left one out, so the empty list says why.
  hiddenByFormats: string[]
  entries: FileEntryData[]
  isListing: boolean
  // What a change of the selection is filtering the files by while the session answers and the list is read again,
  // such as markdown; empty while nothing is being filtered.
  filtering: string
  openPath: string
  file: SessionFileData | null
  // Whether the open file shows its source alone while the session reads its folds from the session's graph, which a
  // session with no saved graph reads first, minutes on a large repository; the source needs no graph.
  isReadingFolds: boolean
  // The heading the open file is shown at: the one a link named when the file it opened beside became the open file.
  openAnchor: string
  // The file a link followed from either file opened beside the open file; at most one, so the next link replaces it.
  linked: LinkedFileState | null
  // The nodes a person chose, in the order they chose them, which the Content Viewer shows in place of a whole file;
  // none while a file shows whole (chosen-nodes.ts).
  nodes: ChosenNode[]
  // The nodes pressed in each pane, by the id it joins the project's windows with, which that pane marks while it does
  // not drive the Content Viewer (ChosenNodes.markedIn).
  pressed: Record<string, PressedPlace[]>
  // The files that hold what the pane of this page the File Explorer follows selected, such as the story map of a story
  // the Knowledge Graph app chose, which the File Explorer marks while it follows; none once a file is opened in it.
  followedFiles: string[]
  // The node chosen last in any pane, which the Node Editor edits; none until a person chooses one (chosen-nodes.ts).
  edited: EditedNode | null
  // The other files open beside the first, each holding lines asked for, such as a fold-out's; none otherwise.
  moreFiles: SessionFileData[]
  // The open files and chosen nodes a person collapsed to their names, by the keys OpenFiles gives them.
  collapsedFiles: string[]
  // What the lines of each open file reach, by the file's path, which its calls open in place from (file-members.ts).
  members: Record<string, NodeSourceData[]>
  graph: FilesGraphState
  problem: string
  // Every failure the page met and still shows, each with its Fix button, until a person dismisses it.
  failures: ShownFailure[]
  // That a newer build of the page's server answers, so the page runs older code and must be reloaded; '' until one does.
  serverUpdated: string
  toasts: string[]
  // The file or folder a person right-clicked and where, whose menu shows there; none while no menu shows.
  // While it asks to confirm a delete, isConfirmingDelete.
  menu: { path: string; x: number; y: number; isConfirmingDelete?: boolean } | null
  // Each folder a person opened (true) or closed (false), by its path, kept whatever the filters list; a folder not in
  // it is closed. Its width is what the person dragged it to, in pixels.
  fileBar: { isOpen: boolean; view: 'list' | 'folders' | 'graph'; openFolders: Record<string, boolean>; width: number }
}

// How wide the file bar may be dragged, in pixels: narrow enough to give the open file the page, wide enough for deep
// folders, and where it starts.
export const FILE_BAR_WIDTH = { narrowest: 160, usual: 288, widest: 900 }

export const NO_FILES: FilesState = {
  guidance: null,
  place: '',
  scope: 'session',
  everyFile: null,
  violations: null,
  workpathFiles: null,
  hiddenByFormats: [],
  entries: [],
  isListing: true,
  filtering: '',
  openPath: '',
  file: null,
  isReadingFolds: false,
  openAnchor: '',
  linked: null,
  nodes: [],
  pressed: {},
  followedFiles: [],
  edited: null,
  moreFiles: [],
  collapsedFiles: [],
  members: {},
  graph: NO_GRAPH,
  problem: '',
  failures: [],
  serverUpdated: '',
  toasts: [],
  menu: null,
  fileBar: { isOpen: true, view: 'folders', openFolders: {}, width: FILE_BAR_WIDTH.usual },
}

// A change to the state, applied by the store that holds it.
export type FilesChange = (state: FilesState) => Partial<FilesState>

// The one place the page's state is held and changed; a view subscribes and reads it whole.
export class FilesStore {
  private current: FilesState = NO_FILES
  private readonly listeners = new Set<() => void>()

  get state(): FilesState {
    return this.current
  }

  change(change: FilesChange): void {
    this.current = { ...this.current, ...change(this.current) }
    for (const listener of this.listeners) listener()
  }

  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener)
    return () => {
      this.listeners.delete(listener)
    }
  }
}
