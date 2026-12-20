import { useCallback, useEffect, useMemo, useRef, useState, type ComponentProps, type MouseEvent, type ReactNode, type RefObject } from 'react'

import type { NodeSourceData } from '../../../harness/graph/web/generated/graph'
import type { FileCommentData } from '../../../space/session/web/generated/session'
import { CommentCardView, CommentComposerView } from '@comment-box/comment-box-view'
import { ReachedMembers } from '@guidance-panel/shared/source/reached-members'
import type { SourceCallout } from '@guidance-panel/shared/source/source-callouts'

import type { FileCallouts } from '@guidance-panel/shared/files/file-callouts'
import type { CommentLines } from '@guidance-panel/shared/files/file-comments-actions'
import { FileSourceView, SCROLLING_PANE } from './file-source-view'
import { rangeWords } from './source-comments'
import { renderingOf, type RenderedForm, type Rendering } from './file-rendering'
import { shownPlace } from './markdown-page'
import { FILE_PATH, RenderedCallouts } from './rendered-callouts'
import type { PageFrames } from '@guidance-panel/shared/files/page-frames'
import { markComments, placeUnderLine, selectedLinesIn } from './rendered-comments'
import { calloutsOf, headingLineOf } from '@guidance-panel/shared/files/source-of-file'

const NO_CALLOUTS: SourceCallout[] = []
const NO_MEMBERS: NodeSourceData[] = []

// What the source view takes; callouts, which reads another file's callouts for a section opened in place; frames,
// which shows an HTML page running its own scripts; and anchor, the heading a link named, which the rendered page
// scrolls to, at the line of the session's section of that name.
// sourceEditor names the editor that draws the source: a new name draws it in a new editor, as the file read with its
// folds is, while the Rendered or Source a person chose stays chosen. opensInSource says the lines asked for are ones only
// the source view marks, such as a violation's.
type FileViewProps = ComponentProps<typeof FileSourceView> & { callouts: FileCallouts; frames: PageFrames; anchor?: string; sourceEditor?: string; opensInSource?: boolean }

// Rendered and Source, the two ways a file with a rendered form shows; the one showing is pressed.
export function RenderedToggleView({ rendered, onChoose }: { rendered: boolean; onChoose: (rendered: boolean) => void }) {
  return (
    <div className="file-render-toggle" role="group" aria-label="Show the file">
      <button type="button" className={rendered ? 'is-on' : ''} aria-pressed={rendered} title="Show the file as the page it describes" onClick={() => onChoose(true)}>
        Rendered
      </button>
      <button type="button" className={rendered ? '' : 'is-on'} aria-pressed={!rendered} title="Show the file's text in the source view" onClick={() => onChoose(false)}>
        Source
      </button>
    </div>
  )
}

// Scrolls the place the page was opened at, such as the heading a link named or a chosen node's first line, to the top of
// the pane it is drawn in, below the pane's head, which stays in view; the window and the other pane stay where they are.
// A page in no pane scrolls the window to it.
function showPlace(page: HTMLElement): void {
  const place = shownPlace(page)
  if (!place) return
  const pane = page.closest<HTMLElement>(`.${SCROLLING_PANE}`)
  if (!pane) return place.scrollIntoView({ block: 'start' })
  const head = pane.querySelector<HTMLElement>('.file-pane-head')?.offsetHeight ?? 0
  pane.scrollTop += place.getBoundingClientRect().top - pane.getBoundingClientRect().top - head - HEADING_MARGIN_PIXELS
}

// The room left above the place a page opened at, so it does not sit flush against the pane's head.
const HEADING_MARGIN_PIXELS = 8

// What a press on the page's comments does: a right-click on a selection names the lines it was drawn from and where the
// press was; a press on a comment's marker opens it.
type PageComments = { comments: FileCommentData[]; onMenu: (lines: CommentLines, at: { clientX: number; clientY: number }) => void; onOpen: (anchor: string) => void }

