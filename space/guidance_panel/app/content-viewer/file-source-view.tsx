import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'

import type { NodeSourceData } from '@cdd/harness/graph/graph'
import type { SessionFileData } from '@cdd/space/session/session'
import { FixButton } from '../shared/source/FixButton'
import { SourceView, type SourceEditorInstance } from '../shared/source/SourceView'
import type { GoToFile } from '../shared/source/source-callouts'
import type { SourceLines } from '../shared/source/source-folding'
import type { Monaco } from '@monaco-editor/react'

import { CommentCardView, CommentComposerView } from '@comment-box/comment-box-view'
import { placeUnder, useAddCommentAction, useAddToContextAction, useFileMarks, useMarkerPresses } from './editor-comments'
import type { CommentLines, FileCommentsActions } from '../shared/files/file-comments-actions'
import { selectedMarks } from './file-marks'
import { keepWrap, storedWrap, type ThemeFailure } from '../shared/files/files-theme'
import type { FilesFoldKeys } from '../shared/files/files-fold-keys'
import { calloutsOf, isStoryTest, memberFoldLines, monacoLanguageOf, rulesOf, sourceOf, unfoldedAround, violationFocusOf } from '../shared/files/source-of-file'

export const rangeWords = ({ start, end }: CommentLines): string => (start === end ? `line ${start}` : `lines ${start} to ${end}`)

// How far down the window the first line asked to show sits once the page scrolls to it: near the top, so it is plain
// where the page went, with a line or two above it for context.
const SHOWN_FROM_TOP = 1 / 10
// The class of a pane that scrolls on its own, as each of two files side by side does.
export const SCROLLING_PANE = 'file-pane'
// How long a file's folds take to close after it opens, during which the page keeps the line asked for in view.
const FOLDS_SETTLE_MILLISECONDS = 1500

// The nodes selected in the graph view, marked by one orange line beside their lines rather than by shading the text.
function useSelectedMarks(editor: SourceEditorInstance | null, openAround: SourceLines[], lineCount: number): void {
  useEffect(() => {
    if (!editor) return
    const marks = editor.createDecorationsCollection(selectedMarks(openAround, lineCount))
    return () => marks.clear()
  }, [editor, openAround, lineCount])
}

// A code file opened with no node selected opens as an outline: its classes open and their members folded, at the
// lines the session's folds give them (memberFoldLines). Only a newly opened text, or folds newly answered for it,
// fold so; a node selected opens its own folds instead, as useOpenAround does.
function useMembersFolded(editor: SourceEditorInstance | null, file: SessionFileData, openAround: SourceLines[]): void {
  const selected = useRef(openAround)
  selected.current = openAround
  const members = useMemo(() => memberFoldLines(file), [file])
  const folded = members.join(',')
  useEffect(() => {
    if (!editor || selected.current.length || !members.length) return
    editor.trigger('files-outline', 'editor.fold', { selectionLines: members.map(line => line - 1), levels: 1 })
  }, [editor, file.text, folded])
}

