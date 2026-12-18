// Send A Failure To Be Fixed, as the page shows it: what Python answers for a failure (its causes and its fix command)
// is proved by tools/error_display/failure_spec.py, and the page on its real server by
// story_tests/interact-with-generated-content-using-guidance-panel/show-and-fix-errors/send-error-to-chat-to-fix/send-error-to-chat-to-fix.story.ui_e2e_spec.py.
import { afterEach, describe, expect, it, vi } from 'vitest'

import { FIX_READ_MS } from '@cdd/cdd-page-failures'

import type { CddApi } from '@cdd/cdd-shared'
import { FixSendingClientGenerated } from '@cdd/space/session/fix-sending'
import type { SessionFileData } from '@cdd/space/session/session'

import { MOST_FAILURES_SHOWN, MOST_REPEATS_COUNTED } from './failure-fixes'
import { FilesNotices } from './files-notices'
import { FilesStore } from './files-state'

const NOT_OPENED = 'The Files app did not open src/order.py: nothing at src/order.py'
const OPENING = 'Opening src/order.py in the Files app, calling session.file'
const CAUSES = ['The file was moved, renamed or deleted after the page listed it.', 'The file sits outside the roots of the session.']
const FIX_COMMAND = '/space-session-debug-session choice=fix details="Failure: ..."'
const CHECKOUT_CHAT = 'checkout-chat'
const NO_POLICY = '.context/returns-policy.md is not there'
const NO_HEADING = '.context/domain-model.md has no heading #cart'

// The Files server as the page calls it: failure.describe answers the causes Python holds for the kind, and
// fix-sending.send keeps a message for the chat chosen, in the kind Send directly says, or refuses it while no chat is
// chosen or the one chosen is not connected.
class FakeFilesServer implements CddApi {
  readonly posts: { path: string; body: Record<string, unknown> }[] = []
  isChatConnected = true
  chosen = CHECKOUT_CHAT
  sendsDirectly = true
  readonly sent: Record<string, unknown>[] = []
  // Whether telling the chat of a failure fails, as it does while the cdd server is down.
  isTellingDown = false
  // The stage the chat has reported of its fix, as failure-fix.of answers it; none until the chat reports one.
  reportedFix: Record<string, string> = { state: '', root_cause: '', note: '' }
  // Whether reading how the fix has come fails, as it does while the cdd server is down.
  isFixReadDown = false

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    this.posts.push({ path, body })
    if (path === '/failure/describe') return { failure: body.failure, context: body.context, kind: body.kind, causes: body.kind ? CAUSES : [], fix_command: FIX_COMMAND } as Result
    if (path === '/failure-fix/of' && this.isFixReadDown) throw new Error('the cdd server is not running')
    if (path === '/failure-fix/of') return { failure: body.failure, ...this.reportedFix } as Result
    if (path === '/fix-sending/send') return this.kept(String(body.text)) as Result
    if (path === '/fix-sending/tell-failure' && this.isTellingDown) throw new Error('the cdd server is not running')
    if (path === '/fix-sending/tell-failure') return { told: true } as Result
    return null
  }

  private kept(text: string): Record<string, unknown> {
    if (!this.chosen) throw new Error('Pick the chat to send to in the chat list first.')
    if (!this.isChatConnected) throw new Error(`the chat ${this.chosen} is not connected`)
    const message = { kind: this.sendsDirectly ? 'command' : 'fill', text }
    this.sent.push(message)
    return message
  }
}

function page(chat = CHECKOUT_CHAT) {
  const server = new FakeFilesServer()
  server.chosen = chat
  const store = new FilesStore()
  const notices = new FilesNotices(store, server, new FixSendingClientGenerated(server))
  return { server, store, notices, fixes: notices.fixes }
}

const toldTheChat = (server: FakeFilesServer): unknown[] => server.posts.filter(post => post.path === '/fix-sending/tell-failure').map(post => post.body.failure)

async function settled(): Promise<void> {
  await new Promise(resolve => setTimeout(resolve, 0))
}

const storyMap = (...missing: string[]): SessionFileData => ({ path: '.context/story-map.md', callouts: missing.map((each, line) => ({ line, title: '', link: '', section: null, missing: each })) }) as unknown as SessionFileData