// A markdown file drawn as the page it describes, with its callouts, links and comments: a line that holds callouts ends
// in a mark that opens them in place, a press on a link follows it, to another file of the session or, for a web
// address, to a tab of its own, and each comment shows as a marker at its first line. A right-click on selected text
// offers to comment on the lines it was drawn from. The page is drawn again only when the file's text or the callouts
// shown change, so a file read again as it was, as while a comment on it is sent, keeps the callouts a person opened.
function MarkdownPageView({ path, html, shown, rendered, page, commenting }: { path: string; html: string; shown: SourceCallout[]; rendered: RenderedCallouts; page: RefObject<HTMLDivElement>; commenting: PageComments }) {
  const held = useRef(shown)
  held.current = shown
  const comments = useRef(commenting)
  comments.current = commenting
  const drawn = shown.map(callout => `${callout.line} ${callout.id} ${callout.endLine}`).join('\n')
  const marked = commenting.comments.map(comment => `${comment.anchor} ${comment.state} ${comment.range.start_line} ${comment.range.end_line} ${comment.text}`).join('\n')
  useEffect(() => {
    if (!page.current) return
    page.current.innerHTML = html
    rendered.mark(page.current, held.current)
  }, [html, drawn, rendered, page])
  useEffect(() => {
    if (page.current) markComments(page.current, comments.current.comments, anchor => comments.current.onOpen(anchor))
  }, [html, drawn, marked, page])
  // A page opened at a line shows what that line drew at the top of its pane, once the page is first drawn.
  useEffect(() => {
    if (page.current) showPlace(page.current)
  }, [html, page])
  const follow = (event: MouseEvent<HTMLElement>) => {
    if (rendered.follow(event.target as Element)) event.preventDefault()
  }
  const offerComment = (event: MouseEvent<HTMLElement>) => {
    const selection = window.getSelection()
    const lines = page.current && selection?.rangeCount ? selectedLinesIn(page.current, selection.getRangeAt(0)) : null
    if (!lines) return
    event.preventDefault()
    commenting.onMenu(lines, event)
  }
  return <div ref={page} className="markdown-page is-commentable" {...{ [FILE_PATH]: path }} onClick={follow} onContextMenu={offerComment} />
}

// The menu a right-click on selected text opens, as the source view's right-click menu offers: Add comment opens the
// comment box under the lines, Add to context adds them to the chat's context. A press anywhere else, or Escape, closes it.
function PageCommentMenuView({ at, onComment, onAddToContext, onClose }: { at: { top: number; left: number }; onComment: () => void; onAddToContext: () => void; onClose: () => void }) {
  const menu = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const closeOutside = (event: globalThis.MouseEvent) => {
      if (!menu.current?.contains(event.target as Node)) onClose()
    }
    document.addEventListener('mousedown', closeOutside)
    return () => document.removeEventListener('mousedown', closeOutside)
  }, [onClose])
  return (
    <div ref={menu} className="comment-menu rendered-comment-menu" role="menu" style={at} onKeyDown={event => event.key === 'Escape' && onClose()}>
      <button role="menuitem" autoFocus onClick={onComment}>
        Add comment
      </button>
      <button role="menuitem" onClick={onAddToContext}>
        Add to context
      </button>
    </div>
  )
}

type Opened = { menu?: { lines: CommentLines; top: number; left: number }; composing?: CommentLines; comment?: string }

