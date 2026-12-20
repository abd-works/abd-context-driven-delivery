/**
 * Add Comment To Node Or Edge In Any Window, 'Comment on a node in the Knowledge Graph' (card fa8c963155b0): the
 * Knowledge Graph's tree and the guidance panel's comments, drawn as the guidance page draws them on one session's
 * comments, and what the Person reads there. Run by the guidance panel app's vitest, which this file's imports reach
 * through the app's aliases.
 *
 * Story: Add Comment To Node Or Edge In Any Window (.context/story-map.md, Comment On Any Window).
 */
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterAll, beforeAll, describe, expect, it } from 'vitest'

import type { ExplorerEntryData, NodeData } from '../../../../harness/graph/web/generated/graph'

import { FilesPage } from '../../../../panel/apps/guidance_panel/shared/files/files-page'
import { linkTo } from '../../../../panel/apps/guidance_panel/shared/files/panel-of-files'
import { SessionCommentsContext } from '../../../../panel/apps/guidance_panel/shared/files/node-comment-view'
import { SessionCommentsView } from '../../../../panel/apps/guidance_panel/shared/files/session-comments-view'
import { ExplorerTrees } from '@cdd/harness/graph/explorer-trees'
import { PagelessGraphView } from '../../../../panel/apps/knowledge_graph/graph/graph-view-fixtures'
import { NodeGraphViews } from '@cdd/harness/graph/node-graph-views'
import { ADD_BOOK_TO_CART, CHECKOUT_FLOW, SessionCommentsServer, SPLIT_BY_PAYMENT, checkoutChatChosen } from '../session-comments-server'

const STORY_MAP = '.context/story-map.md'

// The story Add Book To Cart as the Knowledge Graph's tree answers it.
const ADD_BOOK_TO_CART_ENTRY = {
  node: { node_id: 'stories:Story:.context/story-map.md:Add Book To Cart', name: 'Add Book To Cart', type: 'Story', type_label: 'Story', practice: 'stories', source: { file: STORY_MAP, start_line: 120, end_line: 120 }, path: ADD_BOOK_TO_CART, file_named_by_tools: STORY_MAP } as NodeData,
  label: 'Add Book To Cart', children: [], creations: [], rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: 0, files_changed_since_check: 0, edge: null, children_left_out: 0, violation_total: 0,
} as unknown as ExplorerEntryData

// The area Stories of the tree, which the graph gives no path.
const STORIES_AREA_ENTRY = {
  ...ADD_BOOK_TO_CART_ENTRY,
  node: { node_id: 'stories:Practice:.:stories', name: 'Stories', type: 'Practice', type_label: 'Practice', practice: 'stories', source: null, path: '', file_named_by_tools: '' } as unknown as NodeData,
  label: 'Stories',
} as unknown as ExplorerEntryData

const NO_COMMENT_ON_STORIES = "Stories takes no comment: a comment is kept on a node's path, and the graph gives it none"

const rowOf = (name: string) => screen.getByText(name, { selector: '.node-name' }).closest('.tree-row') as HTMLElement

describe('Add Comment To Node Or Edge In Any Window', () => {
  describe('Comment on a node in the Knowledge Graph', () => {
    const server = new SessionCommentsServer()
    let page: FilesPage

    beforeAll(() => {
      page = new FilesPage(server, linkTo(CHECKOUT_FLOW), undefined, undefined, checkoutChatChosen(server))
      render(
        <SessionCommentsContext.Provider value={page.sessionComments}>
          <SessionCommentsView comments={page.sessionComments} onShowList={() => undefined} />
          <PagelessGraphView trees={new ExplorerTrees([ADD_BOOK_TO_CART_ENTRY])} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} editing={{ views: new NodeGraphViews(), api: server, sending: { sent: async (_drawing, send) => send() } }} />
        </SessionCommentsContext.Provider>,
      )
    })
    afterAll(cleanup)

    it('Given the Knowledge Graph shows the story *Add Book To Cart* of checkout-flow, at *sell-books/fill-cart/add-book-to-cart*', () => {
      expect(rowOf('Add Book To Cart')).toBeTruthy()
    })

    it('When the Person adds the comment *split this by payment* to *Add Book To Cart*', async () => {
      fireEvent.contextMenu(screen.getByText('Add Book To Cart', { selector: '.node-name' }))
      fireEvent.click(await screen.findByRole('menuitem', { name: 'Add comment' }))
      fireEvent.change(screen.getByLabelText('Comment'), { target: { value: SPLIT_BY_PAYMENT } })
      fireEvent.click(screen.getByRole('button', { name: 'Add' }))
      await waitFor(() => expect(server.subjectComments.length).toBe(1))
    })

    it("Then checkout-flow's comments hold *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, not sent", () => {
      expect(server.subjectComments.map((comment) => [comment.anchor, comment.text, comment.state])).toEqual([[ADD_BOOK_TO_CART, SPLIT_BY_PAYMENT, 'not_sent']])
    })

    it('And the Knowledge Graph marks *Add Book To Cart* with *split this by payment*, not sent', async () => {
      const marker = await within(rowOf('Add Book To Cart')).findByRole('button', { name: 'Comment, not sent' })
      expect(marker.getAttribute('title')).toBe(`${SPLIT_BY_PAYMENT} (not sent)`)
    })

    it('And the guidance panel counts 1 comment not sent', async () => {
      expect((await screen.findByLabelText('Comments')).textContent).toContain('1 comment not sent')
    })
  })

  describe('A node with no path takes no comment', () => {
    const server = new SessionCommentsServer()
    let page: FilesPage

    beforeAll(() => {
      page = new FilesPage(server, linkTo(CHECKOUT_FLOW), undefined, undefined, checkoutChatChosen(server))
      render(
        <SessionCommentsContext.Provider value={page.sessionComments}>
          <PagelessGraphView trees={new ExplorerTrees([STORIES_AREA_ENTRY])} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} editing={{ views: new NodeGraphViews(), api: server, sending: { sent: async (_drawing, send) => send() } }} />
        </SessionCommentsContext.Provider>,
      )
    })
    afterAll(cleanup)

    it('Given the Knowledge Graph shows the area *Stories* of checkout-flow, which the graph gives no path', () => {
      expect(rowOf('Stories')).toBeTruthy()
    })

    it('When the Person right-clicks *Stories*', () => {
      fireEvent.contextMenu(screen.getByText('Stories', { selector: '.node-name' }))
    })

    it("Then the page says *Stories takes no comment: a comment is kept on a node's path, and the graph gives it none*", () => {
      expect([page.state.toasts, screen.queryByRole('menuitem', { name: 'Add comment' })]).toEqual([[NO_COMMENT_ON_STORIES], null])
    })

    it("And checkout-flow's comments hold no comment", () => {
      expect([...server.commentsOnLines, ...server.subjectComments]).toEqual([])
    })
  })
})
