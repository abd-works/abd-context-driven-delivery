import type { Monaco } from '@monaco-editor/react'
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'

import type { NodeSourceData } from '../../../harness/graph/web/generated/graph'
import { EditsSentThrough } from '@cdd/harness/graph/node-edits-views'
import { PanelSavingView } from '@guidance-panel/shared/panel-saving-view'
import type { SessionFileData } from '../../../space/session/web/generated/session'

import { CONTENT_VIEWER_NODE_VIEWS } from './practice-node-views'
import { NodeNameView } from '@cdd/harness/graph/node-name-view'
import { filesPageEditing } from '@guidance-panel/shared/files/files-page-editing'

import { FileCommentsActions, type CommentLines } from '@guidance-panel/shared/files/file-comments-actions'
import { partKeyOf, type ChosenNode, type PressedNode } from '@cdd/harness/graph/chosen-nodes'
import type { FilesPage } from '@guidance-panel/shared/files/files-page'
import { calloutsOf, isStoryTest, monacoLanguageOf, wholePartOf } from '@guidance-panel/shared/files/source-of-file'
import { useFilesState } from '@guidance-panel/shared/files/use-files-state'
import { ruleHits, selectionForRule } from '@guidance-panel/shared/graph/graph-selection'
import { SourceRulesView, SourceView, type SourceEditorInstance } from '@guidance-panel/shared/source/SourceView'
import type { SourceCallout } from '@guidance-panel/shared/source/source-callouts'
import type { RenderedForm } from './file-rendering'
import { WrapToggleView, useWrap } from './file-source-view'
import { RenderedPageView, RenderedToggleView } from './file-view'
import { OpenFilesBarView, wrapFailed } from './open-files-bars'
import { useSourceComments } from './source-comments'

// The nodes chosen, one part each in the order they were chosen: the node's file, its rules, and its own lines, each edit
// sent and not answered yet drawn on them, such as a rename made in the Node Editor (ChosenNodes.shown).
export function ChosenNodesView({ page }: { page: FilesPage }) {
  useFilesState(page)
  const nodes = page.nodes.chosen.shown
  const isSeveral = nodes.length > 1
  return (
    <section className="open-file" aria-label="Chosen nodes">
      <PanelSavingView saving={page.nodes.chosen.viewerSending.saving} pane="Content Viewer" />
      {isSeveral ? <OpenFilesBarView page={page} /> : null}
      {nodes.map(node => (
        <NodePartView key={partKeyOf(node)} page={page} node={node} isOneOfSeveral={isSeveral} />
      ))}
    </section>
  )
}

// A chosen node of a practice's kind is drawn on its practice's generated base view, as the File Explorer's graph list
// draws one, its node read when it was chosen, so what the person enters on it reaches the page's catch and its edits
// are sent as the page sends every chosen node's (ChosenNodes.viewerSending); any other part, such as a folder's range, as it is.
function NodePartView({ page, node, isOneOfSeveral }: { page: FilesPage; node: ChosenNode<SessionFileData>; isOneOfSeveral: boolean }) {
  const graphNode = node.source?.node
  const kind = graphNode ? CONTENT_VIEWER_NODE_VIEWS.of(graphNode) : null
  const BaseView = graphNode ? CONTENT_VIEWER_NODE_VIEWS.baseViewOf(graphNode) : null
  const part = <NodePartLinesView page={page} node={node} isOneOfSeveral={isOneOfSeveral} />
  if (!kind || !BaseView) return part
  return (
    <EditsSentThrough sending={page.nodes.chosen.viewerSending}>
      <BaseView node={READ_WHEN_CHOSEN} kind={kind.tools}>
        {() => part}
      </BaseView>
    </EditsSentThrough>
  )
}

// A chosen node's lines are read when it is chosen, so its base view reads nothing before drawing it.
const READ_WHEN_CHOSEN = { isRead: true }

function NodePartLinesView({ page, node, isOneOfSeveral }: { page: FilesPage; node: ChosenNode<SessionFileData>; isOneOfSeveral: boolean }) {
  const isCollapsed = isOneOfSeveral && page.openFiles.isCollapsed(partKeyOf(node))
  return (
    <section className="chosen-node-part" aria-label={node.name} data-node-id={node.nodeId}>
      <NodeHeadView page={page} node={node} isOneOfSeveral={isOneOfSeveral} isCollapsed={isCollapsed} />
      {isCollapsed ? null : <NodeBodyView page={page} node={node} />}
    </section>
  )
}