describe('a failure the Files app shows', () => {
  describe('that the page met opening a file', () => {
    it('should stay on the page with its context and its kind', () => {
      const { store, notices } = page()
      notices.fail(NOT_OPENED, OPENING, { kind: 'file_display' })
      expect(store.state.failures.map(({ failure, context, kind, fix }) => ({ failure, context, kind, fix }))).toEqual([{ failure: NOT_OPENED, context: OPENING, kind: 'file_display', fix: 'not_asked' }])
    })

    it('should show once however often the page meets it', () => {
      const { store, notices } = page()
      notices.fail(NOT_OPENED, OPENING, { kind: 'file_display' })
      notices.fail(NOT_OPENED, OPENING, { kind: 'file_display' })
      expect(store.state.failures).toHaveLength(1)
    })

    // Repeats of one failure are grouped, so the pane says how often it failed without a line for each time.
    it('should count each time the page meets it', () => {
      const { store, notices } = page()
      notices.fail(NOT_OPENED, OPENING, { kind: 'file_display' })
      notices.fail(NOT_OPENED, OPENING, { kind: 'file_display' })
      expect(store.state.failures.map(({ failure, count }) => ({ failure, count }))).toEqual([{ failure: NOT_OPENED, count: 2 }])
    })

    it('should leave the page once dismissed', () => {
      const { store, fixes } = page()
      fixes.show(NOT_OPENED, OPENING, 'file_display')
      fixes.dismiss(NOT_OPENED)
      expect(store.state.failures).toEqual([])
    })

    // The failure pane holds every failure the page shows; a toast that leaves after seconds says nothing more.
    it('should show no toast', () => {
      const { store, notices } = page()
      notices.fail(NOT_OPENED, OPENING, { kind: 'file_display' })
      expect(store.state.toasts).toEqual([])
    })
  })

  // Card c6003285135f: a failure the person took off the page went silent for good, so a real fault that came back was
  // never shown or sent again.
  describe('that the page meets again after the person dismissed it', () => {
    async function metAgain() {
      const opened = page()
      opened.notices.fail(NOT_OPENED, OPENING, { kind: 'file_display' })
      await settled()
      opened.fixes.dismiss(NOT_OPENED)
      opened.notices.fail(NOT_OPENED, OPENING, { kind: 'file_display' })
      await settled()
      return opened
    }

    it('should show it again', async () => {
      const { store } = await metAgain()
      expect(store.state.failures.map(({ failure, count }) => ({ failure, count }))).toEqual([{ failure: NOT_OPENED, count: 1 }])
    })

    it('should tell the chat again', async () => {
      const { server } = await metAgain()
      expect(toldTheChat(server)).toEqual([NOT_OPENED, NOT_OPENED])
    })
  })

  // A failure whose words change each time, such as one naming a count or an id, would otherwise fill the column.
  describe('with more failures than the pane holds', () => {
    it('should keep the latest ones', () => {
      const { store, notices } = page()
      const met = Array.from({ length: MOST_FAILURES_SHOWN + 2 }, (_, each) => `The Files app did not open src/order-${each}.py`)
      met.forEach(failure => notices.fail(failure, OPENING))
      expect(store.state.failures.map(shown => shown.failure)).toEqual(met.slice(2))
    })
  })

  describe('that the chat could not be told', () => {
    it('should show that the chat was not told in the failure pane', async () => {
      const { server, store, notices } = page()
      server.isTellingDown = true
      notices.fail(NOT_OPENED, OPENING)
      await settled()
      expect(store.state.failures.map(shown => shown.failure)).toEqual([NOT_OPENED, 'The chat was not told: the cdd server is not running'])
    })

    it('should show no toast', async () => {
      const { server, store, notices } = page()
      server.isTellingDown = true
      notices.fail(NOT_OPENED, OPENING)
      await settled()
      expect(store.state.toasts).toEqual([])
    })

    // Card 17972337918f: Fix sends to the chat that could not be told, so it would fail the same way.
    it('should offer no Fix on the notice that the chat was not told', async () => {
      const { server, store, notices } = page()
      server.isTellingDown = true
      notices.fail(NOT_OPENED, OPENING)
      await settled()
      expect(store.state.failures.map(({ failure, isFixable }) => ({ failure, isFixable }))).toEqual([
        { failure: NOT_OPENED, isFixable: true },
        { failure: 'The chat was not told: the cdd server is not running', isFixable: false },
      ])
    })
  })

  // Card 17972337918f: a read every few seconds meets a lasting failure without end, and each count redrew the pane.
  describe('that the page meets more often than the pane counts', () => {
    function metPastTheCount() {
      const opened = page()
      Array.from({ length: MOST_REPEATS_COUNTED + 1 }).forEach(() => opened.notices.fail(NOT_OPENED, OPENING))
      return opened
    }

    it('should stop counting at the most the pane counts', () => {
      const { store } = metPastTheCount()
      expect(store.state.failures.map(shown => shown.count)).toEqual([MOST_REPEATS_COUNTED])
    })

    it('should not change the pane once the count stopped', () => {
      const { store, notices } = metPastTheCount()
      const changes = vi.fn()
      store.subscribe(changes)
      notices.fail(NOT_OPENED, OPENING)
      expect(changes).not.toHaveBeenCalled()
    })
  })

  describe('with Fix pressed', () => {
    async function fixed(chat = CHECKOUT_CHAT, isChatConnected = true, sendsDirectly = true) {
      const opened = page(chat)
      opened.server.isChatConnected = isChatConnected
      opened.server.sendsDirectly = sendsDirectly
      opened.fixes.show(NOT_OPENED, OPENING, 'file_display')
      await opened.fixes.fix(NOT_OPENED)
      return { ...opened, shown: opened.store.state.failures[0]! }
    }

    it('should ask Python for the causes of its kind', async () => {
      const { server } = await fixed()
      expect(server.posts[0]).toEqual({ path: '/failure/describe', body: { failure: NOT_OPENED, context: OPENING, kind: 'file_display' } })
    })

    it('should list the most common causes Python answered', async () => {
      expect((await fixed()).shown.described?.causes).toEqual(CAUSES)
    })

    it('should send the chat chosen for messages the fix command Python answered', async () => {
      expect((await fixed()).server.sent).toEqual([{ kind: 'command', text: FIX_COMMAND }])
    })

    it('should say the fix was sent', async () => {
      expect((await fixed()).shown.fix).toBe('sent')
    })

    describe('that the chat reports fixing, with the root cause it found', () => {
      afterEach(() => vi.useRealTimers())

      async function reported(fix: Record<string, string>) {
        vi.useFakeTimers()
        const opened = await fixed()
        opened.server.reportedFix = fix
        await vi.advanceTimersByTimeAsync(FIX_READ_MS)
        return opened.store.state.failures[0]!.reported
      }

      it('should show the chat is fixing it', async () => {
        expect((await reported({ state: 'fixing', root_cause: 'The file was renamed', note: '' }))?.state).toBe('fixing')
      })

      it('should show the root cause the chat found', async () => {
        expect((await reported({ state: 'fixing', root_cause: 'The file was renamed', note: '' }))?.root_cause).toBe('The file was renamed')
      })

      // The second judging of card 17d7688e8ff0, fault 4: the fix was read on a fixed timer of its own (FailureFixWatch),
      // a second copy of what ReadInTurn does: a read the server did not answer stopped it for good, and a hidden page
      // read on.
      it('should read again, after longer waits each time, while the cdd server does not answer', async () => {
        vi.useFakeTimers()
        const opened = await fixed()
        opened.server.isFixReadDown = true
        await vi.advanceTimersByTimeAsync(10 * FIX_READ_MS)
        expect(opened.server.posts.filter(post => post.path === '/failure-fix/of')).toHaveLength(4)
      })

      it('should read nothing on its timer while the page is hidden', async () => {
        vi.useFakeTimers()
        const opened = await fixed()
        const visibility = vi.spyOn(document, 'visibilityState', 'get').mockReturnValue('hidden')
        opened.server.reportedFix = { state: 'fixing', root_cause: '', note: '' }
        await vi.advanceTimersByTimeAsync(5 * FIX_READ_MS)
        visibility.mockRestore()
        expect(opened.server.posts.filter(post => post.path === '/failure-fix/of')).toHaveLength(0)
      })

      describe('and then reports the page must be reloaded', () => {
        it('should show the page must be reloaded to get the fix', async () => {
          expect((await reported({ state: 'reload', root_cause: 'The file was renamed', note: '' }))?.state).toBe('reload')
        })

        it('should stop reading how the fix has come', async () => {
          vi.useFakeTimers()
          const opened = await fixed()
          opened.server.reportedFix = { state: 'reload', root_cause: '', note: '' }
          await vi.advanceTimersByTimeAsync(FIX_READ_MS * 3)
          expect(opened.server.posts.filter(post => post.path === '/failure-fix/of')).toHaveLength(1)
        })
      })
    })

    describe('while the repository puts fixes in the prompt to edit', () => {
      it("should put the fix command in the prompt of the chat chosen for messages", async () => {
        expect((await fixed(CHECKOUT_CHAT, true, false)).server.sent).toEqual([{ kind: 'fill', text: FIX_COMMAND }])
      })

      it('should say the fix waits in the prompt to edit and send', async () => {
        expect((await fixed(CHECKOUT_CHAT, true, false)).shown.note).toBe("Put in the prompt of the chat chosen for messages, to edit and send; it fixes it with these causes to check first.")
      })
    })

    describe('while no chat is chosen for messages', () => {
      it('should send nothing', async () => {
        expect((await fixed('')).server.sent).toEqual([])
      })

      it('should say to pick a chat', async () => {
        expect((await fixed('')).shown.note).toBe('The fix did not reach the chat: Pick the chat to send to in the chat list first.')
      })

      it('should keep the command to show', async () => {
        expect((await fixed('')).shown.described?.fix_command).toBe(FIX_COMMAND)
      })
    })

    describe('with a chat that is not connected', () => {
      it('should say why the fix did not reach the chat', async () => {
        expect((await fixed(CHECKOUT_CHAT, false)).shown.note).toBe(`The fix did not reach the chat: the chat ${CHECKOUT_CHAT} is not connected`)
      })

      it('should offer Fix again', async () => {
        expect((await fixed(CHECKOUT_CHAT, false)).shown.fix).toBe('not_sent')
      })
    })
  })

  describe('that is a link of the open file leading nowhere', () => {
    it('should say each link that is missing as one failure of the file', () => {
      const { store, fixes } = page()
      fixes.showMissingLinksOf(storyMap(NO_POLICY, NO_HEADING))
      expect(store.state.failures.map(({ failure, kind }) => ({ failure, kind }))).toEqual([{ failure: `.context/story-map.md has 2 links that lead nowhere: ${NO_POLICY}; ${NO_HEADING}`, kind: 'missing_link' }])
    })

    it('should show no failure for a file whose every link leads somewhere', () => {
      const { store, fixes } = page()
      fixes.showMissingLinksOf(storyMap())
      expect(store.state.failures).toEqual([])
    })

    it('should say only what the latest read of the file answered', () => {
      const { store, fixes } = page()
      fixes.showMissingLinksOf(storyMap(NO_POLICY, NO_HEADING))
      fixes.showMissingLinksOf(storyMap(NO_POLICY))
      expect(store.state.failures.map(shown => shown.failure)).toEqual([`.context/story-map.md has a link that leads nowhere: ${NO_POLICY}`])
    })

    // Card c6003285135f: a dismissed failure the next read still finds is still a failure, so it shows again.
    it('should show again when a later read of the file still finds it', () => {
      const { store, fixes } = page()
      fixes.showMissingLinksOf(storyMap(NO_POLICY))
      fixes.dismiss(store.state.failures[0]!.failure)
      fixes.showMissingLinksOf(storyMap(NO_POLICY))
      expect(store.state.failures.map(shown => shown.failure)).toEqual([`.context/story-map.md has a link that leads nowhere: ${NO_POLICY}`])
    })
  })
})

// A page left open while app.open started its server again from a newer build runs the older build's code; it says so
// once, where its failures are, with Reload (issue 267).
describe('a page whose server was updated under it', () => {
  const UPDATED = 'The Graph app was updated: reload this page'

  it('should show that the page must be reloaded', () => {
    const { store, fixes } = page()
    fixes.showServerUpdated(UPDATED)
    expect(store.state.serverUpdated).toBe(UPDATED)
  })

  it('should not show it as a failure to fix', () => {
    const { store, fixes } = page()
    fixes.showServerUpdated(UPDATED)
    expect(store.state.failures).toEqual([])
  })
})
