// Examples of the base's open nodes of a page that holds them itself (PageOpenNodes, template
// harness/graph/open-nodes.ts), as a whole root's page does: the session told of a change once the person pauses, a
// change sent at once, and the nodes a read answered for one of the pages it named.
// Run from panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web/page-open-nodes.spec.ts
import { describe, expect, it } from 'vitest'

import { PageOpenNodes, heldOf, heldOn } from '@cdd/harness/graph/open-nodes'

const PAUSE = 5
const paused = () => new Promise(resolve => setTimeout(resolve, PAUSE * 4))

// A session that keeps what it is sent, or refuses it.
function session(refusal: string | null = null) {
  const sent: [string, string[], string[]][] = []
  return { sent, graphNodesShown: async (page: string, opened: string[], closed: string[]) => {
    if (refusal) throw new Error(refusal)
    sent.push([page, opened, closed])
    return null
  } }
}

// A session that keeps the entries that are no node it is sent too.
function sessionOfEntries() {
  const sent: [string, string[] | undefined, string[] | undefined][] = []
  return { sent, graphNodesShown: async (page: string, _opened: string[], _closed: string[], openedEntries?: string[], closedEntries?: string[]) => {
    sent.push([page, openedEntries, closedEntries])
    return null
  } }
}

const NOTHING_HELD = { openNodeIds: [], closedNodeIds: [], openEntries: [], closedEntries: [] }

function answeredPage(kept: { graphNodesShown: PageOpenNodesSent } = session(), failed: string[] = []) {
  const page = new PageOpenNodes('library', () => kept, (reason, doing) => failed.push(`${doing}: ${reason}`), PAUSE)
  page.answered(NOTHING_HELD)
  return page
}

type PageOpenNodesSent = (page: string, opened: string[], closed: string[], openedEntries?: string[], closedEntries?: string[]) => Promise<unknown>

describe('the nodes a page shows open, against those it showed before', () => {
  it('should send each opened and each closed since together once the person pauses', async () => {
    const kept = session()
    answeredPage(kept).openNow(['a', 'b'], ['b', 'c'])
    await paused()
    expect(kept.sent).toEqual([['library', ['c'], ['a']]])
  })

  it('should send nothing when nothing changed', async () => {
    const kept = session()
    answeredPage(kept).openNow(['a'], ['a'])
    await paused()
    expect(kept.sent).toEqual([])
  })
})

describe('the nodes a page shows closed, against those it showed closed before', () => {
  it('should send each closed since as closed and each opened since as opened', async () => {
    const kept = session()
    answeredPage(kept).closedNow(['lane'], ['ship'])
    await paused()
    expect(kept.sent).toEqual([['library', ['lane'], ['ship']]])
  })
})

// Card cb64efdd777e, the judge's fold fault 1: an entry a page shows that is no node, such as the Story UI's band of
// stories no increment delivers, is kept by the session too, by the key the page names it with.
describe('the entries that are no node a page shows closed, against those it showed closed before', () => {
  it('should send each closed since and each opened since together once the person pauses', async () => {
    const kept = sessionOfEntries()
    answeredPage(kept).entriesClosedNow(['old'], ['unassigned'])
    await paused()
    expect(kept.sent).toEqual([['library', ['old'], ['unassigned']]])
  })

  it('should show each closed at once', () => {
    const page = answeredPage(sessionOfEntries())
    page.entriesClosedNow([], ['unassigned'])
    expect(page.isEntryClosed('unassigned')).toBe(true)
  })

  it('should send no entries with a change of nodes alone', async () => {
    const kept = sessionOfEntries()
    answeredPage(kept).closedNow([], ['lane'])
    await paused()
    expect(kept.sent).toEqual([['library', undefined, undefined]])
  })

  it('should show closed those the session said it keeps closed', () => {
    const page = new PageOpenNodes('library', () => sessionOfEntries(), () => undefined, PAUSE)
    page.answered({ ...NOTHING_HELD, closedEntries: ['unassigned'] })
    expect(page.isEntryClosed('unassigned')).toBe(true)
  })
})

