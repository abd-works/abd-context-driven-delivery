// Send Fixes Directly From Files App, as story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/
// review_files_in_files_app_story.test.md writes it: the page reads and turns the repository's own switch through the
// board's operations, and sends its fixes in the kind the switch says. Python keeps the setting and sends comments by it
// (space/session/fix_sending_spec.py); both apps on their real servers are proved by
// comment-in-rendered-view.story.ui_e2e_spec.py beside those scenarios.
import { describe, expect, it } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'

import { FixSending, sendingKindOf } from './fix-sending'
import { FilesNotices } from './files-notices'
import { FilesStore } from './files-state'

// The Files server as the page calls it for the board: board.show answers the setting as it is kept, and
// board.set_sends_fixes_directly keeps a new one and answers it alone; a server that refuses fails every call.
class FakeBoardServer implements CddApi {
  readonly posts: { path: string; body: Record<string, unknown> }[] = []
  isRefusing = false

  constructor(private sends = false) {}

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    this.posts.push({ path, body })
    if (this.isRefusing) throw new Error('the cdd server did not answer')
    if (path !== '/board/set-sends-fixes-directly') return { sends_fixes_directly: this.sends } as Result
    this.sends = Boolean(body.sends)
    return this.sends as Result
  }
}

function page(sends = false) {
  const server = new FakeBoardServer(sends)
  const store = new FilesStore()
  const notices = new FilesNotices(store, server, '')
  return { server, store, switch: new FixSending(store, server, notices) }
}

describe("the Files app's Send fixes directly", () => {
  describe('with the page just opened', () => {
    it('should not show until the setting is read', () => {
      expect(page().store.state.sendsFixesDirectly).toBeNull()
    })

    it("should put a fix in the chat's prompt while it is not read", () => {
      expect(sendingKindOf(page().store.state)).toBe('fill')
    })
  })

  describe('that the board answers as turned on', () => {
    it('should show turned on', async () => {
      const opened = page(true)
      await opened.switch.read()
      expect(opened.store.state.sendsFixesDirectly).toBe(true)
    })

    it('should send a fix straight to the chat', async () => {
      const opened = page(true)
      await opened.switch.read()
      expect(sendingKindOf(opened.store.state)).toBe('command')
    })
  })

  describe('that the person turns on', () => {
    it('should keep it through the board, the switch the CDD Kanban shows too', async () => {
      const opened = page()
      await opened.switch.turn(true)
      expect(opened.server.posts).toEqual([{ path: '/board/set-sends-fixes-directly', body: { sends: true } }])
    })

    it('should show it as the board answers it', async () => {
      const opened = page()
      await opened.switch.turn(true)
      expect(opened.store.state.sendsFixesDirectly).toBe(true)
    })
  })

  describe('that the person turns off', () => {
    it("should put the next fix in the chat's prompt to edit", async () => {
      const opened = page(true)
      await opened.switch.turn(false)
      expect(sendingKindOf(opened.store.state)).toBe('fill')
    })
  })

  describe('with a cdd server that does not answer', () => {
    it('should say the switch was not turned', async () => {
      const opened = page()
      opened.server.isRefusing = true
      await opened.switch.turn(true)
      expect(opened.store.state.failures.map(shown => shown.failure)).toEqual(['Send fixes directly was not turned on: the cdd server did not answer'])
    })
  })
})
