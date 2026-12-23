import type { RequiredFidelity } from '../board/column-client'
import type { BacklogItemData } from '../../../../web/generated/backlog-item'
import type { BoardData, HelpData } from '../../../../web/generated/board'
import type { FormatChoiceData } from '../../../../web/generated/ticket'
import type { FidelityProgressData } from '../../../../web/generated/fidelity-progress'
import type { AreaNodeData, SessionFileData } from '../../../../../session/web/generated/session'

import type { ChatData, ChatMessageData } from '../../../../../../harness/chat/web/generated/chat'
import type { GivenBot } from './bot-tag'
import type { FidelityProgressClient } from '../ticket/fidelity-progress-client'
import type { ReportClient } from '../ticket/report-client'
import type { ColumnClient } from '../board/column-client'
import type { TicketClient } from '../ticket/ticket-client'

export type Toast = { id: number; text: string; isFailure: boolean }
export type Region = 'board' | 'details'
export type BacklogDraft = { isOpen: boolean; title: string; text: string }
// What the Delete dialog asks about: the name it shows, the question it asks, and the delete that runs once the person says yes.
export type Deletion = { title: string; question: string; remove: () => Promise<unknown> }

// An open action bar: on a tile or on a stage head. One ticket and place hold at most one bar, and the bar holds its
// ticket, whose tools its controls call, its stage, and the fidelities it acts on, whose progress is read from the
// ticket as the board shows it now.
export type Tile = { ticket: TicketClient; place: string; stage: ColumnClient; fidelities: RequiredFidelity[]; action: string; isPinned: boolean; choices: FormatChoiceData[] }

// A dialog or panel holds the ticket it is about, so its actions reach that ticket's tools without looking it up again.
// The Close dialog holds what a person has ticked, starting from what Python chooses at first; what closing offers, as
// Python answers it; the branch the ticket's work is on, empty while nothing checked out is its own; and the files in its
// worktree that nobody committed, with Python's warning that deleting the worktree or branch without a commit loses them.
export type Closing = {
  ticket: TicketClient
  // The closed ticket it was dropped above, which it is put above once it has closed; none for any other close.
  above: string | null
  // The bot of the lane it was dropped in, which it is given as it closes; null when it keeps its own.
  given: GivenBot | null
  leaving: string[]
  offeredLeaving: string[]
  leavingBranch: string
  unsavedWork: string[]
  warning: string
}

// The node a person looks for to put in an area: what they wrote, and the nodes it found; none before they look.
export type FindingNode = { area: string; text: string; found: AreaNodeData[] | null; isLooking: boolean }

// The three areas of the open dialog's ticket, each with its nodes; until the graph has named them, each node shows its
// path alone, so a node with no name is gone from the graph only once the names are read.
export type ShownAreas = { nodes: Record<string, AreaNodeData[]>; areNamesRead: boolean; finding: FindingNode | null }

// The areas dialog: the ticket's workpath on top and the three areas its session narrows the repository's graph to under
// it, none until they are read. Starting a backlog item asks for its workpath first, so until it starts there is no
// ticket yet, only the item.
export type RootChoice = {
  ticket: TicketClient | null
  startingItem: BacklogItemData | null
  // The bot of the lane the item was dropped in, which it is given as it starts; null when it keeps its own.
  startingGiven: GivenBot | null
  browsing: { path: string; folders: string[] } | null
  areas: ShownAreas | null
}

// A report panel holds the progress whose report it shows, or none for the violations of every fidelity of its ticket.
export type ReportPanel = { kind: 'report'; ticket: TicketClient; progress: FidelityProgressClient | null; report: ReportClient; closedRules: string[]; isExpanded: boolean }
export type HelpPanel = { kind: 'help'; help: HelpData; isExpanded: boolean }
export type SidePanel = ReportPanel | HelpPanel

export type BoardState = {
  board: BoardData | null
  serverFailure: string | null
  now: number
  selected: string | null
  openCard: string | null
  // The parents a person folded to their own card, by name: their child rows are hidden until they are unfolded.
  foldedParents: string[]
  dragged: string | null
  tiles: Tile[]
  closing: Closing | null
  // The ticket or backlog item the Delete dialog asks about, until the person deletes it or cancels.
  deleting: Deletion | null
  rootChoice: RootChoice | null
  draft: BacklogDraft
  panels: SidePanel[]
  panelWidths: Record<string, number>
  expandedRegion: Region | null
  boardHeight: number
  onlyActive: boolean
  hidesDisabled: boolean
  // The board is divided into one lane for each bot.
  hasBotLanes: boolean
  // The columns and the lanes a person collapsed, by name: each shows only its name until it is expanded.
  closedColumns: string[]
  closedLanes: string[]
  editingLimit: string | null
  toasts: Toast[]
  // The chats checking in, the one chosen for every window's messages and Send directly, as FixSending last answered.
  chats: ChatData[]
  targetChat: string | null
  sendsDirectly: boolean
  // When each ticket's new chat was opened, by ticket name, so a person clicking again does not open a second one.
  startingChats: Record<string, number>
  // The progress of each ticket in Complete a person has opened, by ticket name: Complete sends its tickets as summaries
  // without their progress, so opening one reads it once through ticket.show and every later read of the board keeps it.
  openedProgress: Record<string, FidelityProgressData[]>
  // The latest messages sent to the target chat, newest first, and whether the list of them is open.
  messages: ChatMessageData[]
  isMessagesOpen: boolean
  // The server serves a newer build than the page was loaded from.
  isNewBuild: boolean
  // An update installs the board again and rebuilds its page, which takes a while; one press at a time.
  isUpdating: boolean
}

