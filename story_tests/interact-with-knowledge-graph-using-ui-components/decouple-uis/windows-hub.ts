/**
 * The windows hub of one project as the cdd server answers it (harness/windows *Windows*), for the Decouple UIs story
 * tests: each window joins with the sync the test gives its kind; what a window says is kept; and what a window of
 * another page selected is answered to every open window at its next ask. Every other call is answered by answered,
 * null unless a test says otherwise.
 */
import type { CddApi } from '@cdd/cdd-shared'
import type { OpenWindowData, WindowMessageData, WindowsData } from '@cdd/harness/windows/windows'

import type { SyncedSelection } from '../../../panel/apps/guidance_panel/shared/sync/window-sync'

const NEXT_SYNC: Record<string, string> = { parent: 'child', child: 'off', off: 'parent' }

type Answered = (path: string, body: Record<string, unknown>) => unknown

export class WindowsHub implements CddApi {
  readonly joined: OpenWindowData[] = []
  readonly left: string[] = []
  readonly said: { window: string; selection: SyncedSelection }[] = []
  readonly asked: string[] = []
  private version = 1
  private made = 0
  private readonly open = new Map<string, OpenWindowData>()
  private readonly waiting = new Map<string, WindowMessageData[]>()

  // syncs gives the sync each kind of window joins with, a child when it names none.
  constructor(
    readonly syncs: Record<string, string> = {},
    private readonly answered: Answered = () => null,
  ) {}

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    this.asked.push(path)
    const window = String(body.window ?? '')
    if (path === '/windows/new-window-id') return `${String(body.kind)}-hub${++this.made}` as Result
    if (path === '/windows/join') return this.joins(window, String(body.kind), String(body.title)) as Result
    if (path === '/windows/leave') {
      this.left.push(window)
      this.open.delete(window)
      return this.windows() as Result
    }
    if (path === '/windows/publish') {
      this.said.push({ window, selection: JSON.parse(String(body.payload)) as SyncedSelection })
      return this.windows() as Result
    }
    if (path === '/windows/since-each') return Object.fromEntries(Object.keys(body.versions as Record<string, number>).map(asking => [asking, this.messagesFor(asking)])) as Result
    return (await this.answered(path, body)) as Result | null
  }

  // What a window asking now follows: what was said since it asked last.
  private messagesFor(window: string): WindowMessageData[] {
    const messages = this.waiting.get(window) ?? []
    this.waiting.set(window, [])
    return messages
  }

  // A window of kind open in another page selected selection: every window open here hears of it at its next ask.
  selectedElsewhere(kind: string, selection: SyncedSelection): void {
    this.version += 1
    const message = { version: this.version, window: `${kind}-in-another-tab`, kind, topic: 'selection', payload: JSON.stringify(selection) } as WindowMessageData
    for (const window of this.open.keys()) this.waiting.set(window, [...(this.waiting.get(window) ?? []), message])
  }

  // The windows of kind that joined, in the order they joined.
  joinedAs(kind: string): OpenWindowData[] {
    return this.joined.filter(window => window.kind === kind)
  }

  // Whether a window of kind is open now.
  holds(kind: string): boolean {
    return [...this.open.values()].some(window => window.kind === kind)
  }

  // What windows of kind said they selected, in order.
  saidBy(kind: string): SyncedSelection[] {
    const ids = new Set(this.joinedAs(kind).map(window => window.window))
    return this.said.filter(each => ids.has(each.window)).map(each => each.selection)
  }

  private joins(window: string, kind: string, title: string): WindowsData {
    const sync = this.open.get(window)?.sync ?? this.syncs[kind] ?? 'child'
    const joined = { window, kind, title, sync, next_sync: NEXT_SYNC[sync] }
    this.joined.push(joined)
    this.open.set(window, joined)
    return this.windows()
  }

  private windows(): WindowsData {
    return { version: this.version, kinds: ['file-explorer', 'content-viewer', 'node-editor', 'knowledge-graph'], windows: [...this.open.values()] }
  }
}
