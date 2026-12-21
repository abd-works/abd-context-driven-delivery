// The Files app's acceptance tests for what only the page shows of the file menu's actions and the All files scope, story by
// story as story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-rules-and-violations/open-violations-window/open_violations_window_story.test.md
// and filter-files-in-files-app/filter_files_in_files_app_story.test.md write them. What the session answers, which
// paths may be deleted, which nodes a file or folder holds and which files are in the session's folders, is proved by the Python specs
// (space/session/files/session_files_spec.py, space/session/session_filter_spec.py, space/session/validation/changed_artifact_spec.py,
// space/kanban/kanban_tools_spec.py).
import { render } from '@testing-library/react'
import { createElement } from 'react'
import { describe, expect, it } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'

import { FilesPage } from './files-page'
import { openedInPanel, pageOf } from './panel-of-files'
import { FileExplorerPane } from '../../../file_explorer/file-explorer-pane'


// Seed: the files under the session's workpath, as ticket.files_under_workpath answers them: two the selection lists, one it does not.
const fileOf = (path: string, is_listed = true) => ({ path, exists: true, is_changed: false, link: '', format: 'markdown', fidelities: [], is_listed, is_in_changes: false, hidden_by_formats: [] })
const WORKPATH_FILES = [fileOf('.context/story-map.md'), fileOf('docs/notes.md'), fileOf('docs/plain.txt', false)]
// Seed: every file in the session's folders, as session.all_files answers them.
const ALL_FILES = [...WORKPATH_FILES, fileOf('c/vb/hr/e/story-1.md'), fileOf('scratch/todo.txt')]
// Seed: the story map's violation of verb-noun-format at line 12, as ticket.violations_of answers it.
const VIOLATION = { rule: 'verb-noun-format', practice: 'stories', node_id: 'node-1', subject: '', location: '.context/story-map.md', line: 12, end_line: 12, message: 'Name the story with a verb', severity: 'violation', scope: '', source: [] }
const VIOLATIONS = { path: '.sessions/release-2/validation-reports', rules: [{ fidelity: { slug: 'stories-story-map' }, rule: { slug: 'verb-noun-format' }, count: 1, violations: [{ violation: VIOLATION, fix: '', false: '', comment_subject: { anchor: '', about: '' } }] }] }

// Seed: the nodes the graph reads from each file and folder, as the session finds them for session.add_file_to_area: the
// story Pay is in the areas impacted already, and the graph reads nothing from the notes.
const CART = { practice: 'clean_engineering', path: 'shop/cart', name: 'Cart', kind: 'Class' }
const ORDER = { practice: 'clean_engineering', path: 'shop/order', name: 'Order', kind: 'Class' }
const REFUND = { practice: 'clean_engineering', path: 'shop/refund', name: 'Refund', kind: 'Class' }
const CART_SPEC = { practice: 'bdd', path: 'cart-spec', name: 'cart_spec', kind: 'Spec' }
const ADD_ONE_BOOK = { practice: 'stories', path: 'sell-books/fill-cart/add-book/add-one-book', name: 'Add one book', kind: 'Scenario' }
const SELL_BOOKS = { practice: 'stories', path: 'sell-books', name: 'Sell Books', kind: 'Epic' }
const SCENARIOS_FILE = 'story_tests/sell-books/fill-cart/fill_cart_story.test.md'
const NODES_READ_FROM: Record<string, (typeof CART)[]> = {
  'shop/cart.py': [CART],
  'shop/orders.py': [ORDER, REFUND],
  shop: [{ practice: 'clean_engineering', path: 'shop', name: 'shop', kind: 'Package' }, CART_SPEC],
  [SCENARIOS_FILE]: [ADD_ONE_BOOK],
  '.context/story-map.md': [SELL_BOOKS],
  'shop/returns.py': [{ practice: 'clean_engineering', path: 'shop/returns', name: 'Returns', kind: 'Class' }],
  'docs/notes.md': [],
  'shop/many.py': [CART, ORDER, REFUND, { ...CART, path: 'shop/wish', name: 'Wish' }, { ...CART, path: 'shop/gift', name: 'Gift' }],
}
const PAY = 'sell-books/fill-cart/pay'

const LINK = '?chat=chat-1'