// The open file in the graph explorer's source view, folding as Monaco folds its language, with the project's fold keys:
// its broken rules as chips with the chosen one marked, each place it is broken offering Fix this one and the rule Fix
// rule, Fix all on its bar for every broken place, and the comments on it: Add comment and Add to context on the
// right-click menu, a marker beside each comment's first line, and the box a marker opens.
// Lines asked to show, such as the nodes selected in the graph view, unfold and the page scrolls the first into view: the
// editor is as tall as the file, so the page scrolls, not the editor. Every other fold closes; with none asked, a code
// file opens with its classes open and their members folded, and any other file with every fold open. Long lines scroll sideways, or wrap once the reader turns on Wrap lines. With the graph's members,
// once the graph view read them, a call opens in place even when it reaches another file; in a story test, what each
// step invokes and observes opens on the step's line instead. toggle, for a file with a rendered form, leads its bar.
export function FileSourceView({
  file,
  actions,
  onAddToContext,
  openAround = [],
  onGoToFile,
  members = [],
  keys,
  fail,
  toggle,
}: {
  file: SessionFileData
  actions: FileCommentsActions
  onAddToContext: (lines: CommentLines) => void
  openAround?: SourceLines[]
  onGoToFile?: GoToFile
  members?: NodeSourceData[]
  keys: FilesFoldKeys
  fail: ThemeFailure
  toggle?: ReactNode
}) {
  const wrapper = useRef<HTMLDivElement>(null)
  const held = useRef(file)
  held.current = file
  const [editor, setEditor] = useState<SourceEditorInstance | null>(null)
  const onEditor = useCallback((made: SourceEditorInstance, monacoApi: Monaco) => {
    keys.bindIn(monacoApi)
    setEditor(made)
  }, [keys])
  const [chosenRule, setChosenRule] = useState('')
  const [composing, setComposing] = useState<CommentLines | null>(null)
  const [opened, setOpened] = useState('')
  const [wrap, setWrap] = useState(() => storedWrap(fail))
  const toggleWrap = () => {
    keepWrap(!wrap, fail)
    setWrap(!wrap)
  }
  const source = useMemo(() => sourceOf(file, members), [file, members])
  // The file's callouts as the session answered them for the file view's filters; the page reads the file again when a
  // practice, a format or a connector changes.
  const callouts = useMemo(() => calloutsOf(file), [file])
  const rules = useMemo(() => rulesOf(file), [file])
  const unfolded = useMemo(() => unfoldedAround(file, openAround), [file, openAround])
  const rule = rules.some(shown => shown.name === chosenRule) ? chosenRule : (rules[0]?.name ?? '')
  const compose = useCallback((lines: CommentLines) => {
    setOpened('')
    setComposing(lines)
  }, [])
  const open = useCallback((anchor: string) => {
    setComposing(null)
    setOpened(current => (current === anchor ? '' : anchor))
  }, [])
  useAddCommentAction(editor, compose)
  useAddToContextAction(editor, onAddToContext)
  useFileMarks(editor, file)
  useMarkerPresses(editor, held, open)
  useSelectedMarks(editor, openAround, source.node.source?.end_line ?? 1)
  useMembersFolded(editor, file, openAround)
  const firstShown = openAround[0]?.start ?? 0
  useEffect(() => {
    if (!editor || !firstShown) return
    let frame = 0
    const scrollToShown = () => {
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(() => {
        const top = wrapper.current?.getBoundingClientRect().top
        if (top === undefined) return
        // Beside a linked file each file scrolls in its own pane; alone, the page scrolls.
        const pane = wrapper.current?.closest<HTMLElement>(`.${SCROLLING_PANE}`)
        const lineTop = top + editor.getTopForLineNumber(firstShown)
        if (pane) pane.scrollTo({ top: pane.scrollTop + lineTop - pane.getBoundingClientRect().top - pane.clientHeight * SHOWN_FROM_TOP, behavior: 'smooth' })
        else window.scrollTo({ top: window.scrollY + lineTop - window.innerHeight * SHOWN_FROM_TOP, behavior: 'smooth' })
      })
    }
    scrollToShown()
    // A file just opened folds after it draws, which moves the line up: while the folds settle, the page follows it.
    const resizing = editor.onDidContentSizeChange(scrollToShown)
    const settled = setTimeout(() => resizing.dispose(), FOLDS_SETTLE_MILLISECONDS)
    return () => {
      cancelAnimationFrame(frame)
      clearTimeout(settled)
      resizing.dispose()
    }
  }, [editor, firstShown])
  const openedComment = file.comments.find(comment => comment.anchor === opened)
  const fixes = useMemo(() => ({ one: actions.fixOne, rule: actions.fixRule }), [actions])
  return (
    <div className="file-source" ref={wrapper}>
      <div className="file-source-bar">
        {toggle}
        <button type="button" className={wrap ? 'file-wrap is-on' : 'file-wrap'} aria-pressed={wrap} title="Wrap long lines instead of scrolling sideways (shift+wheel)" onClick={toggleWrap}>
          Wrap lines
        </button>
        {file.violations.length ? <FixButton label="Fix all" title="Send the fix of every place a rule is broken in this file to the chat that opened the page" testId="file-fix-all" fix={() => actions.fixAll()} /> : null}
      </div>
      <SourceView
        source={source}
        violation={violationFocusOf(file, rule)}
        rules={rules}
        activeRule={rule}
        onSelectRule={setChosenRule}
        fixes={fixes}
        openAround={unfolded}
        language={monacoLanguageOf(file)}
        keepGlyphMargin
        wordWrap={wrap}
        callouts={callouts}
        onGoToFile={onGoToFile}
        opensCalls={!isStoryTest(file)}
        onEditor={onEditor}
      />
      {composing ? <CommentComposerView heading={`Comment on ${rangeWords(composing)}`} actions={actions.composingOn(composing)} place={placeUnder(editor, wrapper.current, composing.end)} onDone={() => setComposing(null)} /> : null}
      {openedComment ? <CommentCardView key={openedComment.anchor} comment={openedComment} actions={actions} place={placeUnder(editor, wrapper.current, openedComment.range.end_line)} onClose={() => setOpened('')} /> : null}
    </div>
  )
}
