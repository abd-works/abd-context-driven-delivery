// Switch File Bar Between Folders And List, as
// story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md writes it. Only the
// page shows it: the session answers the same files either way, so it has no step in the Python story tiers.
import { beforeEach, describe, expect, it } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'
import type { FileEntryData } from '../../../../../space/session/web/generated/session'

import { entryClassesOf, publishedOf, treeOf, type FileFolder } from './file-bar'
import { FilesPage } from './files-page'
import { openedInPanel, pageOf } from './panel-of-files'
import { FILE_BAR_WIDTH } from './files-state'

const STORY_MAP = '.context/story-map.md'
const ORDER = 'src/checkout/order.py'
const CART = 'src/checkout/cart.py'
const SKETCH = '.context/checkout-flow-sketch.md'

// The files the page lists, as session.listed_files answers them: each once, while the page asks for a fidelity.
const listedOf = (body: Record<string, unknown> | undefined, files: FileEntryData[]) => ({
  files: ((body?.fidelities as string[] | undefined) ?? []).length ? files.filter((file, index) => files.findIndex(other => other.path === file.path) === index) : [],
  hidden_by_formats: [],
})

// The session's guidance selection, which covers the story map and never changes while the page shows.
const selected = (path: string) => (path.endsWith('/guidance-selection') ? { version: 1, fidelities: ['stories-story-map'], stages: [], practices: [], formats: { every: [], names: [], enabled: [], master: '', leading: [] } } : null)

// Listed, and the session's own work exactly when the branch changed it, as the session answers a file in a repository.
const entry = (path: string, is_changed = false): FileEntryData => ({ path, exists: true, is_changed, link: '', published_kind: '', published_name: '', format: '', fidelities: [], is_listed: true, is_in_changes: is_changed, hidden_by_formats: [] }) as FileEntryData

// The Files app's server, answering the session's files in the order the link names them, and nothing else; each file
// the branch changed unless named unchanged, so This session lists it.
class FakeFilesServer implements CddApi {
  constructor(private readonly unchanged: string[] = []) {}

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    if (path.startsWith('/session/') && path.endsWith('/show')) return { practices: { every: [] } } as Result
    const changed = (named: string) => entry(named, !this.unchanged.includes(named))
    if (path.endsWith('/listed-files')) return listedOf(body, [changed(STORY_MAP), changed(ORDER), changed(CART)]) as Result
    return selected(path) as Result | null
  }
}

// The Files app's server for a project in a plain folder: the session works in no git repository, so no file is
// changed, and its own work is each file a fidelity declares or holds that is there; cart.py is declared but not
// generated yet, the session's sketch is every fidelity's, and a note under the root belongs to no fidelity.
class PlainFolderServer implements CddApi {
  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    if (path.startsWith('/session/') && path.endsWith('/show')) return { practices: { every: [] }, is_repository: false } as Result
    const work = (named: string) => ({ ...entry(named), is_in_changes: true })
    const missing = { ...entry(CART), exists: false }
    if (path.endsWith('/listed-files')) return listedOf(body, [work(STORY_MAP), work(ORDER), missing, work(SKETCH), entry('notes/plain.txt')]) as Result
    if (path.endsWith('/files-under-workpath')) return [{ ...work(STORY_MAP), fidelities: ['stories-story-map'] }, { ...work(SKETCH), fidelities: ['stories-story-map'] }, entry('notes/plain.txt')] as Result
    return selected(path) as Result | null
  }
}

// The page with its files listed and order.py open, listing This session, as the person finds it once they press it.
async function pageWithOrderOpen(server: CddApi = new FakeFilesServer()): Promise<FilesPage> {
  const page = pageOf(server, 'checkout-flow', `?file=${ORDER}`)
  openedInPanel(page)()
  await new Promise(resolve => setTimeout(resolve, 0))
  page.showScope('changes')
  await new Promise(resolve => setTimeout(resolve, 0))
  return page
}

const named = (folder: FileFolder | undefined): string[] => folder?.files.map(each => each.path) ?? []

const allFolders = (folder: FileFolder): FileFolder[] => folder.folders.flatMap(inner => [inner, ...allFolders(inner)])

function folderShown(page: FilesPage, path: string): FileFolder | undefined {
  return allFolders(page.fileBar.tree).find(folder => folder.path === path)
}

