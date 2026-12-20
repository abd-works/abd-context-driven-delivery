// What a line opens in place, as the story Open Calls Across Files In Files App asks
// (story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/): the calls and classes the graph answered
// the lines open (NodeSourceData.reaches, from its invokes and dependsOn edges' named_on), each drawn as the member the
// graph sent, so the page finds no call of its own.
import { describe, expect, it } from 'vitest'

import type { NodeSourceData, ReachedOnData } from '../../../../../harness/graph/web/generated/graph'
import { ReachedMembers } from './reached-members'
import type { SourceCallout } from './source-callouts'

// ticket.py: the class Ticket on lines 1 to 9, its close on lines 2 to 3 and its delete on lines 5 to 9, which calls
// self.close() on line 6, the module function reread_all on line 7, and Board.reread on line 8; the graph answers delete's
// lines open the class Board on line 5 as well. Board and its reread are in board.py.
const TICKET = 'space/kanban/ticket.py'
const BOARD = 'space/kanban/board.py'
const reach = (kind: string, child: string, line: number): ReachedOnData => ({ edge: { kind, display: 'relationship', parent: 'Ticket.delete', child, facts: { named_on: [String(line)] } }, line })
const call = (node_id: string, line: number): ReachedOnData => reach('invokes', node_id, line)
const named = (node_id: string, line: number): ReachedOnData => reach('dependsOn', node_id, line)
const source = (node_id: string, name: string, type: string, owner: string, file: string, start_line: number, end_line: number, reaches: ReachedOnData[] = []): NodeSourceData => ({
  node: { node_id, name, type, type_label: type, removal_question: '', practice: 'clean_engineering', path: '', file_named_by_tools: '', source: { file, start_line, end_line } },
  owner,
  text: `${name} body`,
  files: [file],
  heading_folds: [],
  whole_part: null,
  members: [],
  reaches,
})

const DELETE_REACHES = [named('Board', 5), call('Ticket.close', 6), call('reread_all', 7), call('Board.reread', 8)]
const MEMBERS: NodeSourceData[] = [
  source('Ticket.close', 'close', 'Operation', 'Ticket', TICKET, 2, 3),
  source('Ticket.delete', 'delete', 'Operation', 'Ticket', TICKET, 5, 9, DELETE_REACHES),
  // A module's function is owned by `_module`, as session.graph_members answers it (Clean Engineering's
  // MODULE_FUNCTION_HOLDER, cdd_guidance/practices/clean_engineering/model/base_class_model.py).
  source('reread_all', 'reread_all', 'Operation', '_module', TICKET, 12, 13),
  source('Board', 'Board', 'OoadClass', '', BOARD, 1, 3),
  source('Board.reread', 'reread', 'Operation', 'Board', BOARD, 2, 3, [call('Ticket.delete', 3)]),
]
const reached = new ReachedMembers(MEMBERS)
const titles = (callouts: SourceCallout[]) => callouts.map(callout => [callout.line, callout.title])

describe('Calls and classes a line opens in place', () => {
  describe('with the reaches the graph answered for an operation', () => {
    it('should open each member under the line the graph reaches it on, titled by its class', () => {
      expect(titles(reached.calloutsOf(DELETE_REACHES))).toEqual([[5, 'Board'], [6, 'Ticket.close'], [7, 'reread_all'], [8, 'Board.reread']])
    })

    it("should show the member's own file and lines", () => {
      const [, close] = reached.calloutsOf(DELETE_REACHES)
      expect([close.path, close.startLine, close.endLine]).toEqual([TICKET, 2, 3])
    })
  })

  describe('with a reach of a node the view was not sent', () => {
    it('should open nothing', () => {
      expect(reached.calloutsOf([call('Desk.open', 4)])).toEqual([])
    })
  })

  describe('with an operation opened in place inside another', () => {
    it('should never open again what is already open around it', () => {
      expect(reached.calloutsOf(DELETE_REACHES, ['Ticket.close']).map(callout => callout.id)).not.toContain('Ticket.close')
    })

    it('should open what the lines of the member it shows open', () => {
      const [, , , reread] = reached.calloutsOf(DELETE_REACHES)
      expect(titles(reached.within(reread, ['Ticket.delete', 'Board.reread']))).toEqual([])
    })

    it('should open a member of those lines that is not open around it', () => {
      const [, , , reread] = reached.calloutsOf(DELETE_REACHES)
      expect(titles(reached.within(reread, ['Board.reread']))).toEqual([[3, 'Ticket.delete']])
    })
  })

  describe('with a section a link opens in place', () => {
    it('should open nothing inside it, its own file holding its callouts', () => {
      const section: SourceCallout = { id: 'story-map.md:3', kind: 'section', line: 1, title: 'Delete Ticket', path: 'story-map.md', startLine: 3, endLine: 9, text: '## Delete Ticket' }
      expect(reached.within(section, [])).toEqual([])
    })
  })
})
