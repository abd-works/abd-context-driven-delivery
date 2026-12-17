import { chatOfPage, projectOfPage } from '@cdd/cdd-shared'
import type { BacklogItemData } from '@cdd/space/kanban/backlog-item'
import type { BoardData } from '@cdd/space/kanban/board'
import { TicketClientGenerated, type TicketData } from '@cdd/space/kanban/ticket'
import type { ChatData } from '@cdd/harness/chat/chat'

import { BacklogDraftClient, BacklogItemClient } from '../backlog-item/backlog-item-client'
import { ChatClient } from '../chat/chat-client'
import { ActivationClient } from '../ticket/activation-client'
import { AreasClient } from '../ticket/areas-client'
import { OpenCardClient } from '../ticket/open-card-client'
import { RootChoiceClient } from '../ticket/root-choice-client'
import { BoardComments } from '../ticket/ticket-comments'
import { TicketClient } from '../ticket/ticket-client'
import { TileActionsClient } from '../ticket/tile-actions-client'
import { TileClient } from '../ticket/tile-client'
import { BoardApi, sendWithFetch } from './board-api'
import type { Send } from './board-api'
import { BoardClient } from './board-client'
import { BoardLayoutClient } from './board-layout-client'
import { BoardReader, isPageShown, whenPageShown } from './board-reader'
import { BoardStore } from '../shared/board-store'
import { BuildClient } from './build-client'
import { EditorAppClient } from './editor-app-client'
import { PageFailures } from './page-failures'
import { PageLinks } from './page-links'
import { SidePanelClient } from './side-panel-client'

const CHAT_POLL_MILLISECONDS = 2000
// How often the chat chosen for messages and Send directly are read alone, so a choice made in another window, such as
// the guidance panel, shows here within a second (Send Work To Chat, Hold the chat chosen in every open window).
const FOLLOW_CHOICE_MILLISECONDS = 500
const NOT_READ_YET: BoardData = { project: '', practices: [], open_tickets: [], active: null, columns: [], fidelities: [], unsaved: null, unreadable: [] }

// Everything the page's views act through, wired once.
// How much of a chat's id tells two chats with the same name apart.
const SHOWN_CHAT_ID = 8

export class BoardPage {
  readonly store = new BoardStore()
  // What failed on the page: shown here and sent to the chat that opened the page.
  readonly failures: PageFailures
  readonly api: BoardApi
  // The api the board's own two-second read posts through, which says nothing when slow.
  readonly readingApi: BoardApi
  readonly chat: ChatClient
  readonly panels: SidePanelClient
  readonly build: BuildClient
  readonly editorApp: EditorAppClient
  readonly layout = new BoardLayoutClient(this.store)
  readonly reader = new BoardReader(this)
  readonly tiles = new TileClient(this)
  readonly tileActions = new TileActionsClient(this)
  readonly cards = new OpenCardClient(this)
  readonly activation = new ActivationClient(this)
  readonly roots = new RootChoiceClient(this)
  readonly areas = new AreasClient(this)
  readonly draft = new BacklogDraftClient(this)
  readonly links = new PageLinks(this)
  // The comments of each ticket's session, which a Comment button on a ticket or a violation keeps and sends.
  readonly comments = new BoardComments(this)

  // chat is the chat that opened the page, from its ?chat= link, which is told every failure the page meets.
  constructor(send: Send = sendWithFetch, chat: string = chatOfPage()) {
    this.failures = new PageFailures(this.store, send, chat)
    this.api = new BoardApi(this.store, this.failures, send)
    this.readingApi = new BoardApi(this.store, this.failures, send, projectOfPage(), false)
    this.chat = new ChatClient(this.store, this.api)
    this.panels = new SidePanelClient(this.store, this.api)
    this.build = new BuildClient(this.store, this.failures, send)
    this.editorApp = new EditorAppClient(this.failures, this.api, () => this.board.project)
  }

  // The board as last read, made once for that read and again only when the store holds a new read, since the views
  // read it many times in one render.
  private shown: BoardClient | null = null