const NO_FORM = ''

// The form a node's lines render in, as its file does. Any run of a markdown file's lines is a page of its own; part of an
// HTML, SVG or JSON file is none, so a node of one renders only when it covers the file.
function formOf(source: NodeSourceData, file: SessionFileData | null): RenderedForm | '' {
  const form = (file?.rendered_form ?? NO_FORM) as RenderedForm | ''
  return form === 'markdown' || source.text?.trim() === file?.text.trim() ? form : NO_FORM
}

// A chosen node's whole part of its file, its rules above it: rendered, when its file opens rendered, with Source a press away, else
// in the source view. The rule pressed marks the lines it names, which the source view does.
function NodeBodyView({ page, node }: { page: FilesPage; node: ChosenNode<SessionFileData> }) {
  const { source: read, file, rule, nodeId, path } = node
  // The node's part with what its lines reach: what the graph answered for the node, then for its file.
  const members = page.members.of(path)
  const source = useMemo(() => (read ? { ...wholePartOf(read), members: [...(read.members ?? []), ...members] } : null), [read, members])
  const [isRendered, setRendered] = useState(!rule)
  useEffect(() => {
    if (rule) setRendered(false)
  }, [rule])
  if (node.note) return <p className="files-note">{node.note}</p>
  if (!source || node.isReadingFile) return <p className="files-note">Opening {node.name || 'the node'}…</p>
  const chooseRule = (slug: string) => {
    page.nodes.chosen.chooseRule(nodeId, slug)
    setRendered(false)
  }
  const form = formOf(source, file)
  const toggle = form ? <RenderedToggleView rendered={isRendered} onChoose={setRendered} /> : null
  if (!file || !form || !isRendered) return <NodeSourceView page={page} node={node} source={source} toggle={toggle} onSelectRule={chooseRule} />
  return <NodePageView page={page} node={node} source={source} file={file} form={form} toggle={toggle} onSelectRule={chooseRule} />
}

type NodeLinesProps = { page: FilesPage; node: ChosenNode<SessionFileData>; source: NodeSourceData; toggle: ReactNode; onSelectRule: (slug: string) => void }

const rulesShown = ({ rules }: ChosenNode<SessionFileData>) => rules.map(rule => ({ name: rule.slug, status: rule.status, messages: ruleHits(rule).map(hit => hit.message).filter(Boolean) }))

// What both views of a node's lines do beside drawing them: comment on them, add them to the chat, and follow a callout.
function useNodeActions(page: FilesPage, path: string) {
  const actions = useMemo(() => new FileCommentsActions(page, () => path), [page, path])
  const addLines = useCallback((lines: CommentLines) => void page.chatContext.add(path, lines), [page, path])
  const goToFile = useCallback((foldOut: SourceCallout) => void page.goTo(foldOut), [page])
  return { actions, addLines, goToFile }
}

// The node's lines in the page every file renders in.
function NodePageView({ page, node, source, file, form, toggle, onSelectRule }: NodeLinesProps & { file: SessionFileData; form: RenderedForm }) {
  const { actions, addLines, goToFile } = useNodeActions(page, node.path)
  return (
    <>
      <SourceRulesView rules={rulesShown(node)} activeRule={node.rule} onSelectRule={onSelectRule} />
      <RenderedPageView form={form} file={file} text={source.text ?? ''} firstLine={source.node.source?.start_line ?? 1} toggle={toggle} callouts={page.callouts} members={source.members} frames={page.frames} actions={actions} onAddToContext={addLines} onGoToFile={goToFile} />
    </>
  )
}

// A chosen node as Edit hands it to the Node Editor: the node the graph answered with its lines, when that answer names
// its place; a folder's part, made from its range, names none, so the Node Editor reads it.
function pressedOf({ nodeId, name, rules, source }: ChosenNode<SessionFileData>): PressedNode {
  return { nodeId, name, rules, node: source?.node.path ? source.node : undefined }
}

