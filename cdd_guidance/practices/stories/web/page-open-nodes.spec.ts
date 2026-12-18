// Examples of the base's open nodes of a page that holds them itself (PageOpenNodes, template
// harness/graph/open-nodes.ts), as a whole root's page does: the session told of a change once the person pauses, a
// change sent at once, and the nodes a read answered for one of the pages it named.
// Run from panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web/page-open-nodes.spec.ts
import { describe, expect, it } from 'vitest'

import { PageOpenNodes, heldOn } from '@cdd/harness/graph/open-nodes'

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

function answeredPage(kept = session(), failed: string[] = []) {
  const page = new PageOpenNodes('library', () => kept, (reason, doing) => failed.push(`${doing}: ${reason}`), PAUSE)
  page.answered({ openNodeIds: [], closedNodeIds: [] })
  return page
}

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
  const PAGES = [{ page: 'cards', open_node_ids: ['a'], closed_node_ids: [] }, { page: 'lanes', open_node_ids: [], closed_node_ids: ['l'] }]

  it('should answer those of the page named', () => {
    expect(heldOn(PAGES, 'lanes')).toEqual({ openNodeIds: [], closedNodeIds: ['l'] })
  })

  it('should answer none for a page the read did not name', () => {
    expect(heldOn([], 'lanes')).toBeNull()
  })
})