// The comments of a markdown file's rendered page, kept as the source view keeps them: selected text, right-clicked,
// offers Add comment and Add to context on the lines it was drawn from; Add comment opens the same comment box under
// them, which keeps the comment through the same comments operations; a comment's marker opens the same card, to
// edit, send or delete it. The menu and the boxes sit over the view, in wrapper, outside the page, which scrolls sideways
// and would cut them off.
function usePageComments({ comments, actions, onAddToContext }: Pick<FileViewProps, 'actions' | 'onAddToContext'> & { comments: FileCommentData[] }) {
  const wrapper = useRef<HTMLDivElement>(null)
  const page = useRef<HTMLDivElement>(null)
  const [opened, setOpened] = useState<Opened>({})
  const close = useCallback(() => setOpened({}), [])
  const onOpen = useCallback((anchor: string) => setOpened(current => (current.comment === anchor ? {} : { comment: anchor })), [])
  const onMenu = (lines: CommentLines, at: { clientX: number; clientY: number }) => {
    const box = wrapper.current?.getBoundingClientRect()
    setOpened({ menu: { lines, top: at.clientY - (box?.top ?? 0), left: at.clientX - (box?.left ?? 0) } })
  }
  const { menu, composing } = opened
  const openedComment = comments.find(comment => comment.anchor === opened.comment)
  const over = (
    <>
      {menu ? (
        <PageCommentMenuView
          at={{ top: menu.top, left: menu.left }}
          onComment={() => setOpened({ composing: menu.lines })}
          onAddToContext={() => {
            onAddToContext(menu.lines)
            close()
          }}
          onClose={close}
        />
      ) : null}
      {composing ? <CommentComposerView heading={`Comment on ${rangeWords(composing)}`} actions={actions.composingOn(composing)} place={placeUnderLine(page.current, wrapper.current, composing)} onDone={close} /> : null}
      {openedComment ? (
        <CommentCardView key={openedComment.anchor} comment={openedComment} actions={actions} place={placeUnderLine(page.current, wrapper.current, { start: openedComment.range.start_line, end: openedComment.range.end_line })} onClose={close} />
      ) : null}
    </>
  )
  return { wrapper, page, commenting: { comments, onMenu, onOpen }, over }
}

// An HTML page in a frame whose sandbox runs the page's own scripts but gives it no origin, so nothing it runs reaches the
// Files app, its storage or its server's routes; the page finds the scripts, styles and images it names through the
// Files server, from its own folder of the project and, for a UX mockup, the Story Demo scripts. The frame waits for that
// address, so the page's scripts run once; a page whose address could not be read shows without it, and says so.
function FramedPageView({ path, html, frames }: { path: string; html: string; frames: PageFrames }) {
  const [page, setPage] = useState<{ html: string; problem: string } | null>(null)
  useEffect(() => {
    let shown = true
    frames.pageOf(path, html).then(
      framed => shown && setPage({ html: framed, problem: '' }),
      failure => shown && setPage({ html, problem: `The page's own scripts, styles and images could not be reached: ${(failure as Error).message}` }),
    )
    return () => {
      shown = false
    }
  }, [frames, path, html])
  if (!page) return null
  return (
    <>
      {page.problem ? <p className="files-note rendered-problem">{page.problem}</p> : null}
      <iframe className="file-rendered rendered-html" title={`${path} rendered`} sandbox="allow-scripts" srcDoc={page.html} />
    </>
  )
}

// The file drawn as its form draws it: markdown and SVG in the page, cleaned of scripts; an HTML page in a frame of its
// own, running its scripts apart from the Files app; JSON laid out, or as its text with the reason it is not valid.
function RenderedFileView({ path, rendering, shown, rendered, frames, page, commenting }: { path: string; rendering: Rendering; shown: SourceCallout[]; rendered: RenderedCallouts; frames: PageFrames; page: RefObject<HTMLDivElement>; commenting: PageComments }) {
  if (rendering.form === 'html') return <FramedPageView path={path} html={rendering.html} frames={frames} />
  return (
    <div className={`file-rendered rendered-${rendering.form}`} aria-label={`${path} rendered`}>
      {rendering.problem ? <p className="files-note rendered-problem">{rendering.problem}</p> : null}
      {rendering.form === 'json' ? <pre dangerouslySetInnerHTML={{ __html: rendering.html }} /> : null}
      {rendering.form === 'svg' ? <div className="markdown-page" dangerouslySetInnerHTML={{ __html: rendering.html }} /> : null}
      {rendering.form === 'markdown' ? <MarkdownPageView path={path} html={rendering.html} shown={shown} rendered={rendered} page={page} commenting={commenting} /> : null}
    </div>
  )
}