describe('Switch File Bar Between Folders And List', () => {
  describe('with order.py open', () => {
    describe('that has the file bar collapsed', () => {
      it('should show only its buttons', async () => {
        const page = await pageWithOrderOpen()
        page.fileBar.toggle()
        expect(page.state.fileBar.isOpen).toBe(false)
      })

      it('should list the files again once expanded', async () => {
        const page = await pageWithOrderOpen()
        page.fileBar.toggle()
        page.fileBar.toggle()
        expect([page.state.fileBar.isOpen, page.state.entries.map(each => each.path)]).toEqual([true, [STORY_MAP, ORDER, CART]])
      })
    })

    describe('that has the file bar shown as folders', () => {
      it('should show each folder the files are in at the top of the tree', async () => {
        const page = await pageWithOrderOpen()
        page.fileBar.show('folders')
        expect(page.fileBar.tree.folders.map(folder => folder.name)).toEqual(['.context', 'src/checkout'])
      })

      it("should open the open file's folder, showing its files", async () => {
        const page = await pageWithOrderOpen()
        page.fileBar.show('folders')
        expect([page.fileBar.isOpen(folderShown(page, 'src/checkout')!), named(folderShown(page, 'src/checkout'))]).toEqual([true, [CART, ORDER]])
      })

      it('should keep every other top folder closed, as every folder starts closed', async () => {
        const page = await pageWithOrderOpen()
        page.fileBar.show('folders')
        expect(page.fileBar.isOpen(folderShown(page, '.context')!)).toBe(false)
      })

      it('should list the files in the order the link names them once shown as a list again', async () => {
        const page = await pageWithOrderOpen()
        page.fileBar.show('folders')
        page.fileBar.show('list')
        expect([page.state.fileBar.view, page.state.entries.map(each => each.path)]).toEqual(['list', [STORY_MAP, ORDER, CART]])
      })
    })

    describe('that has a folder opened and closed again', () => {
      const closedAgain = async () => {
        const page = await pageWithOrderOpen()
        page.fileBar.toggleFolder(folderShown(page, '.context')!)
        page.fileBar.toggleFolder(folderShown(page, '.context')!)
        return page
      }

      it('should hide its files', async () => {
        const page = await closedAgain()
        expect(page.fileBar.isOpen(folderShown(page, '.context')!)).toBe(false)
      })

      it('should show them once opened again', async () => {
        const page = await closedAgain()
        page.fileBar.toggleFolder(folderShown(page, '.context')!)
        expect(page.fileBar.isOpen(folderShown(page, '.context')!)).toBe(true)
      })

      it('should keep it closed once a filter changes the files listed', async () => {
        const page = await closedAgain()
        page.store.change(state => ({ entries: state.entries.slice(1) }))
        page.store.change(state => ({ entries: [entry(STORY_MAP, true), ...state.entries] }))
        expect(page.fileBar.isOpen(folderShown(page, '.context')!)).toBe(false)
      })
    })
  })
})

describe('Resize File Bar', () => {
  // Each example starts in a browser that remembers no width.
  beforeEach(() => window.localStorage.clear())

  it('should start at its usual width', async () => {
    expect((await pageWithOrderOpen()).state.fileBar.width).toBe(FILE_BAR_WIDTH.usual)
  })

  describe('that the Person drags wider', () => {
    it('should take the width it was dragged to', async () => {
      const page = await pageWithOrderOpen()
      page.fileBar.resize(420)
      expect(page.state.fileBar.width).toBe(420)
    })

    it('should open the next page at that width', async () => {
      ;(await pageWithOrderOpen()).fileBar.resize(420)
      expect((await pageWithOrderOpen()).state.fileBar.width).toBe(420)
    })
  })

  describe('that the Person drags past either end', () => {
    it('should stop at its narrowest width', async () => {
      const page = await pageWithOrderOpen()
      page.fileBar.resize(20)
      expect(page.state.fileBar.width).toBe(FILE_BAR_WIDTH.narrowest)
    })

    it('should stop at its widest width', async () => {
      const page = await pageWithOrderOpen()
      page.fileBar.resize(5000)
      expect(page.state.fileBar.width).toBe(FILE_BAR_WIDTH.widest)
    })
  })
})