describe('the changes of a page sent at once', () => {
  it('should send them without waiting for the pause, and say the session kept them', async () => {
    const kept = session()
    const page = answeredPage(kept)
    page.close(['lane'])
    expect([await page.keptNow(), kept.sent]).toEqual([true, [['library', [], ['lane']]]])
  })

  it('should say they were not kept when the session refused them, telling the failure', async () => {
    const failed: string[] = []
    const page = answeredPage(session('the server is away'), failed)
    page.close(['lane'])
    expect([await page.keptNow(), failed]).toEqual([false, ['Keeping the nodes opened and closed on library: the server is away']])
  })
})

describe('the nodes a read answered for the pages it named', () => {
  const PAGES = [{ page: 'cards', open_node_ids: ['a'], closed_node_ids: [], open_entries: [], closed_entries: [] }, { page: 'lanes', open_node_ids: [], closed_node_ids: ['l'], open_entries: [], closed_entries: ['unassigned'] }]

  it('should answer those of the page named', () => {
    expect(heldOn(PAGES, 'lanes')).toEqual({ openNodeIds: [], closedNodeIds: ['l'], openEntries: [], closedEntries: ['unassigned'] })
  })

  it('should answer those of one page as it was answered, whatever the session named it', () => {
    expect(heldOf(PAGES[0])).toEqual({ openNodeIds: ['a'], closedNodeIds: [], openEntries: [], closedEntries: [] })
  })

  it('should answer none for a page the read did not name', () => {
    expect(heldOn([], 'lanes')).toBeNull()
  })
})

// Card 1a0d457442ba: while panes are synced, a node opened or closed in one is opened or closed in the others, both ways.
// The page hands its opens and closes to what shares them with the other panes, once the person pauses, beside its one
// send to the session; and shows another pane's in the page alone, sending them to neither.
describe('the nodes a page synced with other panes opens and closes', () => {
  // What shares a page's opens and closes with the panes synced with it, keeping each change handed to it.
  const sharing = () => {
    const shared: [string[], string[]][] = []
    return { shared, sharer: { opened: (opened: string[], closed: string[]) => void shared.push([opened, closed]) } }
  }
  const syncedPage = (kept = session()) => {
    const { shared, sharer } = sharing()
    const page = new PageOpenNodes('library', () => kept, () => undefined, PAUSE, () => sharer, PAUSE)
    page.answered(NOTHING_HELD)
    return { page, shared, kept }
  }

  it('should hand each opened and each closed to the panes it is synced with once the person pauses, beside the session', async () => {
    const { page, shared, kept } = syncedPage()
    page.open(['story'])
    page.close(['epic'])
    await paused()
    expect([shared, kept.sent]).toEqual([[[['story'], ['epic']]], [['library', ['story'], ['epic']]]])
  })

  // Card 1fdf43015170, the judge's fault 4: a synced pane follows after the short pause of the sharing, not the session's
  // longer one, so it is never seconds late; a burst such as Expand All is still handed on once.
  it('should hand the panes a burst of opens once, after its own short pause, before the session is sent them', async () => {
    const kept = session()
    const { shared, sharer } = sharing()
    const page = new PageOpenNodes('library', () => kept, () => undefined, 10_000, () => sharer, PAUSE)
    page.answered(NOTHING_HELD)
    page.open(['story'])
    page.open(['epic'])
    await paused()
    expect([shared, kept.sent]).toEqual([[[['story', 'epic'], []]], []])
  })

  it('should hand on a node opened whose read kept it already, which the session is not sent again', async () => {
    const { page, shared, kept } = syncedPage()
    page.open(['story'], true)
    await paused()
    expect([shared, kept.sent]).toEqual([[[['story'], []]], []])
  })

  it('should show the nodes another pane opened and closed, telling what follows them, and send them to neither', async () => {
    const { page, shared, kept } = syncedPage()
    const told: [string[], string[]][] = []
    page.onFollowed((opened, closed) => void told.push([opened, closed]))
    page.close(['story'])
    await paused()
    page.followed(['story'], ['epic'])
    await paused()
    expect([page.isOpen('story'), page.isClosed('epic'), told, shared.length, kept.sent.length]).toEqual([true, true, [[['story'], ['epic']]], 1, 1])
  })

  it('should send nothing back when its own drawing then opens and closes what it followed', async () => {
    const { page, shared, kept } = syncedPage()
    page.followed(['story'], ['epic'])
    page.openNow([], ['story'])
    page.closedNow([], ['epic'])
    await paused()
    expect([shared, kept.sent]).toEqual([[], []])
  })
})
