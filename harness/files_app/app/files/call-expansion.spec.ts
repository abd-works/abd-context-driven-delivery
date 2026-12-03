// Which calls and classes a line opens in place, as the story Open Calls Across Files In Files App asks
// (story_tests/review-generated-work-in-file-viewer/explore-graph-in-files-app/): what the graph's edges reach from the
// line, each on the line the edge keeps (NodeSourceData.reaches, the invokes and dependsOn edges' named_on).
import { describe, expect, it } from 'vitest'

import type { NodeSourceData, ReachedOnData } from '@cdd/harness/graph/graph'
import { CallCatalog } from '@source-view/call-expansion'

// ticket.py: the class Ticket on lines 1 to 9, its close on lines 2 to 3 and its delete on lines 5 to 9, which calls
// self.close() on line 6, the module function reread_all on line 7, and Board.reread on line 8, naming the class Board on
// lines 5 and 8; reread_all on lines 12 to 13, whose call on a board of no known class the graph joined to nothing.
const TICKET_PY = [
  'class Ticket:',
  '    def close(self) -> None:',
  '        return None',
  '',
  '    def delete(self, board: Board) -> None:',
  '        self.close()',
  '        reread_all(board)',
  '        Board.reread(board)',
  '        return None',
  '',
  '',
  'def reread_all(board) -> None:',
  '    board.reread()',
].join('\n')

const lines = (from: number, to: number) => TICKET_PY.split('\n').slice(from - 1, to).join('\n')
const call = (node_id: string, line: number): ReachedOnData => ({ node_id, kind: 'call', line })
const named = (node_id: string, line: number): ReachedOnData => ({ node_id, kind: 'class', line })
const source = (node_id: string, name: string, type: string, owner: string, file: string, start_line: number, end_line: number, text: string, reaches: ReachedOnData[] = []): NodeSourceData => ({ node: { node_id, name, type, identity: '', practice: '', source: { file, start_line, end_line } }, owner, text, files: [file], heading_folds: [], members: [], reaches })

const TICKET = 'space/kanban/ticket.py'
const MEMBERS: NodeSourceData[] = [
  source('Ticket', 'Ticket', 'OoadClass', '', TICKET, 1, 9, lines(1, 9), [named('Board', 5), named('Board', 8)]),
  source('Ticket.close', 'close', 'Operation', 'Ticket', TICKET, 2, 3, lines(2, 3)),
  source('Ticket.delete', 'delete', 'Operation', 'Ticket', TICKET, 5, 9, lines(5, 9), [call('Ticket.close', 6), call('reread_all', 7), call('Board.reread', 8)]),
  // A module's function is owned by `_module`, as session.graph_members answers it (Clean Engineering's
  // MODULE_FUNCTION_HOLDER, cdd_guidance/practices/clean_engineering/model/base_class_model.py).
  source('reread_all', 'reread_all', 'Operation', '_module', TICKET, 12, 13, lines(12, 13)),
  source('Board', 'Board', 'OoadClass', '', 'space/kanban/board.py', 1, 3, 'class Board:\n    def reread(self) -> None:\n        return None'),
  source('Board.reread', 'reread', 'Operation', 'Board', 'space/kanban/board.py', 2, 3, '    def reread(self) -> None:\n        return None'),
]

const calloutsOf = (catalog: CallCatalog) => catalog.calloutsIn({ file: TICKET, startLine: 1, text: TICKET_PY }, ['ticket.py'])
const opened = (line: number) => calloutsOf(new CallCatalog(MEMBERS)).filter(callout => callout.line === line).map(callout => callout.id)

describe('Calls and classes a line opens in place', () => {
  describe('with a line inside the class it names', () => {
    it('should never open the class it sits in', () => {
      expect(calloutsOf(new CallCatalog(MEMBERS)).filter(callout => callout.id === 'Ticket')).toEqual([])
    })

    it('should still open another class it names', () => {
      expect(opened(5)).toContain('Board')
    })

    it('should open another class once in the lines shown, on the first line that names it', () => {
      expect(calloutsOf(new CallCatalog(MEMBERS)).filter(callout => callout.id === 'Board').map(callout => callout.line)).toEqual([5])
    })
  })

  describe('with the open file named from the project and its members named from their practice root', () => {
    it('should still open the call on its line', () => {
      const fromProject = new CallCatalog(MEMBERS).calloutsIn({ file: `repo/${TICKET}`, startLine: 1, text: TICKET_PY }, ['ticket.py'])
      expect(fromProject.filter(callout => callout.line === 6).map(callout => callout.id)).toEqual(['Ticket.close'])
    })
  })

  describe("with a method's call on self", () => {
    it('should open the method its invokes edge reaches', () => {
      expect(opened(6)).toEqual(['Ticket.close'])
    })
  })

  describe('with a call to a module function by its bare name', () => {
    it('should open that function', () => {
      expect(opened(7)).toEqual(['reread_all'])
    })
  })

  describe('with a call on a class it names', () => {
    it('should open the operation it calls, the class already open on an earlier line', () => {
      expect(opened(8)).toEqual(['Board.reread'])
    })
  })

  describe('with a call the graph joined to no member', () => {
    it('should open nothing, though another class declares an operation of its name', () => {
      expect(opened(13)).toEqual([])
    })
  })

  describe('with a step of a story test whose invokes edge keeps the line that calls the operation', () => {
    const STORY = 'story_tests/manage-tickets/remove-tickets/delete-ticket.story.shared.py'
    const STEP_TEXT = '@s.when("the Person deletes it")\ndef _(world):\n    world.ticket.delete(world.board)'
    const step = source('When the Person deletes it', 'when the Person deletes it', 'When', '', STORY, 8, 10, STEP_TEXT, [call('Ticket.delete', 10)])

    it('should open the operation on that line', () => {
      const shown = new CallCatalog([step, ...MEMBERS]).calloutsIn({ file: STORY, startLine: 8, text: STEP_TEXT }, [step.node.node_id])
      expect(shown.map(callout => [callout.line, callout.title])).toEqual([[10, 'Ticket.delete']])
    })
  })

  describe('with an operation opened in place inside another', () => {
    it('should never open again what is already open around it', () => {
      const inside = new CallCatalog(MEMBERS).calloutsIn({ file: TICKET, startLine: 5, text: lines(5, 9) }, ['Ticket.close'])
      expect(inside.map(callout => callout.id)).not.toContain('Ticket.close')
    })
  })
})