describe('List This Session Or All Session Files', () => {
  describe('with order.py changed and the story map and cart.py not', () => {
    const onlyOrderChanged = () => pageWithOrderOpen(new FakeFilesServer([STORY_MAP, CART]))

    describe('that lists This session', () => {
      it('should list order.py alone', async () => {
        const page = await onlyOrderChanged()
        expect(page.fileBar.entries.map(each => each.path)).toEqual([ORDER])
      })

      it('should show only its folder in the folder tree', async () => {
        const page = await onlyOrderChanged()
        expect(page.fileBar.tree.folders.map(folder => folder.name)).toEqual(['src/checkout'])
      })
    })
  })

  // Reported 2026-11-18 (Nov 18 demo): in a plain folder This session listed nothing, as no branch changes any file.
  describe('with a project that is no git repository', () => {
    const plainFolder = async () => {
      const page = await pageWithOrderOpen(new PlainFolderServer())
      await new Promise(resolve => setTimeout(resolve, 0))
      return page
    }

    describe('that lists This session', () => {
      it('should list the files its fidelities declare that are there, a file of none left out', async () => {
        const page = await plainFolder()
        expect(page.fileBar.entries.map(each => each.path)).toEqual([STORY_MAP, ORDER, SKETCH])
      })
    })
  })

  // The page draws what session.all_files decides, which lists every file whatever is selected (the person, 2026-12-05).
  it('should list in All files only the files the session says it shows', () => {
    const page = pageOf(new FakeFilesServer(), 'checkout-flow')
    page.store.change(() => ({ scope: 'all', everyFile: [entry(STORY_MAP), { ...entry('package.json'), is_listed: false }] }))
    expect(page.fileBar.entries.map(each => each.path)).toEqual([STORY_MAP])
  })

  // Mockup saw All files say the branch changed none of the files while the session's 8,203 files were on their way (2026-12-11).
  it('should be reading every file in All files until the session answers', () => {
    const page = pageOf(new FakeFilesServer(), 'checkout-flow')
    page.store.change(() => ({ scope: 'all', everyFile: null }))
    expect(page.fileBar.isReadingEveryFile).toBe(true)
  })

  it('should stop reading every file in All files once the session answers', () => {
    const page = pageOf(new FakeFilesServer(), 'checkout-flow')
    page.store.change(() => ({ scope: 'all', everyFile: [entry(STORY_MAP)] }))
    expect(page.fileBar.isReadingEveryFile).toBe(false)
  })

  it('should keep a published design canvas in This session, which opens at its link', () => {
    const canvas = { path: 'design-canvas/version-1/project/canvas.json', exists: true, is_changed: false, link: 'https://claude.ai/artifact/canvas', published_kind: 'design canvas' } as FileEntryData
    const page = pageOf(new FakeFilesServer(), 'checkout-flow')
    page.store.change(() => ({ scope: 'changes', entries: [canvas, entry(CART)] }))
    expect(page.fileBar.entries).toEqual([canvas])
  })
})

describe('folder tree of the files', () => {
  it('should nest each folder in the folder it is in', () => {
    const tree = treeOf([entry('src/checkout/order.py'), entry('src/pay/card.py'), entry('src/main.py')])
    expect([tree.folders.map(folder => folder.name), tree.folders[0]!.folders.map(folder => folder.name), named(tree.folders[0])]).toEqual([['src'], ['checkout', 'pay'], ['src/main.py']])
  })

  it('should join a folder that holds only one folder to it, as one row', () => {
    const [docs] = treeOf([entry('docs/guide/intro.md'), entry('docs/guide/setup.md')]).folders
    expect([docs!.path, docs!.name, named(docs)]).toEqual(['docs/guide', 'docs/guide', ['docs/guide/intro.md', 'docs/guide/setup.md']])
  })

  it('should sort folders and files by name, as Explorer does', () => {
    const tree = treeOf([entry('b/z.py'), entry('b/a.py'), entry('a/x.py')])
    expect([tree.folders.map(folder => folder.name), named(tree.folders[1])]).toEqual([['a', 'b'], ['b/a.py', 'b/z.py']])
  })

  it('should keep a file at the top at the top of the tree', () => {
    expect(named(treeOf([entry('README.md')]))).toEqual(['README.md'])
  })

  it('should open every folder down to the open file once shown as folders, a closed one included', async () => {
    const page = pageOf(new NestedFilesServer(), 'checkout-flow', `?file=src/checkout/order.py`)
    openedInPanel(page)()
    await new Promise(resolve => setTimeout(resolve, 0))
    page.showScope('changes')
    await new Promise(resolve => setTimeout(resolve, 0))
    page.fileBar.toggleFolder(folderShown(page, 'src/checkout')!)
    page.fileBar.show('folders')
    expect(page.fileBar.isOpen(folderShown(page, 'src/checkout')!)).toBe(true)
  })
})

