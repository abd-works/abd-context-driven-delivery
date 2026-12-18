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
