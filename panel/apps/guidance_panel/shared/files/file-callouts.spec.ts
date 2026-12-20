// What the page asks with each read of a file so the session decides which callouts it holds, as
// story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md
// writes it (View File In Source View, Show the callouts the file view's filters select). Which callouts the filters
// keep is the session's answer, proved in Python: story_tests/interact-with-generated-content-using-guidance-panel/
// filter-all-uis-by-rules-and-violations/toggle-rules-and-violations/ (Toggle Rules And Violations).
import { describe, expect, it } from 'vitest'

import type { GuidanceSelectionData, SessionClientGenerated, SessionFileData } from '../../../../../space/session/web/generated/session'

import { FileCallouts } from './file-callouts'
import { FilesStore } from './files-state'

const SCENARIOS = 'story_tests/fill-cart/add_book_to_cart_story.test.md'
const MODEL = '.context/domain-model.md'

const section = (line: number, title: string, path: string) => ({ line, title, link: path, section: { path, start_line: 1, end_line: 2, content: title, anchor: '' }, missing: '' })
const selectionAt = (version: number) => ({ version }) as GuidanceSelectionData

// The scenario file as the session answers it for the selection: its Given links the domain model.
const scenarios = { path: SCENARIOS, text: '', language: 'markdown', comments: [], changes: [], folds: [], violations: [], callouts: [section(3, 'Book', MODEL)], steps: [] } as unknown as SessionFileData

// A session that keeps what each read of a file was sent, and answers the scenario file.
class ReadSession {
  readonly reads: unknown[][] = []

  async file(...sent: unknown[]): Promise<SessionFileData> {
    this.reads.push(sent)
    return scenarios
  }
}

// The page's callouts with the guidance selection at version taken, none before the panel hands one over.
function callouts(version: number | null = 1): { callouts: FileCallouts; session: ReadSession; store: FilesStore } {
  const store = new FilesStore()
  store.change(() => ({ guidance: version === null ? null : selectionAt(version) }))
  const session = new ReadSession()
  return { callouts: new FileCallouts(store, session as unknown as SessionClientGenerated), session, store }
}

describe('File Callouts', () => {
  describe('with the guidance selection taken', () => {
    it("should ask the session for the file's callouts as the selection shows them, with its folds", async () => {
      const { callouts: page, session } = callouts()
      await page.file(SCENARIOS, true, false)
      expect(session.reads).toEqual([[SCENARIOS, true, false, true, true]])
    })

    // The person, 2026-12-15, over a link of the story map into a story test outside the session's areas: "where the F
    // are the callouts". The page sends no list of files, whose session areas left that callout out.
    it('should send no list of files, so only the stages, practices and formats on decide which callouts show', async () => {
      const { callouts: page, session } = callouts()
      await page.source(SCENARIOS)
      expect(session.reads).toEqual([[SCENARIOS, false, false, false, true]])
    })

    it('should draw the callouts the session answers, keeping none back', async () => {
      const { callouts: page } = callouts()
      expect((await page.in(SCENARIOS)).map(callout => callout.title)).toEqual(['Book'])
    })
  })

  describe('that has a stage turned on, so the selection moves to its next version', () => {
    it('should name another read than the one before, so the page reads its open files and the nodes chosen again', () => {
      const { callouts: page, store } = callouts(1)
      const before = page.readFor
      store.change(() => ({ guidance: selectionAt(2) }))
      expect(page.readFor).not.toBe(before)
    })
  })
})