// The Files app's page against a fake of its own server: each post answers what the route would, and is kept in order.
class FakeFilesServer implements CddApi {
  readonly posts: { path: string; body: Record<string, unknown> }[] = []
  refused: Record<string, string> = {}
  // Why session.check_changed_artifact puts the check off, as it answers while another call changes the session's graph.
  putOff = ''
  // The session's areas, as session.json keeps them and session.areas answers them.
  areas: Record<string, Record<string, string[]>> = { primary_area_of_change: {}, areas_impacted: { stories: [PAY] }, areas_depended_on: {} }

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    this.posts.push({ path, body })
    const refusal = Object.entries(this.refused).find(([ending]) => path.endsWith(ending))
    if (refusal) throw new Error(refusal[1])
    if (path.startsWith('/session/') && path.endsWith('/show')) return { name: 'release-2', repo_name: 'abd-cdd', branch: 'release-2', root: 'C:/dev/abd-cdd-2' } as Result
    if (path.endsWith('/guidance-selection')) return { version: 1, stages: [], practices: [], formats: { every: [], names: [], enabled: [], master: '', leading: [] }, fidelities: ['stories-story-map'] } as Result
    if (path.endsWith('/guidance-selection-after')) return new Promise(() => undefined)
    if (path.endsWith('/listed-files')) return { files: WORKPATH_FILES.filter(file => file.is_listed), hidden_by_formats: [] } as Result
    if (path.endsWith('/files-under-workpath')) return WORKPATH_FILES as Result
    if (path.endsWith('/all-files')) return ALL_FILES as Result
    if (path.endsWith('/delete-file')) return body.path as Result
    if (path.endsWith('/check-changed-artifact')) return (this.putOff ? { path: body.path, checked: [], put_off: this.putOff } : { path: body.path, checked: String(body.path).startsWith('docs') ? [] : ['stories-story-map'], put_off: '' }) as Result
    if (path.endsWith('/areas')) return structuredClone(this.areas) as Result
    if (path.endsWith('/add-file-to-area')) return this.addedToArea(String(body.path), String(body.area)) as Result
    if (path.endsWith('/violations-of')) return (String(body.path).startsWith('docs') ? { ...VIOLATIONS, rules: [] } : VIOLATIONS) as Result
    return null
  }

  // What session.add_file_to_area answers: each node path holds added to area once, what it held already, and the words
  // the session says of it, which the page shows as they are.
  private addedToArea(path: string, area: string): Record<string, unknown> {
    const held = this.areas[area]!
    const nodes = NODES_READ_FROM[path] ?? []
    const already = nodes.filter(node => held[node.practice]?.includes(node.path))
    const added = nodes.filter(node => !already.includes(node))
    for (const node of added) held[node.practice] = [...(held[node.practice] ?? []), node.path]
    const said = nodes.length ? `${added.map(node => node.name).join(', ')} said by the session` : `${path} reads nothing, said by the session`
    return { path, area, added, already_held: already, said }
  }

  posted(ending: string): { path: string; body: Record<string, unknown> }[] {
    return this.posts.filter(post => post.path.endsWith(ending))
  }
}

async function settled(): Promise<void> {
  for (let turn = 0; turn < 8; turn += 1) await new Promise(resolve => setTimeout(resolve, 0))
}

// The page as the person finds it once it opened, with the menu on path where the Person right-clicked.
async function rightClicked(path: string, server = new FakeFilesServer()): Promise<{ page: FilesPage; server: FakeFilesServer }> {
  const page = pageOf(server, 'release-2', LINK)
  openedInPanel(page)()
  await settled()
  page.menu.open(path, 40, 80)
  return { page, server }
}

const toldTheChat = (server: FakeFilesServer): string[] => server.posted('/fix-sending/tell-failure').map(post => String(post.body.failure))