// Keep Folders Open In Files App, the person 2026-12-02, as
// story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md
// writes it: the tree shows only its top folders, each closed, a folder opens one level, and each folder keeps the
// state the person gave it while a filter changes the files listed.
describe('Keep Folders Open In Files App', () => {
  const SESSION_LOG = '.sessions/checkout-flow/session.log'
  const CANVAS_VERSIONS = 'design/ux/design-canvas/versions.json'
  const CANVAS = 'design/ux/design-canvas/version-1/project/canvas.json'
  const NOTE = 'design/.context/notes.md'

  // A page listing a tree of top folders, .sessions and design, each holding folders of its own.
  function pageListing(paths: string[]): FilesPage {
    const page = pageOf(new FakeFilesServer(), 'checkout-flow')
    page.store.change(() => ({ scope: 'session', entries: paths.map(path => entry(path)) }))
    return page
  }
  const isOpenAt = (page: FilesPage, path: string): boolean => page.fileBar.isOpen(folderShown(page, path)!)

  describe('with a tree of nested folders', () => {
    const page = () => pageListing([SESSION_LOG, NOTE, CANVAS_VERSIONS, CANVAS])

    it('should close each top folder as the tree shows', () => {
      const shown = page()
      expect(['.sessions/checkout-flow', 'design'].map(path => isOpenAt(shown, path))).toEqual([false, false])
    })

    it('should close each folder inside a top folder as the tree shows', () => {
      const shown = page()
      expect(['design/.context', 'design/ux/design-canvas'].map(path => isOpenAt(shown, path))).toEqual([false, false])
    })

    describe('that has a folder inside a top folder opened', () => {
      it('should open it', () => {
        const shown = page()
        shown.fileBar.toggleFolder(folderShown(shown, 'design/ux/design-canvas')!)
        expect(isOpenAt(shown, 'design/ux/design-canvas')).toBe(true)
      })

      it('should keep the folder inside it closed', () => {
        const shown = page()
        shown.fileBar.toggleFolder(folderShown(shown, 'design/ux/design-canvas')!)
        expect(isOpenAt(shown, 'design/ux/design-canvas/version-1/project')).toBe(false)
      })

      it('should keep it open once a filter changes the files listed', () => {
        const shown = page()
        shown.fileBar.toggleFolder(folderShown(shown, 'design/ux/design-canvas')!)
        shown.store.change(state => ({ entries: state.entries.filter(each => each.path !== NOTE) }))
        shown.store.change(state => ({ entries: [...state.entries, entry(NOTE)] }))
        expect(isOpenAt(shown, 'design/ux/design-canvas')).toBe(true)
      })

      it('should keep it open once a filter shows it apart from the folder it held alone', () => {
        const shown = pageListing([NOTE, CANVAS])
        shown.fileBar.toggleFolder(folderShown(shown, 'design/ux/design-canvas/version-1/project')!)
        shown.store.change(state => ({ entries: [...state.entries, entry(CANVAS_VERSIONS)] }))
        expect(isOpenAt(shown, 'design/ux/design-canvas')).toBe(true)
      })
    })

    it('should open on Session files, those of the chosen stages, practices and formats', async () => {
      const opened = pageOf(new FakeFilesServer(), 'checkout-flow')
      openedInPanel(opened)()
      await new Promise(resolve => setTimeout(resolve, 0))
      expect(opened.state.scope).toBe('session')
    })

    it('should mark each folder holding a changed file, at any depth, and no other', () => {
      const shown = pageListing([NOTE, CANVAS])
      shown.store.change(state => ({ entries: [...state.entries.filter(each => each.path !== CANVAS), entry(CANVAS, true)] }))
      expect(['design', 'design/.context'].map(path => shown.fileBar.holdsChange(folderShown(shown, path)!))).toEqual([true, false])
    })

    // View Changes In Every UI, "The File Explorer shows changed files in orange": changed means changed since the last
    // commit, as the panel's Changes counts and lists them, not changed by the branch against main (card 693e8979e4f3,
    // walked: every folder the branch touched showed orange while Changes listed one file).
    it('should mark a file changed since the last commit, and not one the branch changed and committed', () => {
      const shown = pageListing([NOTE, CANVAS])
      shown.store.change(state => ({ entries: [...state.entries.filter(each => each.path !== CANVAS && each.path !== NOTE), { ...entry(CANVAS), is_in_changes: true }, { ...entry(NOTE), is_changed: true }] }))
      expect(['design', 'design/.context'].map(path => shown.fileBar.holdsChange(folderShown(shown, path)!))).toEqual([true, false])
    })

    describe('that has a top folder opened and closed again', () => {
      it('should keep it closed once a filter changes the files listed', () => {
        const shown = page()
        shown.fileBar.toggleFolder(folderShown(shown, 'design')!)
        shown.fileBar.toggleFolder(folderShown(shown, 'design')!)
        shown.store.change(state => ({ entries: state.entries.filter(each => each.path !== NOTE) }))
        shown.store.change(state => ({ entries: [...state.entries, entry(NOTE)] }))
        expect(isOpenAt(shown, 'design')).toBe(false)
      })
    })
  })
})