  get board(): BoardClient {
    const read = this.store.state.board ?? NOT_READ_YET
    if (this.shown?.read !== read) this.shown = new BoardClient(read, this)
    return this.shown
  }

  async reloadOpen(): Promise<void> {
    await Promise.all([this.tiles.reload(), this.panels.reload()])
  }

  // A chat goes by its own name in the chat list; two chats with the same name, such as two titled the same in the app,
  // also show the start of their ids, so a person can tell them apart.
  chatName(chat: ChatData): string {
    const own = chat.name || chat.id
    const isShared = this.store.state.chats.some(other => other.id !== chat.id && (other.name || other.id) === own)
    return isShared ? `${own} (${chat.id.slice(0, SHOWN_CHAT_ID)})` : own
  }

  // A chat picked in the chat list while a ticket is selected is assigned to that ticket, kept in its session.json, so
  // the board sends its commands there from now on; with no ticket selected it is only the chat commands go to when no
  // ticket has one.
  async pickChat(chat: string): Promise<void> {
    await this.chat.choose(chat)
    const selected = this.board.tickets.find(ticket => ticket.address === this.store.state.selected)
    if (!selected) return
    this.chat.assignments.assign(selected.client.name, chat)
    await selected.client.assignChat(chat)
    await this.reader.refresh()
  }

  // A ticket in Complete comes as a summary without its progress, which it has once a person opened it.
  ticket(json: TicketData): TicketClient {
    const progress = json.is_summary ? this.store.state.openedProgress[json.name] : undefined
    return new TicketClient(new TicketClientGenerated(this.api, progress ? { ...json, progress } : json), this)
  }

  item(json: BacklogItemData): BacklogItemClient {
    return new BacklogItemClient(json, this)
  }

  // Installs the board again through Python's App.install, which installs its packages and rebuilds its page, then loads
  // the page again from the new build. A failed install says why in a toast and keeps the page.
  async update(): Promise<void> {
    if (this.store.state.isUpdating) return
    this.store.change({ isUpdating: true })
    this.store.toast('Updating: installing the board and rebuilding its page')
    if (await this.editorApp.kanban.install()) this.store.change({ isNewBuild: true })
    this.store.change({ isUpdating: false })
  }

  openNewTicket(): Promise<void> {
    const session = this.board.activeTicket?.client.session.session_file
    return this.chat.fill(`Open a new ticket with ticket.create${session ? ` session=${session}` : ''}, titled: `)
  }

  start(): () => void {
    const search = typeof location === 'undefined' ? '' : location.search
    void this.links.openTicket(search)
    void this.links.openReport(search)
    void this.links.openHelp(search)
    const stopBoard = this.reader.startPolling()
    const chatTimer = setInterval(() => void this.pollChats(), CHAT_POLL_MILLISECONDS)
    const choiceTimer = setInterval(() => void this.followChoice(), FOLLOW_CHOICE_MILLISECONDS)
    void this.followChoice()
    void this.pollChats()
    const stopOnShown = whenPageShown(() => void this.pollChats())
    return () => {
      stopBoard()
      clearInterval(chatTimer)
      clearInterval(choiceTimer)
      stopOnShown()
    }
  }

  // A slow cdd server answers after the next tick, so a tick is skipped while the last read is still pending, as the
  // board's own poll does; otherwise each tick opens another connection and they pile up on the server.
  private isPollingChats = false
  private isFollowingChoice = false

  private async followChoice(): Promise<void> {
    if (this.isFollowingChoice || !isPageShown()) return
    this.isFollowingChoice = true
    await this.chat.follow().finally(() => {
      this.isFollowingChoice = false
    })
  }

  private async pollChats(): Promise<void> {
    if (this.isPollingChats || !isPageShown()) return
    this.isPollingChats = true
    await Promise.all([this.chat.refreshMessages(), this.build.check()]).finally(() => {
      this.isPollingChats = false
    })
  }
}