describe('Delete File Or Folder From File Menu', () => {
  describe('with the Person choosing Delete on a file', () => {
    async function askedToDelete(server?: FakeFilesServer) {
      const opened = await rightClicked('docs/notes.md', server)
      opened.page.menu.askToDelete()
      return opened
    }

    it('should ask to confirm, saying it cannot be undone', async () => {
      expect((await askedToDelete()).page.menu.confirmation).toBe('Delete docs/notes.md? This cannot be undone.')
    })

    it('should delete nothing before the Person confirms', async () => {
      expect((await askedToDelete()).server.posted('/delete-file')).toEqual([])
    })

    describe('that the Person confirms', () => {
      async function confirmed(server?: FakeFilesServer) {
        const opened = await askedToDelete(server)
        await opened.page.menu.confirmDelete()
        return opened
      }

      it('should ask the session to delete it', async () => {
        expect((await confirmed()).server.posted('/delete-file').map(post => post.body.path)).toEqual(['docs/notes.md'])
      })

      it('should read the file list again', async () => {
        const { server } = await askedToDelete()
        const listedBefore = server.posted('/files-under-workpath').length
        await (await rightClicked('docs/notes.md', server)).page.menu.confirmDelete()
        expect(server.posted('/files-under-workpath').length).toBeGreaterThan(listedBefore)
      })

      it('should close the menu and the confirmation', async () => {
        expect((await confirmed()).page.state.menu).toBeNull()
      })

      describe('with the session refusing it', () => {
        it('should tell the chat chosen for messages, with the reason', async () => {
          const server = new FakeFilesServer()
          server.refused['/delete-file'] = 'docs/notes.md is outside the session\'s roots'
          const { server: told } = await confirmed(server)
          expect(toldTheChat(told)).toContain("docs/notes.md was not deleted: docs/notes.md is outside the session's roots")
        })
      })
    })

    describe('that the Person cancels', () => {
      it('should delete nothing and close the menu', async () => {
        const { page, server } = await askedToDelete()
        page.menu.close()
        expect([page.state.menu, server.posted('/delete-file')]).toEqual([null, []])
      })
    })
  })
})