// What opens the callouts of a rendered page in place: the callouts of another file as the session answers them for the
// file view's filters, the calls and classes the graph answered an open callout's member reaches, and Go to file. Made once for the open file and asking
// what the page holds now, so the graph's members arriving close no callout a person opened.
function useRenderedCallouts({ callouts, members = NO_MEMBERS, onGoToFile }: Pick<FileViewProps, 'callouts' | 'members' | 'onGoToFile'>): RenderedCallouts {
  const within = useMemo(() => new ReachedMembers(members).within, [members])
  const now = useRef({ callouts, within, onGoToFile })
  now.current = { callouts, within, onGoToFile }
  return useMemo(() => new RenderedCallouts({ calloutsIn: path => now.current.callouts.in(path), within: (callout, stack) => now.current.within(callout, stack), goTo: callout => now.current.onGoToFile?.(callout) }), [])
}

// What a rendered page draws and how it is told: the form, the text, which starts at firstLine of the file, the line of the
// file it opens at, and the toggle beside it. A file draws all its text; a node chosen in a pane draws its own lines.
type RenderedPageProps = Pick<FileViewProps, 'file' | 'actions' | 'onAddToContext' | 'callouts' | 'members' | 'onGoToFile' | 'frames'> & { form: RenderedForm; text: string; firstLine?: number; shownLine?: number; toggle: ReactNode }

// The page a file's text describes, with its toggle, the callouts the session answered for the file view's filters, and
// its comments: what a whole file and the lines of a chosen node both render in.
export function RenderedPageView({ form, file, text, firstLine = 1, shownLine = 0, toggle, callouts, members, frames, actions, onAddToContext, onGoToFile }: RenderedPageProps) {
  const lastLine = firstLine + text.split('\n').length - 1
  const shown = useMemo(() => (form === 'markdown' ? calloutsOf(file).filter(callout => callout.line >= firstLine && callout.line <= lastLine) : NO_CALLOUTS), [form, file, firstLine, lastLine])
  const rendering = useMemo(() => renderingOf(form, text, { calloutLines: [...new Set(shown.map(callout => callout.line))], shownLine, numbersLines: true, firstLine }), [form, text, shown, shownLine, firstLine])
  const rendered = useRenderedCallouts({ callouts, members, onGoToFile })
  const comments = usePageComments({ comments: file.comments.filter(({ range }) => range.start_line <= lastLine && range.end_line >= firstLine), actions, onAddToContext })
  return (
    <div className="file-source" ref={comments.wrapper}>
      <div className="file-source-bar">{toggle}</div>
      <RenderedFileView path={file.path} rendering={rendering} shown={shown} rendered={rendered} frames={frames} page={comments.page} commenting={comments.commenting} />
      {comments.over}
    </div>
  )
}

// A file opens rendered, at the first line asked to show, such as a chosen node's whole file; the broken rules of a
// violation's lines only the source view marks, so those open it there (opensInSource). The Person can press the other
// until other lines are asked for.
function RenderableFileView({ form, callouts, frames, anchor = '', sourceEditor, opensInSource = false, ...props }: FileViewProps & { form: RenderedForm }) {
  const around = props.openAround ?? []
  const [isRendered, setRendered] = useState(!opensInSource)
  const asked = around.map(lines => `${lines.start}-${lines.end}`).join(',')
  useEffect(() => {
    if (asked) setRendered(!opensInSource)
  }, [asked, opensInSource])
  const toggle = <RenderedToggleView rendered={isRendered} onChoose={setRendered} />
  if (!isRendered) return <FileSourceView key={sourceEditor} {...props} toggle={toggle} />
  return <RenderedPageView {...props} form={form} text={props.file.text} shownLine={headingLineOf(props.file, anchor) || (around[0]?.start ?? 0)} toggle={toggle} callouts={callouts} frames={frames} />
}

// An open file: a file the session answers a rendered form for (markdown, HTML, SVG, JSON) opens rendered, with Rendered
// and Source to switch between the two; any other file opens in the source view alone. Both views show the file's
// callouts and follow its links.
export function FileView({ callouts, anchor, sourceEditor, opensInSource, ...props }: FileViewProps) {
  const form = props.file.rendered_form as RenderedForm | ''
  if (!form) return <FileSourceView key={sourceEditor} {...props} />
  return <RenderableFileView {...props} callouts={callouts} form={form} anchor={anchor} sourceEditor={sourceEditor} opensInSource={opensInSource} />
}
