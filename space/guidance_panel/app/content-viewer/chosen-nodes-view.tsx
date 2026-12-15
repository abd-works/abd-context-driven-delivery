import type { Monaco } from '@monaco-editor/react'
import { useCallback, useMemo, useRef, useState } from 'react'

import { FileCommentsActions, type CommentLines } from '../shared/files/file-comments-actions'
import type { FilesPage } from '../shared/files/files-page'
import type { ChosenNode } from '../shared/files/files-state'
import { partKeyOf } from '../shared/files/open-files'
import { calloutsOf, isStoryTest, monacoLanguageOf } from '../shared/files/source-of-file'
import { useFilesState } from '../shared/files/use-files-state'
import { ruleHits, selectionForRule } from '../shared/graph/graph-selection'
import { SourceView, type SourceEditorInstance } from '../shared/source/SourceView'
import type { SourceCallout } from '../shared/source/source-callouts'
import { WrapToggleView, useWrap } from './file-source-view'
import { CommentToolbarView, OpenFilesBarView, wrapFailed } from './open-files-bars'
import { useSourceComments } from './source-comments'

// The nodes chosen, one part each in the order they were chosen: the node's file, its rules, and its own lines.
export function ChosenNodesView({ page }: { page: FilesPage }) {
  const { nodes } = useFilesState(page)
  const files = new Map(nodes.flatMap(({ file }) => (file ? [[file.path, file]] : [])))
  const isSeveral = nodes.length > 1
  return (
    <section className="open-file" aria-label="Chosen nodes">
      <CommentToolbarView page={page} comments={[...files.values()].flatMap(file => file.comments)} />
      {isSeveral ? <OpenFilesBarView page={page} /> : null}
      {nodes.map(node => (
        <NodePartView key={partKeyOf(node)} page={page} node={node} isOneOfSeveral={isSeveral} />
      ))}
    </section>
  )
}

function NodePartView({ page, node, isOneOfSeveral }: { page: FilesPage; node: ChosenNode; isOneOfSeveral: boolean }) {
  const isCollapsed = isOneOfSeveral && page.openFiles.isCollapsed(partKeyOf(node))
  return (
    <section className="chosen-node-part" aria-label={node.name} data-node-id={node.nodeId}>
      <NodeHeadView page={page} node={node} isOneOfSeveral={isOneOfSeveral} isCollapsed={isCollapsed} />
      {isCollapsed ? null : <NodeBodyView page={page} node={node} />}
    </section>
  )
}

function NodeBodyView({ page, node }: { page: FilesPage; node: ChosenNode }) {
  if (node.source && !node.note) return <NodeSourceView page={page} node={node} />
  return <p className="files-note">{node.note || `Opening ${node.name || 'the node'}…`}</p>
}

// Where the node sits, with its whole file and each other file it is written in a press away. One of several nodes also
// names itself, and collapses to this line.
function NodeHeadView({ page, node, isOneOfSeveral, isCollapsed }: { page: FilesPage; node: ChosenNode; isOneOfSeveral: boolean; isCollapsed: boolean }) {
  return (
    <div className="chosen-node-head">
      {isOneOfSeveral ? (
        <button type="button" className="chosen-node-name" aria-expanded={!isCollapsed} title={isCollapsed ? `Show ${node.name}` : `Collapse ${node.name} to its name`} onClick={() => page.nodes.togglePart(node)}>
          <span className="open-file-mark">{isCollapsed ? '▸' : '▾'}</span> {node.name}
        </button>
      ) : null}
      <span className="chosen-node-path">{node.path}</span>
      {node.source ? (
        <button type="button" title={`Open the whole of ${node.path}, with these lines in view`} onClick={() => void page.nodes.openWholeFile(node)}>
          Whole file
        </button>
      ) : null}
      {page.nodes.othersOf(node).map(file => (
        <button key={file} type="button" title={`Open ${file}, which ${node.name} is written in too`} onClick={() => void page.nodes.openOther(node, file)}>
          {file.split('/').at(-1)}
        </button>
      ))}
    </div>
  )
}

// A chosen node's own lines in the source view every file shows in, under the numbers its file gives them, its rules
// above them: the one pressed marks the lines it names and offers Fix this one. Its calls and links open in place, and
// the comments on its lines show and are written as on the whole file.
function NodeSourceView({ page, node }: { page: FilesPage; node: ChosenNode }) {
  const { source, file, path, nodeId } = node
  const start = source?.node.source?.start_line ?? 1
  const end = source?.node.source?.end_line ?? start
  const wrapper = useRef<HTMLDivElement>(null)
  const [editor, setEditor] = useState<SourceEditorInstance | null>(null)
  const onEditor = useCallback((made: SourceEditorInstance, monacoApi: Monaco) => {
    page.foldKeys.bindIn(monacoApi)
    setEditor(made)
  }, [page])
  const [wrap, toggleWrap] = useWrap(wrapFailed(page))
  const actions = useMemo(() => new FileCommentsActions(page, () => path), [page, path])
  const addLines = useCallback((lines: CommentLines) => void page.chatContext.add(path, lines), [page, path])
  const goToFile = useCallback((foldOut: SourceCallout) => void page.goTo(foldOut), [page])
  const callouts = useMemo(() => (file ? calloutsOf(file).filter(callout => callout.line >= start && callout.line <= end) : []), [file, start, end])
  const rules = useMemo(() => node.rules.map(rule => ({ name: rule.slug, status: rule.status, messages: ruleHits(rule).map(hit => hit.message).filter(Boolean) })), [node.rules])
  const chosenRule = node.rules.find(rule => rule.slug === node.rule)
  const violation = useMemo(() => (chosenRule ? (selectionForRule(nodeId, chosenRule).violation ?? null) : null), [nodeId, chosenRule])
  const commentBox = useSourceComments({ editor, wrapper, file, shown: { start, end }, actions, onAddToContext: addLines })
  return (
    <div className="file-source" ref={wrapper}>
      <div className="file-source-bar">
        <WrapToggleView isOn={wrap} onToggle={toggleWrap} />
      </div>
      <SourceView
        source={source}
        violation={violation}
        rules={rules}
        activeRule={node.rule}
        onSelectRule={slug => page.nodes.chooseRule(nodeId, slug)}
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
