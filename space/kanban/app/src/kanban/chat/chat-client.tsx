import { ChatClientGenerated, type ChatData } from '@cdd/harness/chat/chat'
import { ChatsClientGenerated } from '@cdd/harness/chat/chats'

import type { BoardApi } from '../board/board-api'
import type { BoardStore } from '../shared/board-store'
import { ChatAssignments, ChatOpening } from './chat-opening'

const SHOWN_COMMAND = 80
type CommandKind = 'submit' | 'fill' | 'command'

const shortened = (text: string): string => (text.length > SHOWN_COMMAND ? `${text.slice(0, SHOWN_COMMAND)}…` : text)

// The chat a person works in. Commands wait in the chat's own folder until its cdd-board mod checks in and takes them.
export class ChatClient {
  readonly opening: ChatOpening
  readonly assignments = new ChatAssignments()

  constructor(
    private readonly store: BoardStore,
    private readonly api: BoardApi,
  ) {
    this.opening = new ChatOpening(store, api)
  }

  // A chat is connected to send to; which one is decided per send: the ticket's own, else the one a person picked.
  get canSend(): boolean {
    return this.store.state.chats.length > 0
  }

  // The chat a person picked, by its id; empty with none picked.
  get pickedId(): string {
    return this.store.state.targetChat ?? ''
  }

  private get target(): ChatData | undefined {
    const { chats, targetChat } = this.store.state
    return chats.find(chat => chat.id === targetChat)
  }

  // The chat a person picked while it is connected, and none otherwise: the list reorders as chats work, so its first
  // chat is whichever was busy last. The pick is remembered, so a chat that reconnects is chosen again.
  async refresh(): Promise<void> {
    const chats = await new ChatsClientGenerated(this.api).list()
    if (!chats) return
    const { pickedChat } = this.store.state
    const picked = chats.find(chat => chat.id === pickedChat)
    this.store.change({ chats, targetChat: picked?.id ?? null })
    await this.readMessages()
  }

  // A connected chat by its id, as Python names the chat working on a ticket.
  connected(chat: string): ChatData | undefined {
    return this.store.state.chats.find(entry => entry.id === chat)
  }

  get hasPicked(): boolean {
    return this.store.state.targetChat !== null
  }

  ask(question: string): void {
    this.store.toast(question)
  }

  choose(chat: string): void {
    this.store.change({ pickedChat: chat || null, targetChat: chat || null })
    void this.readMessages()
  }

  // A message the chat took but did not show goes back in its queue, and the chat takes it again.
  resend(message: string): Promise<void> {
    return this.actOnTarget(chat => chat.resend(message))
  }

  remove(message: string): Promise<void> {
    return this.actOnTarget(chat => chat.remove(message))
  }

  toggleMessages(): void {
    this.store.change({ isMessagesOpen: !this.store.state.isMessagesOpen })
  }

  // The target chat's client, made once for each chat the person targets rather than on every call to it.
  private held: { chat: string; client: ChatClientGenerated } | null = null

  private get targetClient(): ChatClientGenerated | null {
    const { targetChat } = this.store.state
    if (!targetChat) return null
    if (this.held?.chat !== targetChat) this.held = { chat: targetChat, client: ChatClientGenerated.named(this.api, targetChat) }
    return this.held.client
  }

  // Act on the target chat's messages, then read them again to show what the act changed; nothing with no target.
  private async actOnTarget(act: (chat: ChatClientGenerated) => Promise<unknown>): Promise<void> {
    const chat = this.targetClient
    if (!chat || !(await act(chat))) return
    await this.readMessages()
  }

  private async readMessages(): Promise<void> {
    const chat = this.targetClient
    const messages = chat ? await chat.messages() : []
    if (messages) this.store.change({ messages })
  }

  // The chat's name, so the person knows which chat to look in.
  private get targetName(): string {
    return this.target?.name || this.store.state.targetChat || ''
  }

  // A prompt that starts with / is a command, which runs the skill. The whole command is named, because what is cut off
  // is often the session it ran on. Given a chat, such as a ticket's own, it goes there, whichever chat was picked last.
  command(text: string, chat?: ChatData): Promise<void> {
    this.chooseChat(chat)
    return this.send('command', text, `Sent to ${this.targetName}: ${text}`)
  }

  // A fill waits for the chat while a turn runs, so the person is told it has not reached the prompt yet.
  fill(text: string, chat?: ChatData): Promise<void> {
    this.chooseChat(chat)
    const wait = this.target?.is_busy ? ' It goes in when this turn ends.' : ''
    return this.send('fill', text, `Queued for the prompt of ${this.targetName}, for you to review: ${shortened(text)}${wait}`)
  }

  private chooseChat(chat: ChatData | undefined): void {
    if (chat && chat.id !== this.store.state.targetChat) this.choose(chat.id)
  }

  private async send(kind: CommandKind, text: string, sent: string): Promise<void> {
    if (!this.store.state.targetChat) {
      if (this.canSend) this.store.toast('Pick the chat to send to in the chat list first.')
      return
    }
    await this.actOnTarget(async chat => {
      const isSent = await chat.send(kind, text)
      if (isSent) this.store.toast(sent)
      return isSent
    })
  }
}

// One ticket's chat, the connected chat Python names as its chat by its id: the one a person assigned to it, else the one
// that has its session open in the repository's own folder, else the one working in its worktree. The ticket owns it, so whatever the board sends
// for the ticket goes to that chat without a caller finding it again.
export class TicketChat {
  constructor(
    private readonly chats: ChatClient,
    private readonly ticket: string,
    private readonly working: { id: string } | null,
  ) {}

  get found(): ChatData | undefined {
    const chat = this.chats.assignments.chatOf(this.ticket, this.working?.id ?? '')
    return chat ? this.chats.connected(chat) : undefined
  }

  // A comment on the ticket goes where every command for it goes, by the chat's id: its own chat, else the one a person
  // picked; with neither, the person is asked for one, and nothing is sent.
  sendComment(send: (chat: string) => Promise<unknown>): Promise<unknown> {
    if (this.isWithoutChat) return this.askForChat()
    return send(this.found?.id ?? this.chats.pickedId)
  }

  get isOpening(): boolean {
    return !this.found && this.chats.opening.isOpeningFor(this.ticket)
  }

  // A ticket's commands go to its own chat, else to the chat a person picked; with neither, the person is asked for one
  // rather than the command reaching an unrelated chat.
  command(text: string): Promise<void> {
    if (this.isWithoutChat) return this.askForChat()
    return this.chats.command(text, this.found)
  }

  fill(text: string): Promise<void> {
    if (this.isWithoutChat) return this.askForChat()
    return this.chats.fill(text, this.found)
  }

  private get isWithoutChat(): boolean {
    return !this.found && !this.chats.hasPicked
  }

  private async askForChat(): Promise<void> {
    this.chats.ask(`No chat works on ${this.ticket} yet: open its chat from its card, or pick one in the chat list.`)
  }

  beginOpening(): boolean {
    return this.chats.opening.begin(this.ticket)
  }

  // The new chat opens on the worktree given, which can have been opened only now, with the prompt the ticket wrote.
  start(worktree: string, prompt: string): Promise<void> {
    return this.chats.opening.startFor(this.ticket, worktree, prompt)
  }
}