export const EMPTY_DRAFT: BacklogDraft = { isOpen: false, title: '', text: '' }
const DEFAULT_BOARD_HEIGHT = 470
const TOAST_MILLISECONDS = 3200
const FAILURE_TOAST_MILLISECONDS = 6000
const SAVED_KEY = 'cdd-session-board'

type SavedLayout = Pick<BoardState, 'boardHeight' | 'panelWidths' | 'hidesDisabled' | 'hasBotLanes' | 'closedColumns' | 'closedLanes'>

const initialState = (): BoardState => ({
  board: null,
  serverFailure: null,
  now: Date.now(),
  selected: null,
  openCard: null,
  foldedParents: [],
  dragged: null,
  tiles: [],
  closing: null,
  deleting: null,
  rootChoice: null,
  draft: EMPTY_DRAFT,
  panels: [],
  panelWidths: {},
  expandedRegion: 'board',
  boardHeight: DEFAULT_BOARD_HEIGHT,
  onlyActive: true,
  hidesDisabled: false,
  hasBotLanes: false,
  closedColumns: [],
  closedLanes: [],
  editingLimit: null,
  toasts: [],
  chats: [],
  targetChat: null,
  sendsDirectly: false,
  startingChats: {},
  openedProgress: {},
  messages: [],
  isMessagesOpen: false,
  isNewBuild: false,
  isUpdating: false,
})

// Only conveniences are saved. Browser storage can be blocked or empty, and the page works the same without it: a
// browser that keeps nothing refuses with a DOMException, and a saved layout that no longer reads as JSON is left out.
// Anything else is a fault and is raised.
function savedLayout(): Partial<SavedLayout> {
  try {
    return JSON.parse(storedLayout()) as Partial<SavedLayout>
  } catch (refusal) {
    if (!(refusal instanceof SyntaxError)) throw refusal
    return {}
  }
}

// The layout this browser keeps, as it was written; none when it keeps nothing.
function storedLayout(): string {
  try {
    return globalThis.localStorage?.getItem(SAVED_KEY) ?? '{}'
  } catch (refusal) {
    if (!(refusal instanceof DOMException)) throw refusal
    return '{}'
  }
}

function saveLayout({ boardHeight, panelWidths, hidesDisabled, hasBotLanes, closedColumns, closedLanes }: BoardState): void {
  try {
    globalThis.localStorage?.setItem(SAVED_KEY, JSON.stringify({ boardHeight, panelWidths, hidesDisabled, hasBotLanes, closedColumns, closedLanes }))
  } catch (refusal) {
    // The layout simply is not remembered in this browser.
    if (!(refusal instanceof DOMException)) throw refusal
  }
}

// The page's memory: React reads it through useSyncExternalStore, and the clients read and change it between awaits.
export class BoardStore {
  state: BoardState = { ...initialState(), ...savedLayout() }
  private readonly listeners = new Set<() => void>()
  private nextToast = 1

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  readonly read = (): BoardState => this.state

  change(change: Partial<BoardState> | ((state: BoardState) => Partial<BoardState>)): void {
    this.state = { ...this.state, ...(typeof change === 'function' ? change(this.state) : change) }
    saveLayout(this.state)
    for (const listener of this.listeners) listener()
  }

  // The open panel of a kind beside the board; one of each kind is open at a time.
  panelOf<Kind extends SidePanel['kind']>(kind: Kind): Extract<SidePanel, { kind: Kind }> | undefined {
    return this.state.panels.find((panel): panel is Extract<SidePanel, { kind: Kind }> => panel.kind === kind)
  }

  // A panel shown beside the board replaces the open one of its kind.
  showPanel(panel: SidePanel): void {
    this.change(state => ({ panels: [...state.panels.filter(entry => entry.kind !== panel.kind), panel] }))
  }

  // Changes the open panel of a kind, and leaves every other panel as it is.
  changePanel<Kind extends SidePanel['kind']>(kind: Kind, change: (panel: Extract<SidePanel, { kind: Kind }>) => Extract<SidePanel, { kind: Kind }>): void {
    this.change(state => ({ panels: state.panels.map(panel => (panel.kind === kind ? change(panel as Extract<SidePanel, { kind: Kind }>) : panel)) }))
  }

  toast(text: string, isFailure = false): void {
    if (this.state.toasts.some(toast => toast.text === text)) return
    const id = this.nextToast++
    this.change(state => ({ toasts: [...state.toasts, { id, text, isFailure }] }))
    setTimeout(() => this.dismissToast(id), isFailure ? FAILURE_TOAST_MILLISECONDS : TOAST_MILLISECONDS)
  }

  private dismissToast(shown: number): void {
    this.change(state => ({ toasts: state.toasts.filter(toast => toast.id !== shown) }))
  }
}
