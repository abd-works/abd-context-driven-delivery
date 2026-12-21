// Which folds a selected node opens, as the story Fold Open Files To Selected Nodes asks
// (story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/): read from the lines the
// session's graph gives the node and the folds the session answered for the file (SessionFile.folds), never from the
// file's text.
import { describe, expect, it } from 'vitest'

import type { SessionFileData } from '../../../../../space/session/web/generated/session'
import { linesToUnfold } from '../source/source-folding'
import { unfoldedAround } from './source-of-file'

// Delete Ticket's Python shared story test, as session.file folds it: its scenario's function from line 8 to 15 under
// its decorator on line 7, its Given's decorator on line 9 and function on line 10, its When's decorator on line 13 and
// function on line 14; the graph reads no fold for a step's function, which sits inside the scenario's.
const fold = (kind: string, name: string, start_line: number, end_line: number) => ({ kind, name, range: { path: STEP_STORY, start_line, end_line, content: '' } })
const STEP_STORY = 'story_tests/manage-tickets/remove-tickets/remove-tickets.story.shared.py'
const STEP_STORY_FILE = { path: STEP_STORY, text: '', language: 'python', folds: [fold('block', '_', 8, 15)] } as unknown as SessionFileData
// A code file whose member the graph folds on its own first line, and a markdown file whose story's section it folds.
const TICKET_FILE = { path: 'space/kanban/ticket.py', text: '', language: 'python', folds: [fold('class', 'Ticket', 1, 20), fold('block', 'close', 14, 16), fold('block', 'delete', 18, 20)] } as unknown as SessionFileData
const SCENARIOS_FILE = { path: 'remove_tickets_story.test.md', text: '', language: 'markdown', folds: [fold('section', 'story-delete-ticket', 3, 9), fold('section', 'scenario-a-ticket-is-deleted', 5, 9)] } as unknown as SessionFileData

const unfolding = (file: SessionFileData, ...selected: { start: number; end: number }[]) => linesToUnfold(unfoldedAround(file, selected))

describe('Folds a selected node opens', () => {
  describe('with a step of a Python story test selected, its decorator first and no fold of its own', () => {
    it("should unfold its first line and its last, which sits in the function under its decorator", () => {
      expect(unfolding(STEP_STORY_FILE, { start: 9, end: 11 })).toEqual([9, 11])
    })
  })

  describe('with a scenario of a Python story test selected, the session folding its function below its decorator', () => {
    it('should unfold its first line and the first line of the fold that ends where it ends', () => {
      expect(unfolding(STEP_STORY_FILE, { start: 7, end: 15 })).toEqual([7, 8])
    })
  })

  describe('with an operation selected whose fold the session reads from its own first line', () => {
    it('should unfold the folds around that line alone', () => {
      expect(unfolding(TICKET_FILE, { start: 18, end: 20 })).toEqual([18])
    })
  })

  describe('with a class selected that the session folds whole', () => {
    it('should unfold its first line alone, leaving its members folded', () => {
      expect(unfolding(TICKET_FILE, { start: 1, end: 20 })).toEqual([1])
    })
  })

  describe("with a story's section of a markdown file selected", () => {
    it('should unfold its heading alone, leaving its scenarios folded', () => {
      expect(unfolding(SCENARIOS_FILE, { start: 3, end: 9 })).toEqual([3])
    })
  })

  describe('with two nodes selected', () => {
    it("should unfold each node's own lines", () => {
      expect(unfolding(STEP_STORY_FILE, { start: 9, end: 11 }, { start: 13, end: 15 })).toEqual([9, 11, 13, 15])
    })
  })
})
