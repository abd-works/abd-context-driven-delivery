/**
 * Enable Or Disable Synchronization Across UIs, the scenario of a window joining the windows hub again only when the
 * windows change (card ad6c6621f2ec; the person, 2026-12-17: "why does KG keep refreshing"), with its last And from the
 * review of that card (card 2dc248f02571): a window that joined again asks on from the version that join answered.
 * The File Explorer, the Content Viewer and the Knowledge Graph app each follow the others through their WindowSync,
 * as the panes of the guidance page do, against the hub as the cdd server answers it. Run by the guidance panel app's
 * vitest, which this file's imports reach through the app's aliases.
 *
 * The last scenario, the sync toggle drawn while the cdd server does not answer, draws the Knowledge Graph app's
 * WindowSyncBar against a hub that can stop answering.
 *
 * It proves the page's part only: what each window asks, and when it joins again. That the hub tells a window once the
 * windows changed since it joined, or when it holds no such window, is proven by harness/windows/windows_spec.py on the
 * real Windows.
 *
 * Story: Enable Or Disable Synchronization Across UIs (.context/story-map.md, Drive Child Windows From A Parent).
 */
import { act, cleanup, render, screen } from '@testing-library/react'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'
import type { WindowMessageData } from '@cdd/harness/windows/windows'

import { FOLLOW_EVERY_MILLISECONDS, WindowSync } from '../../../../panel/apps/guidance_panel/shared/sync/window-sync'
import { WindowSyncBar } from '../../../../panel/apps/guidance_panel/shared/sync/WindowSyncBar'

const WINDOWS = { 'file-explorer-1': 'File Explorer', 'content-viewer-1': 'Content Viewer', 'knowledge-graph-1': 'Knowledge Graph' }

// The windows hub of the repo abd-cdd as the cdd server answers it: join answers the windows at its version; since
// answers, to each window it holds, the hub's notice that the windows changed once they changed since it joined, and,
// to a window it does not hold, as after the cdd server started again, that notice alone.
class WindowsHub implements CddApi {
  version = 9
  readonly asked: { window: string; version: number }[] = []
  readonly joined: string[] = []
  private held = new Set<string>()
  private toldChanged = new Set<string>()

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    const window = String(body.window)
    if (path === '/windows/join') {
      this.joined.push(window)
      this.held.add(window)
      this.toldChanged.delete(window)
      return { version: this.version, kinds: [], windows: [] } as Result
    }
    if (path === '/windows/since-each') {
      const versions = body.versions as Record<string, number>
      for (const asking of Object.keys(versions)) this.asked.push({ window: asking, version: Number(versions[asking]) })
      return Object.fromEntries(Object.keys(versions).map(asking => [asking, this.held.has(asking) && !this.toldChanged.has(asking) ? [] : [this.notice()]])) as Result
    }
    return null
  }

  // A window joins, leaves or is synchronized anew: each window is told at its next ask.
  windowsChanged(): void {
    this.version += 1
    for (const window of this.held) this.toldChanged.add(window)
  }

  // The cdd server started again: it holds no window, and numbers on from none; other windows said more since.
  startedAgain(version: number): void {
    this.held.clear()
    this.version = version
  }

  joinsOf(window: string): number {
    return this.joined.filter((each) => each === window).length
  }

  lastAskedFrom(window: string): number | undefined {
    return this.asked.filter((each) => each.window === window).at(-1)?.version
  }

  private notice(): WindowMessageData {
    return { version: this.version, window: '', kind: '', topic: 'windows', payload: '', tells_windows_changed: true } as WindowMessageData
  }
}

const settle = () => vi.advanceTimersByTimeAsync(0)
const everySecond = (seconds: number) => vi.advanceTimersByTimeAsync(seconds * FOLLOW_EVERY_MILLISECONDS)

describe('Enable Or Disable Synchronization Across UIs', () => {
  describe('A window joins again only when the windows change', () => {
    const hub = new WindowsHub()
    const leaves: (() => void)[] = []
    beforeAll(() => vi.useFakeTimers())
    afterAll(() => {
      for (const leave of leaves) leave()
      vi.useRealTimers()
    })

    it('Given the File Explorer, the Content Viewer and the Knowledge Graph app joined the windows of the repo abd-cdd, and the hub answered them at version 9', async () => {
      for (const [window, title] of Object.entries(WINDOWS)) leaves.push(new WindowSync(hub, window.replace(/-1$/, ''), title, () => undefined, window).start())
      await settle()
      expect(Object.keys(WINDOWS).map((window) => hub.joinsOf(window))).toEqual([1, 1, 1])
    })

    it('When each window asks every second what to follow, while no window joins, leaves or changes its sync', async () => {
      await everySecond(3)
    })

    it('Then each asks from version 9, or the version of what it followed last, and joins no more, so no pane is drawn again', () => {
      expect(Object.keys(WINDOWS).map((window) => [hub.lastAskedFrom(window), hub.joinsOf(window)])).toEqual([[9, 1], [9, 1], [9, 1]])
    })

    it('But once a window joins, leaves or is synchronized anew, or the cdd server started again and holds none of them, the hub tells each window that asks, and it joins again once to read the windows', async () => {
      hub.windowsChanged()
      await everySecond(3)
      expect(Object.keys(WINDOWS).map((window) => hub.joinsOf(window))).toEqual([2, 2, 2])
    })

    it('And a window that joined again asks on from the version that join answered, so it follows nothing said before it joined again, though a cdd server started again numbered past the version it followed', async () => {
      hub.startedAgain(15)
      await everySecond(3)
      expect(Object.keys(WINDOWS).map((window) => [hub.joinsOf(window), hub.lastAskedFrom(window)])).toEqual([[3, 15], [3, 15], [3, 15]])
    })
  })

  describe('Show the sync toggle disabled while the other windows cannot be reached', () => {
    // The windows hub as the cdd server answers it, holding the Knowledge Graph app the parent, or a server that does not
    // answer at all while it is down.
    const hub: CddApi & { isDown: boolean } = {
      isDown: false,
      async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
        if (hub.isDown) throw new Error('The cdd server is not connected')
        if (path === '/windows/since-each') return Object.fromEntries(Object.keys(body.versions as Record<string, number>).map(window => [window, []])) as Result
        return { version: 9, kinds: [], windows: [{ window: 'knowledge-graph-1', kind: 'knowledge-graph', title: 'Knowledge Graph', sync: 'parent', next_sync: 'child' }] } as Result
      },
    }
    const sync = new WindowSync(hub, 'knowledge-graph', 'Knowledge Graph', () => undefined, 'knowledge-graph-1')
    const toggle = () => screen.getByRole('button', { name: /^Sync this window/ }) as HTMLButtonElement
    afterAll(cleanup)

    it('Given the Knowledge Graph app is open as a window of the repo abd-cdd, and its sync toggle shows Parent', async () => {
      render(<WindowSyncBar sync={sync} />)
      await act(() => sync.followNow())
      expect(toggle().textContent).toBe('Parent')
    })

    it('When the cdd server stops answering the Knowledge Graph app', async () => {
      hub.isDown = true
      await act(() => sync.followNow().catch(() => undefined))
    })

    it('Then its sync toggle still shows Parent, how it was synchronized last, and takes no press, saying the other windows cannot be reached', () => {
      expect([toggle().textContent, toggle().disabled, toggle().title.endsWith('The other windows cannot be reached')]).toEqual(['Parent', true, true])
    })

    it('And once the cdd server answers again, the toggle takes a press again', async () => {
      hub.isDown = false
      await act(() => sync.followNow())
      expect(toggle().disabled).toBe(false)
    })
  })
})