// Filter Files By Format In Files App and Open Whiteboard In Files App, requested 2026-11-16, as
// story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md and
// .../open-files-in-files-app/open_files_in_files_app_story.test.md write them: the session answers each file's link; only
// the page decides where it sits in the tree and what pressing it opens.
const linked = (path: string, link: string, published_kind: string): FileEntryData => ({ ...entry(path), link, published_kind })
const unpublished = (path: string, published_kind: string): FileEntryData => ({ ...entry(path), published_kind })

describe('a design canvas in the file bar', () => {
  const CANVAS = 'work/design-canvas/version-2/project/canvas.json'

  describe('with version-2 published at its link', () => {
    const canvas = linked(CANVAS, 'https://claude.ai/artifact/checkout-canvas', 'design canvas')

    it('should sit in its design-canvas folder, beside versions.json', () => {
      const tree = treeOf([canvas, entry('work/design-canvas/versions.json')])
      expect(named(tree.folders[0])).toEqual([CANVAS, 'work/design-canvas/versions.json'])
    })

    it('should be named by the title it is published under, as the session sends it', () => {
      expect(publishedOf({ ...canvas, published_name: 'ux-mockup.version-2' })?.name).toBe('ux-mockup.version-2')
    })

    it('should be named ux-mockup, with no version, when the canvas is kept as one', () => {
      expect(publishedOf({ ...canvas, published_name: 'ux-mockup' })?.name).toBe('ux-mockup')
    })

    it('should be named by its version when the session sends no title', () => {
      expect(publishedOf({ ...canvas, published_name: '' })?.name).toBe('version-2')
    })

    it('should open the design canvas at its link', () => {
      expect(publishedOf(canvas)?.link).toBe('https://claude.ai/artifact/checkout-canvas')
    })
  })

  describe('with version-2 not published yet', () => {
    it('should still be a design canvas, opening nothing rather than its canvas.json', () => {
      expect([publishedOf(unpublished(CANVAS, 'design canvas'))?.kind, publishedOf(unpublished(CANVAS, 'design canvas'))?.link]).toEqual(['design canvas', ''])
    })
  })

  it('should leave any other file to open as a file', () => {
    expect(publishedOf(entry('work/design-canvas/versions.json'))).toBeNull()
  })
})

describe('a whiteboard file in the file bar', () => {
  const WHITEBOARD = '.context/story-map.whiteboard'

  describe('with its board in Claude', () => {
    const whiteboard = linked(WHITEBOARD, 'https://claude.ai/artifact/story-board', 'whiteboard')

    it('should be named story-map, marked as a whiteboard', () => {
      expect([publishedOf(whiteboard)?.name, publishedOf(whiteboard)?.kind]).toEqual(['story-map', 'whiteboard'])
    })

    it('should open its board', () => {
      expect(publishedOf(whiteboard)?.link).toBe('https://claude.ai/artifact/story-board')
    })

    it('should sit in the folder the file is in', () => {
      expect(treeOf([whiteboard]).folders.map(folder => folder.path)).toEqual(['.context'])
    })
  })

  describe('with no board yet', () => {
    it('should open nothing rather than the file', () => {
      expect([publishedOf(unpublished(WHITEBOARD, 'whiteboard'))?.kind, publishedOf(unpublished(WHITEBOARD, 'whiteboard'))?.link]).toEqual(['whiteboard', ''])
    })
  })

  // Found on 2026-11-22 (e2e tier): the story map fidelity declares thin-slice.whiteboard, which was not on disk, and
  // the bar showed it as a file to open, where every other file not on disk is marked missing.
  describe('that is not on disk', () => {
    it('should be marked missing, as any file not on disk is', () => {
      expect(entryClassesOf({ ...unpublished(WHITEBOARD, 'whiteboard'), exists: false }, false).split(' ')).toContain('is-missing')
    })
  })

  describe('that is on disk', () => {
    it('should be marked as a whiteboard, not missing', () => {
      expect(entryClassesOf(unpublished(WHITEBOARD, 'whiteboard'), false)).toBe('file-entry is-whiteboard')
    })
  })
})

// A server answering files the branch changed in nested folders, src holding a file of its own beside two folders.
class NestedFilesServer implements CddApi {
  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    if (path.startsWith('/session/') && path.endsWith('/show')) return { practices: { every: [] } } as Result
    if (path.endsWith('/listed-files')) return listedOf(body, [entry('src/main.py', true), entry('src/checkout/order.py', true), entry('src/pay/card.py', true)]) as Result
    return selected(path) as Result | null
  }
}
