import { useCallback, useEffect, useRef, useState, type ReactNode, type RefObject } from 'react'

import { CommentCardView, CommentComposerView } from '@comment-box/comment-box-view'
import type { SessionFileData } from '../../../space/session/web/generated/session'

import type { CommentLines, FileCommentsActions } from '@guidance-panel/shared/files/file-comments-actions'
import type { SourceEditorInstance } from '@guidance-panel/shared/source/SourceView'
import type { SourceLines } from '@guidance-panel/shared/source/source-folding'
import { placeUnder, useAddCommentAction, useAddToContextAction, useFileMarks, useMarkerPresses } from './editor-comments'

export const rangeWords = ({ start, end }: CommentLines): string => (start === end ? `line ${start}` : `lines ${start} to ${end}`)

// The source a comment is made on: the editor, the box around it, the file as the session answered it, none until read,
// and the lines of that file the editor shows, all of them or a chosen node's.
export type CommentedSource = {
  editor: SourceEditorInstance | null
  wrapper: RefObject<HTMLDivElement>
  file: SessionFileData | null
  shown: SourceLines
  actions: FileCommentsActions
  onAddToContext: (lines: CommentLines) => void
}

// The comments on a file in an editor that shows some or all of its lines: Add comment and Add to context on the
// right-click menu, a marker beside each comment's first line, the file's other marks, and the box a marker or Add
// comment opens, which it answers for the view to draw over the source.
export function useSourceComments({ editor, wrapper, file, shown, actions, onAddToContext }: CommentedSource): ReactNode {
  const held = useRef(file)
  held.current = file
  const [composing, setComposing] = useState<CommentLines | null>(null)
  const [opened, setOpened] = useState('')
  const compose = useCallback((lines: CommentLines) => {
    setOpened('')
    setComposing(lines)
  }, [])
  const open = useCallback((anchor: string) => {
    setComposing(null)
    setOpened(current => (current === anchor ? '' : anchor))
  }, [])
  const origin = shown.start
  useAddCommentAction(editor, compose, origin)
  useAddToContextAction(editor, onAddToContext, origin)
  useFileMarks(editor, file, shown.start, shown.end)
  useMarkerPresses(editor, held, open, origin)
  const comment = file?.comments.find(each => each.anchor === opened)
  if (composing) return <CommentComposerView heading={`Comment on ${rangeWords(composing)}`} actions={actions.composingOn(composing)} place={placeUnder(editor, wrapper.current, composing.end, origin)} onDone={() => setComposing(null)} />
  if (comment) return <CommentCardView key={comment.anchor} comment={comment} actions={actions} place={placeUnder(editor, wrapper.current, comment.range.end_line, origin)} onClose={() => setOpened('')} />
  return null
}
