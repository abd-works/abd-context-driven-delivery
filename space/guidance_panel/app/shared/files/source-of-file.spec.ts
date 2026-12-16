// Follow Story Steps To Code, as story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/link-to-other-nodes-in-open-practice-explorer/
// open_graph_nodes_in_files_app_story.test.md writes it. The session answers each step of a story test with
// a callout for what it invokes and observes, on the line of the step that names it and under its title
// (space/session/files/file_steps.py, file_steps_spec.py); the page draws each where it is sent and opens no call of its own.
import { describe, expect, it } from 'vitest'

import type { NodeSourceData } from '@cdd/harness/graph/graph'
import type { SessionFileData } from '@cdd/space/session/session'

import { calloutsOf, isStoryTest, memberFoldLines, sourceOf } from './source-of-file'

const STEP_STORY = 'story_tests/manage-tickets/remove-tickets/delete-ticket.story.shared.py'
const node = (node_id: string, name: string, owner: string, file: string, start_line: number, text: string): NodeSourceData =>
  ({ node: { node_id, name, type: 'Operation', type_label: 'Operation', practice: '', path: '', file_named_by_tools: '', source: { file, start_line, end_line: start_line + text.split(String.fromCharCode(10)).length - 1 } }, owner, files: [file], text, heading_folds: [], members: [], reaches: [] }) as NodeSourceData
const DELETE = node('delete', 'delete', 'Ticket', 'space/kanban/ticket.py', 8, '    def delete(self, board: Board) -> None:' + String.fromCharCode(10) + '        board.reread()')
const TICKET_ON_BOARD = node('ticket_on_board', 'ticket_on_board', '', 'space/kanban/ticket_story_examples.py', 1, 'def ticket_on_board(world) -> str:' + String.fromCharCode(10) + '    return "checkout"')
const call = (line: number, title: string, target: NodeSourceData) => ({ kind: 'call', line, title, target })

// Its Given on line 9 calls ticket_on_board on line 11, and its When on line 13 calls Ticket.delete on line 15.
const storyTest = {
  path: STEP_STORY,
  callouts: [],
  steps: [
    { line: 9, callouts: [call(11, 'ticket_on_board', TICKET_ON_BOARD)] },
    { line: 13, callouts: [call(15, 'Ticket.delete', DELETE)] },
  ],
} as unknown as SessionFileData

describe('Story Test Callouts', () => {
  describe("with Delete Ticket's shared story test, its Given invoking ticket_on_board and its When Ticket.delete", () => {
    it('should put each callout on the line and under the title the session answered', () => {
      expect(calloutsOf(storyTest).map(callout => [callout.line, callout.title, callout.path, callout.startLine])).toEqual([
        [11, 'ticket_on_board', 'space/kanban/ticket_story_examples.py', 1],
        [15, 'Ticket.delete', 'space/kanban/ticket.py', 8],
      ])
    })

    it('should open no call or class its code or docstring names, its callouts being its steps own', () => {
      expect(isStoryTest(storyTest)).toBe(true)
    })
  })
})

describe('Connector Fold-outs Show Only Code', () => {
  describe('with a step invoking an operation, whose text the graph sends as its file writes it', () => {
    it('should show the operation as the graph sent it', () => {
      expect(calloutsOf(storyTest)[1]!.text).toBe(DELETE.text)
    })
  })
})

// Open Calls Across Files In Files App: a code file's lines open what the session answered they reach (SessionFile.reaches,
// space/session/files/session_file.py), each on the line the graph's edge keeps.
describe('Calls A Code File Opens', () => {
  describe("with the session answering that ticket.py's line 6 calls Ticket.close", () => {
    it('should hand the source view those reaches', () => {
      const reaches = [{ node_id: 'Ticket.close', kind: 'call' as const, line: 6 }]
      const file = { path: 'space/kanban/ticket.py', text: '', folds: [], callouts: [], steps: [], reaches } as unknown as SessionFileData
      expect(sourceOf(file).reaches).toEqual(reaches)
    })
  })
})

// A Code File Opens With Its Classes Open And Their Members Folded, as story_tests/read-files-in-content-viewer/
// fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md writes it. The session answers the folds the
// graph reads in the file, each class whole and each operation or property a block (space/session/files/session_file.py
// SessionFile.folds); the page closes the blocks that sit in a class as the file opens with no node selected.
const fold = (kind: 'class' | 'block' | 'section', name: string, start_line: number, end_line: number) => ({ kind, name, range: { path: 'space/kanban/ticket.py', start_line, end_line, content: '', anchor: '' } })
const folded = (language: string, folds: ReturnType<typeof fold>[]) => ({ path: 'space/kanban/ticket.py', text: '', language, folds, callouts: [], steps: [] }) as unknown as SessionFileData

describe('A Code File Opened With No Node Selected', () => {
  describe('with a Python class whose operations the session folds, and a module function after it', () => {
    it("should fold each of the class's operations at its first line, leaving the class and the module's function open", () => {
      const ticket = folded('python', [fold('class', 'Ticket', 4, 16), fold('block', 'activate', 7, 10), fold('block', 'close', 13, 16), fold('block', 'ticket_on_board', 19, 20)])
      expect(memberFoldLines(ticket)).toEqual([7, 13])
    })
  })

  describe('with a TypeScript class whose operations the session folds, and an exported function after it', () => {
    it("should fold each of the class's operations at its first line, leaving the class and the module's function open", () => {
      const graph = folded('typescript', [fold('class', 'FilesGraph', 3, 21), fold('block', 'filterTo', 8, 12), fold('block', 'shown', 14, 16), fold('block', 'graphOf', 23, 25)])
      expect(memberFoldLines(graph)).toEqual([8, 14])
    })
  })

  describe('with a markdown file, which the session folds no class in', () => {
    it('should fold nothing', () => {
      expect(memberFoldLines(folded('markdown', []))).toEqual([])
    })
  })
})

// Fold A Markdown File By Its Headings, as story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/
// review_files_in_files_app_story.test.md writes it: the session answers each heading's section as a fold
// (session.file folds of kind section, named by the heading's anchor), and the source view folds by them.
describe('A Markdown File Opened In The Source View', () => {
  describe("with the session's folds of # Checkout over lines 1 to 11 and ## Pay over lines 6 to 11", () => {
    it('should hand the source view each heading fold, with the anchor its heading is named by', () => {
      const readme = folded('markdown', [fold('section', 'checkout', 1, 11), fold('section', 'pay', 6, 11)])
      expect(sourceOf(readme).heading_folds).toEqual([
        { anchor: 'checkout', start_line: 1, end_line: 11 },
        { anchor: 'pay', start_line: 6, end_line: 11 },
      ])
    })
  })
})
