/**
 * Send Comments To Chat As Draft, 'Send the open comments of every pane from the guidance panel' (card fa8c963155b0):
 * the guidance panel's comments and the Knowledge Graph's tree, drawn as the guidance page draws them on one session's
 * comments, the Content Viewer showing order.py and the Knowledge Graph's tree: the Person comments on order.py's lines
 * in the Content Viewer and on a story in the Knowledge Graph, and both go to the chat in the panel's one Send all.
 * Monaco is stood in for by its text and its right-click menu (monaco-stand-in.tsx). Run by the guidance panel app's
 * vitest, which this file's imports reach through the app's aliases.
 *
 * Story: Send Comments To Chat As Draft (.context/story-map.md, Comment On Any Window).
 */
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import type { ExplorerEntryData, NodeData } from '@cdd/harness/graph/graph'
import { FixSendingClientGenerated } from '@cdd/space/session/fix-sending'

import { ContentViewerPane } from '../../../../space/guidance_panel/app/content-viewer/content-viewer-pane'
import { FilesPage } from '../../../../space/guidance_panel/app/shared/files/files-page'
import { linkTo } from '../../../../space/guidance_panel/app/shared/files/panel-of-files'
import { SessionCommentsContext } from '../../../../space/guidance_panel/app/shared/files/node-comment-view'
import { SessionCommentsView } from '../../../../space/guidance_panel/app/shared/files/session-comments-view'
import { ExplorerTrees } from '../../../../space/guidance_panel/app/shared/graph/explorer-trees'
import { GraphView } from '../../../../space/guidance_panel/app/knowledge-graph/graph/GraphView'
import { NodeGraphViews } from '../../../../space/guidance_panel/app/knowledge-graph/graph/node-graph-views'
import { selectLines } from '../monaco-stand-in'
import { ADD_BOOK_TO_CART, CHECKOUT_CHAT, CHECKOUT_FLOW, EMPTY_CART_COMMENT, ORDER_FILE, SessionCommentsServer, SPLIT_BY_PAYMENT } from '../session-comments-server'

vi.mock('@monaco-editor/react', () => import('../monaco-stand-in'))

const STORY_MAP = '.context/story-map.md'

const ADD_BOOK_TO_CART_ENTRY = {
  node: { node_id: 'stories:Story:.context/story-map.md:Add Book To Cart', name: 'Add Book To Cart', type: 'Story', type_label: 'Story', practice: 'stories', source: { file: STORY_MAP, start_line: 120, end_line: 120 }, path: ADD_BOOK_TO_CART, file_named_by_tools: STORY_MAP } as NodeData,
  label: 'Add Book To Cart', children: [], creations: [], rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: 0, files_changed_since_check: 0, edge: null, children_left_out: 0, violation_total: 0,
} as unknown as ExplorerEntryData

const rowOf = (name: string) => screen.getByText(name, { selector: '.node-name' }).closest('.tree-row') as HTMLElement

describe('Send Comments To Chat As Draft', () => {
  describe('Send the open comments of every pane from the guidance panel', () => {
    const server = new SessionCommentsServer()
    let page: FilesPage

    beforeAll(() => {
      const checkoutChat = { id: CHECKOUT_CHAT, name: CHECKOUT_CHAT, is_busy: false, folder: '' }
      page = new FilesPage(server, linkTo(CHECKOUT_FLOW), undefined, undefined, new FixSendingClientGenerated(server, { chat: checkoutChat, chats: [checkoutChat], sends_directly: false }))
      render(
        <SessionCommentsContext.Provider value={page.sessionComments}>
          <SessionCommentsView comments={page.sessionComments} onShowList={() => undefined} />
          <ContentViewerPane page={page} />
          <GraphView trees={new ExplorerTrees([ADD_BOOK_TO_CART_ENTRY])} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} onOpenBranch={async () => undefined} editing={{ views: new NodeGraphViews(), api: server, sending: { sent: async (_drawing, send) => send() } }} />
        </SessionCommentsContext.Provider>,
      )
    })
    afterAll(cleanup)

    it('Given the guidance panel was opened from *checkout-chat*, which has checked in', () => {
      expect(page.fixSending.chat?.id).toBe(CHECKOUT_CHAT)
    })

    it("And checkout-flow's comments hold *order.py:L12-L14*, made in the Content Viewer, and *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, made in the Knowledge Graph, both not sent", async () => {
      await page.open(ORDER_FILE)
      selectLines(12, 14)
      fireEvent.contextMenu(await screen.findByTestId('source-text'))
      fireEvent.click(within(screen.getByRole('menu', { name: 'Source menu' })).getByRole('menuitem', { name: 'Add comment' }))
      fireEvent.change(screen.getByLabelText('Comment'), { target: { value: EMPTY_CART_COMMENT.text } })
      fireEvent.click(screen.getByRole('button', { name: 'Add' }))
      await waitFor(() => expect(server.fileComments.length).toBe(1))
      fireEvent.contextMenu(screen.getByText('Add Book To Cart', { selector: '.node-name' }))
      fireEvent.click(await within(rowOf('Add Book To Cart')).findByRole('menuitem', { name: 'Add comment' }))
      fireEvent.change(screen.getByLabelText('Comment'), { target: { value: SPLIT_BY_PAYMENT } })
      fireEvent.click(screen.getByRole('button', { name: 'Add' }))
      await waitFor(() => expect(screen.getByLabelText('Comments').textContent).toContain('2 comments not sent'))
    })

    it("When the Person sends checkout-flow's open comments from the guidance panel", async () => {
      fireEvent.click(within(screen.getByLabelText('Comments')).getByRole('button', { name: 'Send all' }))
      await waitFor(() => expect(server.sentTo).toEqual([CHECKOUT_CHAT]))
    })

    it("Then checkout-flow's comments hold *order.py:L12-L14* and the comment on *sell-books/fill-cart/add-book-to-cart* as sent to *checkout-chat*", () => {
      expect([...server.fileComments, ...server.subjectComments].map((comment) => [comment.anchor, comment.state])).toEqual([[EMPTY_CART_COMMENT.anchor, 'sent'], [ADD_BOOK_TO_CART, 'sent']])
    })

    it('And the Knowledge Graph marks *Add Book To Cart* with its comment as sent', async () => {
      expect(await within(rowOf('Add Book To Cart')).findByRole('button', { name: 'Comment, sent' })).toBeTruthy()
    })

    it('And the guidance panel counts no comment not sent', async () => {
      await waitFor(() => expect(screen.getByLabelText('Comments').textContent).toContain('No comments not sent'))
    })
  })
})
