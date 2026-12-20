/**
 * List Files The Link Names, the page's part of 'Say so when the session answers no list of files' (card 2dc248f02571,
 * item 5): a list the session answered with nothing left the old list shown, with no word that it was not read again.
 *
 * The session's answers are written here as session.listed_files answers them. Run by the guidance panel app's vitest,
 * which reaches this file's imports through the app's aliases.
 *
 * Story: List Files The Link Names (.context/story-map.md, Open Files In Files App).
 */
import { describe, expect, it } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'
import type { FileEntryData } from '../../../../space/session/web/generated/session'

import type { FilesPage } from '../../../../panel/apps/guidance_panel/shared/files/files-page'
import { openedInPanel, pageOf } from '../../../../panel/apps/guidance_panel/shared/files/panel-of-files'

const ORDER = 'src/checkout/order.py'
const STORY_MAP = '.context/story-map.md'

const entry = (path: string): FileEntryData => ({ path, exists: true, is_changed: true, link: '', published_kind: '', published_name: '', format: '', fidelities: [], is_listed: true, is_in_changes: true, hidden_by_formats: [] }) as FileEntryData

// The Files app's server for checkout-flow: its guidance selection covers the story map, and it lists order.py and the
// story map until answersNoList is set, then answers no list of files.
class ListingServer implements CddApi {
  answersNoList = false
  private logAsked = 0

  async post<Result>(path: string): Promise<Result | null> {
    if (path.startsWith('/session/') && path.endsWith('/show')) return { practices: { every: [] } } as Result
    if (path.endsWith('/listed-files')) return (this.answersNoList ? null : { files: [entry(ORDER), entry(STORY_MAP)], hidden_by_formats: [] }) as Result | null
    if (path.endsWith('/guidance-selection')) return { version: 1, fidelities: ['stories-story-map'], stages: [], practices: [], formats: { every: [], names: [], enabled: [], master: '', leading: [] } } as Result
    // The change log, which no edit moves: where it stands, then a call held open, as the server holds it.
    if (path.endsWith('/graph-changes-after')) return (this.logAsked++ === 0 ? { position: 0, changed: [] } : new Promise<never>(() => undefined)) as Result
    return null
  }
}

const settled = () => new Promise(resolve => setTimeout(resolve, 0))

async function listed(): Promise<{ page: FilesPage; server: ListingServer }> {
  const server = new ListingServer()
  const page = pageOf(server, 'checkout-flow')
  openedInPanel(page)
  await settled()
  await settled()
  return { page, server }
}

describe('List Files The Link Names', () => {
  describe('Say so when the session answers no list of files', () => {
    it('Given the Files app lists *order.py* and *story-map.md* for checkout-flow', async () => {
      const { page } = await listed()
      expect(page.state.entries.map(each => each.path)).toEqual([ORDER, STORY_MAP])
    })

    it('When the Person presses This session and the session answers no list of files', async () => {
      const { page, server } = await listed()
      server.answersNoList = true
      page.showScope('changes')
      await settled()
    })

    it('Then the page tells the failure on its error icon, saying the session answered no list of files', async () => {
      const { page, server } = await listed()
      server.answersNoList = true
      page.showScope('changes')
      await settled()
      await settled()
      expect(page.state.failures.map(shown => shown.failure)).toEqual(['The Files app did not list the files again: the session answered no list of files'])
    })
  })
})
