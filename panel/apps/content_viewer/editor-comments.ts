import { useEffect, type CSSProperties, type RefObject } from 'react'

import type { SessionFileData } from '../../../space/session/web/generated/session'
import type { SourceEditorInstance } from '@guidance-panel/shared/source/SourceView'

import type { CommentLines } from '@guidance-panel/shared/files/file-comments-actions'
import { COMMENT_MARKER, commentAt, marksOf } from './file-marks'

export const ADD_COMMENT_ACTION = 'files.add-comment'
// Monaco's MouseTargetType.GUTTER_GLYPH_MARGIN: a press on the gutter where the markers sit.
const GLYPH_MARGIN = 2
export const BOX_INDENT = 8

// How an editor that shows the lines of a file from line origin on numbers them: its line 1 is the file's line origin.
const fileLineOf = (line: number, origin: number): number => line + origin - 1
const editorLineOf = (line: number, origin: number): number => line - origin + 1

type SelectingEditor = Pick<SourceEditorInstance, 'getSelection' | 'getPosition'>

// The selected lines; a selection that ends at the very start of a line does not take that line.
function selectedLines(editor: SelectingEditor, origin: number): CommentLines {
  const selection = editor.getSelection()
  const line = fileLineOf(editor.getPosition()?.lineNumber ?? 1, origin)
  if (!selection) return { start: line, end: line }
  const end = selection.endColumn === 1 && selection.endLineNumber > selection.startLineNumber ? selection.endLineNumber - 1 : selection.endLineNumber
  return { start: fileLineOf(selection.startLineNumber, origin), end: fileLineOf(end, origin) }
}

// Add comment on the editor's right-click menu: it opens a comment box at the selection.
export function useAddCommentAction(editor: SourceEditorInstance | null, onCompose: (lines: CommentLines) => void, origin: number): void {
  useEffect(() => {
    if (!editor) return
    const action = editor.addAction({ id: ADD_COMMENT_ACTION, label: 'Add comment', contextMenuGroupId: 'navigation', contextMenuOrder: 0, run: shown => onCompose(selectedLines(shown, origin)) })
    return () => action.dispose()
  }, [editor, onCompose, origin])
}

export const ADD_TO_CONTEXT_ACTION = 'files.add-to-context'

// Add to context on the editor's right-click menu, beside Add comment: it adds the selected lines to the chat's context.
export function useAddToContextAction(editor: SourceEditorInstance | null, onAdd: (lines: CommentLines) => void, origin: number): void {
  useEffect(() => {
    if (!editor) return
    const action = editor.addAction({ id: ADD_TO_CONTEXT_ACTION, label: 'Add to context', contextMenuGroupId: 'navigation', contextMenuOrder: 1, run: shown => onAdd(selectedLines(shown, origin)) })
    return () => action.dispose()
  }, [editor, onAdd, origin])
}

// The file's comment markers, violation marks and the chat's changes on the lines the editor shows, start to end, drawn
// again each time the file is read.
export function useFileMarks(editor: SourceEditorInstance | null, file: SessionFileData | null, start: number, end: number): void {
  useEffect(() => {
    if (!editor || !file) return
    const marks = editor.createDecorationsCollection(marksOf(file, { start, end }))
    return () => marks.clear()
  }, [editor, file, start, end])
}

// A press on a comment's marker opens that comment, or closes it when it is the one open.
export function useMarkerPresses(editor: SourceEditorInstance | null, file: RefObject<SessionFileData | null>, onOpen: (anchor: string) => void, origin: number): void {
  useEffect(() => {
    if (!editor) return
    const listening = editor.onMouseDown(event => {
      const line = event.target.position?.lineNumber
      const isMarker = event.target.type === GLYPH_MARGIN && Boolean(event.target.element?.classList.contains(COMMENT_MARKER))
      const comment = isMarker && line && file.current ? commentAt(file.current, fileLineOf(line, origin)) : undefined
      if (comment) onOpen(comment.anchor)
    })
    return () => listening.dispose()
  }, [editor, file, onOpen, origin])
}

// Where a comment box sits on the page: under fileLine, the last of its lines, over the code, inside the wrapper around the view.
export function placeUnder(editor: SourceEditorInstance | null, wrapper: HTMLElement | null, fileLine: number, origin: number): CSSProperties {
  const shown = editor?.getDomNode()
  if (!editor || !shown || !wrapper) return { top: 0, left: 0 }
  const line = editorLineOf(fileLine, origin)
  const editorTop = shown.getBoundingClientRect().top - wrapper.getBoundingClientRect().top
  const lineHeight = editor.getBottomForLineNumber(line) - editor.getTopForLineNumber(line)
  const top = editorTop + editor.getTopForLineNumber(line) + lineHeight - editor.getScrollTop()
  return { top, left: editor.getLayoutInfo().contentLeft + BOX_INDENT }
}