describe('Add File Or Folder To Area', () => {
  // The page once the Person added path to area from the menu.
  async function added(path: string, area: string, server = new FakeFilesServer()) {
    const opened = await rightClicked(path, server)
    await opened.page.menu.addToArea(area)
    return opened
  }

  // Scenario: Add a file to an area
  describe('with the file menu open on a file', () => {
    const drawnWith = async (server = new FakeFilesServer()) => {
      const { page } = await rightClicked('shop/cart.py', server)
      return { page, server, view: render(createElement(FileExplorerPane, { page })) }
    }

    it('should offer Add to area with the three areas, the primary area of change first', async () => {
      const { view } = await drawnWith()
      const offered = [...view.getByRole('menu', { name: 'Add to area', hidden: true }).querySelectorAll('button')].map(choice => choice.textContent)
      view.unmount()
      expect(offered).toEqual(['Primary area of change', 'Areas impacted', 'Areas depended on'])
    })

    it('should draw no theme toggle, the guidance panel having the one', async () => {
      const { view } = await drawnWith()
      const toggles = view.container.querySelectorAll('.theme-toggle')
      view.unmount()
      expect(toggles).toHaveLength(0)
    })

    it('should add the file to the area pressed and close the menu', async () => {
      const { page, server, view } = await drawnWith()
      view.getByRole('menuitem', { name: 'Areas impacted', hidden: true }).click()
      await settled()
      view.unmount()
      expect([server.areas.areas_impacted, page.state.menu]).toEqual([{ stories: [PAY], clean_engineering: ['shop/cart'] }, null])
    })
  })

  it('should say what the session says it added', async () => {
    expect((await added('shop/cart.py', 'areas_impacted')).page.state.toasts).toEqual(['Cart said by the session'])
  })

  // Scenario Outline: Add what a file or folder holds
  describe.each([
    ['a package of two classes', 'shop', { clean_engineering: ['shop'], bdd: ['cart-spec'] }],
    ['a code file of two classes', 'shop/orders.py', { clean_engineering: ['shop/order', 'shop/refund'] }],
    ['a scenarios file', SCENARIOS_FILE, { stories: [ADD_ONE_BOOK.path] }],
    ['the story map', '.context/story-map.md', { stories: ['sell-books'] }],
  ])('with %s', (_what, path, held) => {
    it('should add it through the session in one call', async () => {
      const { server } = await added(path, 'primary_area_of_change')
      expect([server.areas.primary_area_of_change, server.posted('/add-file-to-area').map(post => post.body)]).toEqual([held, [{ path, area: 'primary_area_of_change' }]])
    })
  })

  // Scenario: Keep what the area already holds once
  describe('with a file whose node the area already holds', () => {
    async function addedAgain(path = 'shop/cart.py') {
      const server = new FakeFilesServer()
      server.areas.areas_impacted = { clean_engineering: ['shop/cart', 'shop/refund'] }
      return added(path, 'areas_impacted', server)
    }

    it('should keep it once', async () => {
      expect((await addedAgain()).server.areas.areas_impacted).toEqual({ clean_engineering: ['shop/cart', 'shop/refund'] })
    })

  })

  // Scenario: Add a file the graph has not read yet. That the session reads it first is proved by session_filter_spec.py.
  it('should add a file the session had to read first', async () => {
    expect((await added('shop/returns.py', 'primary_area_of_change')).server.areas.primary_area_of_change).toEqual({ clean_engineering: ['shop/returns'] })
  })

  // Scenario: Refuse a file the graph reads nothing from
  describe('with a file the graph reads nothing from', () => {
    it('should say what the session says of it', async () => {
      expect((await added('docs/notes.md', 'areas_depended_on')).page.state.toasts).toEqual(['docs/notes.md reads nothing, said by the session'])
    })

    it('should leave the area as it was', async () => {
      expect((await added('docs/notes.md', 'areas_depended_on')).server.areas.areas_depended_on).toEqual({})
    })
  })

  // Scenario: Refuse a file deleted since it was listed
  describe('with a file deleted since it was listed', () => {
    async function refused() {
      const server = new FakeFilesServer()
      server.refused['/add-file-to-area'] = 'nothing at shop/old_cart.py'
      return added('shop/old_cart.py', 'areas_impacted', server)
    }

    it('should tell the person and the chat chosen for messages, with the reason', async () => {
      const { page, server } = await refused()
      const said = 'shop/old_cart.py was not added to Areas impacted: nothing at shop/old_cart.py'
      expect([page.state.failures.map(shown => shown.failure), toldTheChat(server)]).toEqual([[said], [said]])
    })

    it('should leave the area as it was', async () => {
      expect((await refused()).server.areas.areas_impacted).toEqual({ stories: [PAY] })
    })
  })

  // The graph view shows only the session's areas once they hold a node (session.graph_trees).
  describe('with the graph view shown', () => {
    async function treesReadAfterAdding(path: string) {
      const server = new FakeFilesServer()
      const page = pageOf(server, 'release-2', LINK)
      const stop = openedInPanel(page)
      await settled()
      page.fileBar.show('graph')
      await settled()
      const readBefore = server.posted('/graph-trees').length
      page.menu.open(path, 40, 80)
      await page.menu.addToArea('areas_impacted')
      await settled()
      stop()
      return server.posted('/graph-trees').length - readBefore
    }

    it('should read the graph again once a node was added', async () => {
      expect(await treesReadAfterAdding('shop/cart.py')).toBe(1)
    })

    it('should leave it as read when nothing was added', async () => {
      expect(await treesReadAfterAdding('docs/notes.md')).toBe(0)
    })
  })

  // Card 17d7688e8ff0, step 6: the Knowledge Graph's tree is the page's, and the session narrows it to its areas too.
  describe('with the Knowledge Graph shown and the files listed in folders', () => {
    it('should read the Knowledge Graph\'s trees again once a node was added', async () => {
      const server = new FakeFilesServer()
      const page = pageOf(server, 'release-2', LINK)
      const joined = page.tree.joinedBy({
        wanted: () => (page.graph.paths.length ? { filter: { types: ['Epic'] }, paths: page.graph.paths, answeredFor: '' } : null),
        readsWhole: async reading => void (await reading),
      })
      const stop = openedInPanel(page)
      await settled()
      page.tree.wantChecked()
      await settled()
      const readBefore = server.posted('/graph-trees').length
      page.menu.open('shop/cart.py', 40, 80)
      await page.menu.addToArea('areas_impacted')
      await settled()
      stop()
      joined.leave()
      expect(server.posted('/graph-trees').length - readBefore).toBe(1)
    })
  })
})

