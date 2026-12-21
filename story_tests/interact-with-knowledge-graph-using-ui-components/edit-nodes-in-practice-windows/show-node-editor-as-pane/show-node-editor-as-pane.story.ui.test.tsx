/**
 * Show Node Editor As Pane, 'A read again that fails after a Node Editor edit is told beside Saved' (card 401e539ea0f7, from
 * the review of 9a91d2ce9b18): the Node Editor drawn on the guidance page's own page, beside the failure band, and what the
 * Person reads there. Run by the guidance panel app's vitest, which this file's imports reach through the app's aliases.
 *
 * Story: Show Node Editor As Pane (.context/story-map.md, Edit Nodes In Practice Windows).
 */
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'
import type { NodeData } from '../../../../harness/graph/web/generated/graph'

import { FilesPage } from '../../../../panel/apps/guidance_panel/shared/files/files-page'
import { linkTo } from '../../../../panel/apps/guidance_panel/shared/files/panel-of-files'
import { FailureBandView } from '../../../../panel/apps/guidance_panel/shared/files/failure-band-view'
import { NodeEditorPane } from '../../../../panel/apps/node_editor/node-editor-pane'

const STORY_MAP = '.context/story-map.md'

// Onboard as the Knowledge Graph's tree answers it.
const ONBOARD = { node_id: 'onboard', name: 'Onboard', type: 'Story', type_label: 'Story', practice: 'stories', path: 'onboard', file_named_by_tools: STORY_MAP, source: { file: STORY_MAP, start_line: 3, end_line: 3 } } as NodeData

// graph.batch's answer to the rename of Onboard to Join Up, which wrote the story map.
const JOINED_UP = { edits: [{ tool: 'story.rename', position: 1, failure: '', refusal: '', told: {}, made: [], changed: [{ entry: { node: { ...ONBOARD, node_id: 'join-up', name: 'Join Up', path: 'join-up' } }, under: '', after: '' }] }], answer: null, failed: false, files_written: [STORY_MAP], files_waiting: [], formats_written: [], first_position: 1, last_position: 1 }

// A server that answers the one story chosen, Onboard, as its tree does, and nothing else.
class OnboardServer implements CddApi {
  async post<Result>(path: string): Promise<Result | null> {
    if (path.endsWith('/graph-source')) {
      return { node: { node_id: 'onboard', name: 'Onboard', type: 'Story', type_label: 'Story', practice: 'stories', path: 'onboard', source: { file: STORY_MAP, start_line: 3, end_line: 3 } }, owner: '', files: [STORY_MAP], text: '### (S) Customer --> Onboard', members: [], heading_folds: [], reaches: [] } as Result
    }
    return null
  }
}

// One scenario's steps share the page they draw, each step an it, as the board's browser story tests write them, so the
// Knowledge Graph reads the story and scenario from the describes and each step from its it.
describe('Show Node Editor As Pane', () => {
  describe('A read again that fails after a Node Editor edit is told beside Saved', () => {
    let page: FilesPage
    let answer: (said: typeof JOINED_UP) => void = () => undefined
    let renamed: Promise<unknown> = Promise.resolve()

    beforeAll(() => {
      page = new FilesPage(new OnboardServer(), linkTo('checkout-flow'), () => undefined, vi.fn())
      render(<><NodeEditorPane nodes={page.nodes} sync={page.editorSync} /><FailureBandView page={page} /></>)
    })
    afterAll(cleanup)

    it('Given the Node Editor shows the story Onboard, with no Knowledge Graph tree beside it', async () => {
      await page.nodes.edit({ nodeId: 'onboard', name: 'Onboard', rules: [], node: ONBOARD })
      await waitFor(() => expect(page.nodes.chosen.edited?.node?.name).toBe('Onboard'))
    })

    it('When the Person renames Onboard to Join Up in the Node Editor', () => {
      renamed = page.nodes.chosen.editorSending.sent(trees => trees, () => new Promise<typeof JOINED_UP>(answered => { answer = answered }))
    })

    it('But the read again of the chosen nodes after the rename fails', async () => {
      vi.spyOn(page.nodes.chosen, 'readAgain').mockRejectedValue(new Error('the graph did not answer'))
      // The Node Editor's view gives the node as the answer names it (NodeEditing.changed), which the chosen nodes then
      // know the edit changed: the edited node is followed by its id and path, not by the file its tools name.
      page.nodes.chosen.nodeChanged('onboard', JOINED_UP.edits[0]!.changed[0]!.entry.node as NodeData)
      answer(JOINED_UP)
      await renamed
    })

    it('Then the Node Editor says Saved', async () => {
      expect(await screen.findByText('Saved')).toBeTruthy()
    })

    it('And the page tells that the chosen nodes were not read again, with the reason the read failed', async () => {
      expect((await screen.findByLabelText('Failures')).textContent).toContain('The chosen nodes were not read again: the graph did not answer')
    })
  })
})
