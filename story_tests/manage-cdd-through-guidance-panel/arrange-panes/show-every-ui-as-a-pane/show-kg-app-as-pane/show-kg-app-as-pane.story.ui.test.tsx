// @vitest-environment node
// The page's Vite config loads Vite and its esbuild, which refuse the jsdom page the other story tests draw in.
/**
 * Show KG App As Pane, the scenario the page's own server decides: what the open guidance page is told when the files it
 * is served from change under it. Vite's dev server runs each changed file through its plugins' hotUpdate hooks, then
 * swaps whatever modules are left into the running page; this test runs the guidance page's own Vite config through that
 * same chain, as Vite does, for every file a hot deploy changes. Run by the guidance panel app's vitest. The scenarios the
 * session decides are in show_kg_app_as_pane_story.test.py.
 *
 * Story: Show KG App As Pane (.context/story-map.md, Show Every UI As A Pane).
 */
import type { EnvironmentModuleNode, HotUpdateOptions, Plugin, PluginOption } from 'vite'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import config from '../../../../../panel/apps/guidance_panel/vite.config'

// Some of the 24 page files the hot deploy of 2026-12-17 changed at once (debug-20261217T014500.md).
const CHANGED = [
  '../knowledge_graph/KnowledgeGraphPane.tsx',
  '../knowledge_graph/explorer/load-status.ts',
  '../knowledge_graph/explorer/explorer-filter.ts',
  'guidance-page.tsx',
  'guidance-page.css',
]

type Sent = { type: string; path?: string }

// The client environment of the page's dev server, as far as a hotUpdate hook reaches it: its name and what it sends
// to every open page.
class PageEnvironment {
  readonly name = 'client'
  readonly sent: Sent[] = []
  readonly hot = { send: (payload: Sent) => void this.sent.push(payload) }
}

// The plugins of the config a serving Vite applies, in the order Vite runs their hotUpdate hooks: pre, normal, post.
function servingPlugins(): Plugin[] {
  const flat = (options: PluginOption[]): Plugin[] =>
    options.flatMap(option => (Array.isArray(option) ? flat(option) : option && typeof option === 'object' && 'name' in option ? [option as Plugin] : []))
  const applied = flat((config.plugins ?? []) as PluginOption[]).filter(plugin =>
    typeof plugin.apply === 'function'
      ? plugin.apply({}, { command: 'serve', mode: 'development' })
      : plugin.apply !== 'build',
  )
  const order = (plugin: Plugin): number => {
    const hook = plugin.hotUpdate
    return typeof hook === 'object' && hook.order === 'pre' ? 0 : typeof hook === 'object' && hook.order === 'post' ? 2 : 1
  }
  return applied.filter(plugin => plugin.hotUpdate).sort((a, b) => order(a) - order(b))
}

// One changed file run through the hooks as Vite runs them; answers the modules Vite would then swap into the page.
async function hotUpdate(environment: PageEnvironment, file: string): Promise<EnvironmentModuleNode[]> {
  let modules = [{ id: `/${file}`, file } as unknown as EnvironmentModuleNode]
  for (const plugin of servingPlugins()) {
    const hook = plugin.hotUpdate!
    const handler = typeof hook === 'function' ? hook : hook.handler
    const options = { type: 'update', file, timestamp: Date.now(), modules, read: async () => '', server: {} } as unknown as HotUpdateOptions
    const filtered = await handler.call({ environment } as never, options)
    if (filtered) modules = filtered as EnvironmentModuleNode[]
  }
  return modules
}

describe('Show KG App As Pane', () => {
  describe('The page loads again in full when the code it is served from changes', () => {
    const environment = new PageEnvironment()
    const swapped: EnvironmentModuleNode[] = []
    beforeAll(() => vi.useFakeTimers())
    afterAll(() => vi.useRealTimers())

    it('Given the guidance page is open with the Knowledge Graph app as a pane, served from the worktree the cdd server serves', () => {
      expect(config.server?.port).toBeGreaterThan(0)
    })

    it("When the worktree moves to another commit, which changes many of the page's files at once, as a hot deploy does", async () => {
      for (const file of CHANGED) {
        swapped.push(...(await hotUpdate(environment, file)))
        await vi.advanceTimersByTimeAsync(20)
      }
      expect(environment.sent).toEqual([])
    })

    it('Then the page loads again in full once, after its files stop changing, and every pane runs the new code', async () => {
      await vi.advanceTimersByTimeAsync(2000)
      expect(environment.sent).toEqual([{ type: 'full-reload' }])
    })

    it("But no changed part of the page is swapped into the page while it runs, which stopped a pane whose hooks changed with 'Should have a queue'", () => {
      expect(swapped).toEqual([])
    })
  })
})