describe('Validate File Or Folder From File Menu', () => {
  it('should ask the session to validate the file or folder, as one the person named', async () => {
    const { page, server } = await rightClicked('.context')
    await page.menu.validate()
    expect(server.posted('/check-changed-artifact').map(post => [post.body.path, post.body.named_by_person])).toEqual([['.context', true]])
  })

  it('should say which fidelities checked it', async () => {
    const { page } = await rightClicked('.context/story-map.md')
    await page.menu.validate()
    expect(page.state.toasts).toContain('Validated .context/story-map.md with stories-story-map')
  })

  it('should say so when no fidelity the session shows declares it', async () => {
    const { page } = await rightClicked('docs/notes.md')
    await page.menu.validate()
    expect(page.state.toasts).toContain('No fidelity the session shows declares docs/notes.md')
  })

  // Defect #121: a check that arrives while another call changes the session's graph is put off, never waited for.
  it('should say it is validated later when the session puts the check off', async () => {
    const server = new FakeFilesServer()
    server.putOff = "the session's graph is being changed by another call; the file is checked once that change ends"
    const { page } = await rightClicked('.context/story-map.md', server)
    await page.menu.validate()
    expect(page.state.toasts).toContain(`.context/story-map.md is validated later: ${server.putOff}`)
  })
})

describe('Display Violations Of File Or Folder', () => {
  it('should show the rules the reports find broken in it', async () => {
    const { page } = await rightClicked('.context/story-map.md')
    await page.menu.showViolations()
    expect(page.state.violations?.report.rules.map(rule => rule.rule.slug)).toEqual(['verb-noun-format'])
  })

  it('should ask the ticket for the violations of that path', async () => {
    const { page, server } = await rightClicked('.context')
    await page.menu.showViolations()
    expect(server.posted('/violations-of').map(post => post.body.path)).toEqual(['.context'])
  })

  it('should say so when no rule is broken there', async () => {
    const { page } = await rightClicked('docs/notes.md')
    await page.menu.showViolations()
    expect(page.violationsNote).toBe('No rule is broken in docs/notes.md')
  })

  describe('with a violation the Person presses', () => {
    it('should open its file at its line', async () => {
      const { page } = await rightClicked('.context/story-map.md')
      await page.menu.showViolations()
      await page.openViolation(VIOLATION)
      expect([page.state.openPath, page.linesShownIn('.context/story-map.md')]).toEqual(['.context/story-map.md', [{ start: 12, end: 12 }]])
    })
  })
})

describe('List Every File In Session Folders', () => {
  async function everything() {
    const page = pageOf(new FakeFilesServer(), 'release-2', LINK)
    openedInPanel(page)()
    await settled()
    page.showScope('all')
    await settled()
    return page
  }

  it('should list every file in the session\'s folders, the session says the selection shows', async () => {
    expect((await everything()).fileBar.entries.map(entry => entry.path)).toEqual(ALL_FILES.filter(file => file.is_listed).map(file => file.path))
  })

  // Found by the e2e twin (act-on-files-from-file-menu.story.ui_e2e_spec.py): a session whose formats chosen leave out
  // every file it declares listed nothing in All files, saying none of the files is in the formats chosen.
  describe('with the selection listing no file', () => {
    class NothingSelectedServer extends FakeFilesServer {
      override async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
        if (path.endsWith('/listed-files')) return { files: [], hidden_by_formats: [] } as Result
        if (path.endsWith('/files-under-workpath')) return [] as Result
        return super.post<Result>(path, body)
      }
    }

    it("should draw every file in the session's folders the session says the selection shows", async () => {
      const page = pageOf(new NothingSelectedServer(), 'release-2', LINK)
      const stop = openedInPanel(page)
      const view = render(createElement(FileExplorerPane, { page }))
      await settled()
      page.showScope('all')
      page.fileBar.show('list')
      await settled()
      const drawn = [...view.container.querySelectorAll('button.file-entry')].map(entry => entry.getAttribute('title'))
      view.unmount()
      stop()
      expect(drawn.sort()).toEqual(ALL_FILES.filter(file => file.is_listed).map(file => file.path).sort())
    })
  })

  describe('that the Person leaves for All session files', () => {
    it('should list again only the files the selection lists', async () => {
      const page = await everything()
      page.showScope('session')
      await settled()
      expect(page.fileBar.entries.map(entry => entry.path)).toEqual(['.context/story-map.md', 'docs/notes.md'])
    })
  })
})
