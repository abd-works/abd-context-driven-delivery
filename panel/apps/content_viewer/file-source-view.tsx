import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'

import type { NodeSourceData } from '../../../harness/graph/web/generated/graph'
import type { SessionFileData } from '../../../space/session/web/generated/session'
import { FixButton } from '@guidance-panel/shared/source/FixButton'
import { SourceView, type SourceEditorInstance } from '@guidance-panel/shared/source/SourceView'
import type { GoToFile } from '@guidance-panel/shared/source/source-callouts'
import type { SourceLines } from '@guidance-panel/shared/source/source-folding'
import type { Monaco } from '@monaco-editor/react'

import type { CommentLines, FileCommentsActions } from '@guidance-panel/shared/files/file-comments-actions'
import { selectedMarks } from './file-marks'
import { useSourceComments } from './source-comments'
import { keepWrap, storedWrap, type ThemeFailure } from '@guidance-panel/shared/files/files-theme'
import type { FilesFoldKeys } from '@guidance-panel/shared/files/files-fold-keys'
import { calloutsOf, isStoryTest, monacoLanguageOf, rulesOf, sourceOf, unfoldedAround, violationFocusOf } from '@guidance-panel/shared/files/source-of-file'

// How far down the window the first line asked to show sits once the page scrolls to it: near the top, so it is plain
// where the page went, with a line or two above it for context.
const SHOWN_FROM_TOP = 1 / 10
// The class of a pane that scrolls on its own, as each of two files side by side does.
export const SCROLLING_PANE = 'file-pane'
// How long a file's folds take to close after it opens, during which the page keeps the line asked for in view.
const FOLDS_SETTLE_MILLISECONDS = 1500

// The lines asked to show, marked by one orange line beside their lines rather than by shading the text.
function useSelectedMarks(editor: SourceEditorInstance | null, openAround: SourceLines[], lineCount: number): void {
  useEffect(() => {
    if (!editor) return
    const marks = editor.createDecorationsCollection(selectedMarks(openAround, lineCount))
    return () => marks.clear()
  }, [editor, openAround, lineCount])
}

// A code file opened with no lines asked for opens as an outline: its classes open and their members folded, at the
// lines the session's folds give them (SessionFile.outline_fold_lines). Only a newly opened text, or folds newly answered for it,
// fold so; lines asked for open their own folds instead, as useOpenAround does.
function useMembersFolded(editor: SourceEditorInstance | null, file: SessionFileData, openAround: SourceLines[]): void {
  const selected = useRef(openAround)
  selected.current = openAround
  const members = file.outline_fold_lines
  const folded = members.join(',')
  useEffect(() => {
    if (!editor || selected.current.length || !members.length) return
    editor.trigger('files-outline', 'editor.fold', { selectionLines: members.map(line => line - 1), levels: 1 })
  }, [editor, file.text, folded])
}

// Whether long lines wrap, as this browser remembers, and what turns it.
export function useWrap(fail: ThemeFailure): [boolean, () => void] {
  const [wrap, setWrap] = useState(() => storedWrap(fail))
  const toggle = () => {
    keepWrap(!wrap, fail)
    setWrap(!wrap)
  }
  return [wrap, toggle]
}

export function WrapToggleView({ isOn, onToggle }: { isOn: boolean; onToggle: () => void }) {
  return (
    <button type="button" className={isOn ? 'file-wrap is-on' : 'file-wrap'} aria-pressed={isOn} title="Wrap long lines instead of scrolling sideways (shift+wheel)" onClick={onToggle}>
      Wrap lines
    </button>
  )
}

// The open file in the shared source view, folding as Monaco folds its language, with the project's fold keys:
// its broken rules as chips with the chosen one marked, each place it is broken offering Fix this one and the rule Fix
// rule, Fix all on its bar for every broken place, and the comments on it: Add comment and Add to context on the
// right-click menu, a marker beside each comment's first line, and the box a marker opens.
// Lines asked to show, such as a violation's, unfold and the page scrolls the first into view: the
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
  const [editor, setEditor] = useState<SourceEditorInstance | null>(null)
  const onEditor = useCallback((made: SourceEditorInstance, monacoApi: Monaco) => {
    keys.bindIn(monacoApi)
    setEditor(made)
  }, [keys])
  const [chosenRule, setChosenRule] = useState('')
  const [wrap, toggleWrap] = useWrap(fail)
  const source = useMemo(() => sourceOf(file, members), [file, members])
  // The file's callouts as the session answered them for its guidance selection; the page reads the file again when the
  // selection changes.
  const callouts = useMemo(() => calloutsOf(file), [file])
  const rules = useMemo(() => rulesOf(file), [file])
  const unfolded = useMemo(() => unfoldedAround(file, openAround), [file, openAround])
  const rule = rules.some(shown => shown.name === chosenRule) ? chosenRule : (rules[0]?.name ?? '')
  const lineCount = source.node.source?.end_line ?? 1
  const commentBox = useSourceComments({ editor, wrapper, file, shown: { start: 1, end: lineCount }, actions, onAddToContext })
  useSelectedMarks(editor, openAround, lineCount)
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
  const fixes = useMemo(() => ({ one: actions.fixOne, rule: actions.fixRule }), [actions])
  return (
    <div className="file-source" ref={wrapper}>
      <div className="file-source-bar">
        {toggle}
        <WrapToggleView isOn={wrap} onToggle={toggleWrap} />
        {file.violations.length ? <FixButton label="Fix all" title="Send the fix of every place a rule is broken in this file to the chat chosen for messages" testId="file-fix-all" fix={() => actions.fixAll()} /> : null}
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
      {commentBox}
    </div>
  )
}