// The node's name, which a double-click renames in place (NodeNameView), where it sits, with Edit, which shows it in the
// Node Editor, and its whole file and each other file it is written in a press away. One of several nodes also collapses
// to this line.
function NodeHeadView({ page, node, isOneOfSeveral, isCollapsed }: { page: FilesPage; node: ChosenNode<SessionFileData>; isOneOfSeveral: boolean; isCollapsed: boolean }) {
  const graphNode = node.source?.node
  return (
    <div className="chosen-node-head">
      {isOneOfSeveral ? (
        <button type="button" className="chosen-node-twist" aria-expanded={!isCollapsed} aria-label={isCollapsed ? `Show ${node.name}` : `Collapse ${node.name}`} title={isCollapsed ? `Show ${node.name}` : `Collapse ${node.name} to its name`} onClick={() => page.nodes.chosen.togglePart(node)}>
          <span className="open-file-mark">{isCollapsed ? '▸' : '▾'}</span>
        </button>
      ) : null}
      {graphNode ? (
        <NodeNameView node={{ ...graphNode, node_id: node.nodeId, name: node.name, path: node.nodePath || graphNode.path }} editing={filesPageEditing(page, page.nodes.chosen.viewerSending, CONTENT_VIEWER_NODE_VIEWS)}>
          <span className="chosen-node-name">{node.name}</span>
        </NodeNameView>
      ) : (
        <span className="chosen-node-name">{node.name}</span>
      )}
      <span className="chosen-node-path">{node.path}</span>
      <button type="button" title={`Edit ${node.name} in the Node Editor`} aria-label={`Edit ${node.name}`} onClick={() => void page.nodes.edit(pressedOf(node))}>
        Edit
      </button>
      {node.source ? (
        <button type="button" title={`Open the whole of ${node.path}, with these lines in view`} onClick={() => void page.nodes.chosen.openWholeFile(node)}>
          Whole file
        </button>
      ) : null}
      {page.nodes.chosen.othersOf(node).map(file => (
        <button key={file} type="button" title={`Open ${file}, which ${node.name} is written in too`} onClick={() => void page.nodes.chosen.openOther(node, file)}>
          {file.split('/').at(-1)}
        </button>
      ))}
    </div>
  )
}

// The node's lines in the source view every file shows in, under the numbers its file gives them: the rule pressed marks
// the lines it names and offers Fix this one. Its calls and links open in place, and the comments on its lines show and
// are written as on the whole file.
function NodeSourceView({ page, node, source, toggle, onSelectRule }: NodeLinesProps) {
  const { file, path, nodeId } = node
  const start = source.node.source?.start_line ?? 1
  const end = source.node.source?.end_line ?? start
  const wrapper = useRef<HTMLDivElement>(null)
  const [editor, setEditor] = useState<SourceEditorInstance | null>(null)
  const onEditor = useCallback((made: SourceEditorInstance, monacoApi: Monaco) => {
    page.foldKeys.bindIn(monacoApi)
    setEditor(made)
  }, [page])
  const [wrap, toggleWrap] = useWrap(wrapFailed(page))
  const { actions, addLines, goToFile } = useNodeActions(page, path)
  const callouts = useMemo(() => (file ? calloutsOf(file).filter(callout => callout.line >= start && callout.line <= end) : []), [file, start, end])
  const chosenRule = node.rules.find(rule => rule.slug === node.rule)
  const violation = useMemo(() => (chosenRule ? (selectionForRule(nodeId, chosenRule).violation ?? null) : null), [nodeId, chosenRule])
  const commentBox = useSourceComments({ editor, wrapper, file, shown: { start, end }, actions, onAddToContext: addLines })
  return (
    <div className="file-source" ref={wrapper}>
      <div className="file-source-bar">
        {toggle}
        <WrapToggleView isOn={wrap} onToggle={toggleWrap} />
      </div>
      <SourceView
        source={source}
        violation={violation}
        rules={rulesShown(node)}
        activeRule={node.rule}
        onSelectRule={onSelectRule}
        fixes={{ one: page.nodes.fixOne }}
        language={file ? monacoLanguageOf(file) : undefined}
        keepGlyphMargin
        wordWrap={wrap}
        callouts={callouts}
        onGoToFile={goToFile}
        opensCalls={!file || !isStoryTest(file)}
        onEditor={onEditor}
      />
      {commentBox}
    </div>
  )
}
