import { useState, useSyncExternalStore } from 'react'

import type { RuleOnNodeData, NodeMetricData } from '../../../harness/graph/web/generated/graph'
import { EditsSentThrough } from '@cdd/harness/graph/node-edits-views'
import { PanelSavingView } from '@guidance-panel/shared/panel-saving-view'
import type { NodeEdited } from '@cdd/harness/graph/node-view'
import type { ExplorerEntryData } from '../../../space/session/web/generated/session'
import { isAlso } from '@guidance-panel/shared/graph/graph-selection'
import { labelOf, rowsBelow, type TreeDrawing } from '@cdd/harness/graph/explorer-trees'
import { FILE_EXPLORER_NODE_VIEWS } from './practice-node-views'
import { NodeNameView } from '@cdd/harness/graph/node-name-view'
import { filesPageEditing } from '@guidance-panel/shared/files/files-page-editing'
import { LoadProgressView } from '@guidance-panel/shared/graph/LoadProgressView'
import { WAITING_FOR_FILES } from '@guidance-panel/shared/graph/query-progress'
import { KindMark } from '@guidance-panel/shared/labels/kind-mark'
import { NodeCommentView } from '@guidance-panel/shared/files/node-comment-view'
import { ViolationCount, violationsSaid } from '@guidance-web/violation-count'
import { FixButton } from '@guidance-panel/shared/source/FixButton'

import { isFailing, ruleTitleOf } from '@cdd/harness/graph/node-rules'
import type { FilesPage } from '@guidance-panel/shared/files/files-page'
import type { FilesGraphState } from '@guidance-panel/shared/files/files-state'
import { NodeRemoveView } from '@cdd/harness/graph/node-remove-view'

// The entries the graph list shows open, drawn again each time one opens, closes or ends opening.
function useOpenNodes(page: FilesPage): number {
  return useSyncExternalStore(page.graph.openNodes.changed, () => page.graph.openNodes.version)
}

function useFilesState(page: FilesPage) {
  return useSyncExternalStore(page.store.subscribe, () => page.store.state)
}

// A node's row as the Graph app draws it: a twist while it holds entries below it, then its kind's mark, its label and
// the violations of the node and every node under it, added up, while there are any (ExplorerEntry.violation_total),
// which select it, a double-click on the name, which renames the node in place (NodeNameView), and Edit, which chooses
// it and shows it in the Node Editor. A node of a practice's kind is drawn on
// its practice's generated base view, with the ✕ that removes it through the base (PracticeNodeRowView); any other,
// such as a practice's root, as it is.
function GraphRowView({ page, entry, hasBelow }: { page: FilesPage; entry: ExplorerEntryData; hasBelow: boolean }) {
  const kind = FILE_EXPLORER_NODE_VIEWS.of(entry.node)
  const BaseView = FILE_EXPLORER_NODE_VIEWS.baseViewOf(entry.node)
  if (!kind || !BaseView) return <GraphRowLineView page={page} entry={entry} hasBelow={hasBelow} />
  const removedFromTrees: TreeDrawing = trees => trees.withRemoved(entry.node.node_id)
  return (
    <EditsSentThrough sending={page.graph.sending} drawing={removedFromTrees}>
      <BaseView node={READ_WITH_THE_TREES} kind={kind.tools} read={() => page.graph.read()}>
        {edited => <GraphRowLineView page={page} entry={entry} hasBelow={hasBelow} removes={remover(page, entry, edited)} />}
      </BaseView>
    </EditsSentThrough>
  )
}

// A graph-list entry's node is read with the trees, so its base view reads nothing before drawing it, and reads the
// list again once an edit of it is saved.
const READ_WITH_THE_TREES = { isRead: true }

// What the ✕ of a node of a practice's kind does once the person answers Yes to its question in the page (NodeRemoveView): the node's generated remove, sent
// through its base view, which gives the page's catch what was entered, draws the node gone at once and says Saving,
// then Saved and reads the list again, or brings it back with Not saved and why. None for a node its practice gives no
// remove, such as a UX map. A failure that is no refusal goes to the page's failures.
function remover(page: FilesPage, entry: ExplorerEntryData, edited: NodeEdited): (() => void) | undefined {
  const edits = FILE_EXPLORER_NODE_VIEWS.of(entry.node)?.client(page.api, entry.node.file_named_by_tools, entry.node.path).edits
  const remove = edits?.remove?.bind(edits)
  if (!remove) return undefined
  const name = labelOf(entry)
  return () => {
    edited.sent({ operation: 'remove', values: {} }, () => page.graph.removed(remove())).catch(failure => page.notices.fail(`${name} was not removed: ${failure instanceof Error ? failure.message : String(failure)}`, 'Removing a node in the Files app graph view', { kind: 'graph_view' }))
  }
}

function GraphRowLineView({ page, entry, hasBelow, removes }: { page: FilesPage; entry: ExplorerEntryData; hasBelow: boolean; removes?: () => void }) {
  useOpenNodes(page)
  const isOpen = page.graph.isOpen(entry)
  const isSelected = page.graph.isSelected(entry)
  return (
    <div className="tree-row">
      {hasBelow ? (
        <button className="tree-twist" aria-expanded={isOpen} aria-label={`${isOpen ? 'Close' : 'Open'} ${labelOf(entry)}`} onClick={() => void page.graph.toggle(entry)}>
          {isOpen ? '▼' : '▶'}
        </button>
      ) : (
        <span className="tree-twist-spacer" />
      )}
      <NodeCommentView node={entry.node}>
        <NodeNameView node={entry.node} editing={filesPageEditing(page, page.graph.sending, FILE_EXPLORER_NODE_VIEWS)}>
        <button className={['graph-node', isSelected ? 'selected' : '', page.graph.rules.breaksARule(entry) ? 'tree-violating' : ''].filter(Boolean).join(' ')} aria-pressed={isSelected} title={`${entry.node.type_label} ${labelOf(entry)}`} onClick={event => void page.graph.select(entry, isAlso(event))}>
          <KindMark label={entry.node.type_label} mark={FILE_EXPLORER_NODE_VIEWS.markOf(entry.node.type_label)} />
          <span className="node-name">{labelOf(entry)}</span>
          {entry.violation_total ? <ViolationCount count={entry.violation_total} title={`${violationsSaid(entry.violation_total)} in ${labelOf(entry)} and the nodes under it`} /> : null}
        </button>
        </NodeNameView>
      </NodeCommentView>
      <button type="button" className="node-edit" title={`Edit ${labelOf(entry)} in the Node Editor`} aria-label={`Edit ${labelOf(entry)}`} onClick={() => void page.graph.edit(entry)}>
        Edit
      </button>
      {removes ? <NodeRemoveView node={{ name: labelOf(entry), type_label: entry.node.type_label, removal_question: entry.node.removal_question }} onRemove={removes} /> : null}
    </div>
  )
}

// One node of a practice tree, with the entries below it while it is open.
function GraphEntryView({ page, entry }: { page: FilesPage; entry: ExplorerEntryData }) {
  useFilesState(page)
  useOpenNodes(page)
  const below = page.graph.childrenOf(entry)
  const rules = page.graph.rules.shownOn(entry)
  const metrics = entry.metrics
  const isOpen = page.graph.isOpen(entry)
  return (
    <li className="graph-entry" data-kind={entry.node.type}>
      <GraphRowView page={page} entry={entry} hasBelow={below.length > 0 || metrics.length > 0 || rules.length > 0 || entry.children_left_out > 0} />
      {isOpen && (below.length || metrics.length || rules.length) ? (
        <ul>
          {metrics.length ? <MetricsView metrics={metrics} /> : null}
          {rules.length ? <RulesView page={page} entry={entry} rules={rules} /> : null}
          {rowsBelow({ ...entry, children: below }).map(row =>
            'relation' in row ? (
              <RelationView key={`${entry.node.node_id}:${row.relation}`} page={page} relation={row.relation} entries={row.entries} />
            ) : (
              <GraphEntryView key={row.entry.node.node_id} page={page} entry={row.entry} />
            ),
          )}
        </ul>
      ) : null}
    </li>
  )
}

// The entries one relationship puts below a node, as the Graph app shows them: one closed row named for the
// relationship's kind, such as invokes, a person opens to see each entry its edges place there.
function RelationView({ page, relation, entries }: { page: FilesPage; relation: string; entries: ExplorerEntryData[] }) {
  const [isOpen, setOpen] = useState(false)
  return (
    <li className="graph-entry" data-kind={relation} data-relation={relation}>
      <div className="tree-row">
        <button className="tree-twist" aria-expanded={isOpen} aria-label={`${isOpen ? 'Close' : 'Open'} ${relation}`} onClick={() => setOpen(!isOpen)}>
          {isOpen ? '▼' : '▶'}
        </button>
        <span className="graph-node">
          <KindMark label={relation} />
          <span className="node-name">{relation}</span>
        </span>
      </div>
      {isOpen ? (
        <ul>
          {entries.map(child => (
            <GraphEntryView key={child.node.node_id} page={page} entry={child} />
          ))}
        </ul>
      ) : null}
    </li>
  )
}

// A node's metrics, under it as the Graph app shows them: one closed metrics group, then each metric as the graph says
// it, with its value and its limit, marked when it is past the limit.
function MetricsView({ metrics }: { metrics: NodeMetricData[] }) {
  const [isOpen, setOpen] = useState(false)
  return (
    <li className="graph-entry" data-kind="Metrics">
      <div className="tree-row">
        <button className="tree-twist" aria-expanded={isOpen} aria-label={`${isOpen ? 'Close' : 'Open'} metrics`} onClick={() => setOpen(!isOpen)}>
          {isOpen ? '▼' : '▶'}
        </button>
        <span className="graph-node">
          <KindMark label="Metrics" />
          <span className="node-name">metrics</span>
        </span>
      </div>
      {isOpen ? (
        <ul>
          {metrics.map(metric => (
            <li key={metric.name} className="graph-entry" data-kind="Metric">
              <div className="tree-row">
                <span className="tree-twist-spacer" />
                <span className={['graph-node', metric.is_past_limit ? 'tree-violating' : ''].filter(Boolean).join(' ')}>
                  <KindMark label="Metric" />
                  <span className="node-name">{metric.said}</span>
                </span>
              </div>
            </li>
          ))}
        </ul>
      ) : null}
    </li>
  )
}

// The rules a node is judged by, under it as the Graph app shows them: one closed rules group, then each rule marked
// passing, broken or left to the agent's judgement. A broken rule's title carries its message, which a hover shows,
// selecting it shows the node with the lines it names marked, and it offers Fix this one, for the rule on this node, and Fix rule,
// for the rule on every node the view shows.
function RulesView({ page, entry, rules }: { page: FilesPage; entry: ExplorerEntryData; rules: RuleOnNodeData[] }) {
  const [isOpen, setOpen] = useState(false)
  return (
    <li className="graph-entry" data-kind="Rules">
      <div className="tree-row">
        <button className="tree-twist" aria-expanded={isOpen} aria-label={`${isOpen ? 'Close' : 'Open'} rules`} onClick={() => setOpen(!isOpen)}>
          {isOpen ? '▼' : '▶'}
        </button>
        <span className="graph-node rules-group">
          <KindMark label="Rules" />
          <span className="node-name">rules</span>
        </span>
      </div>
      {isOpen ? (
        <ul>
          {rules.map(rule => (
            <li key={rule.slug} className="graph-entry" data-kind="Rule">
              <div className="tree-row">
                <span className="tree-twist-spacer" />
                <button className={`graph-node rule-status ${rule.status}`} title={ruleTitleOf(rule)} onClick={() => void page.graph.selectRule(entry, rule)}>
                  <KindMark label="Rule" />
                  <span className="node-name">{rule.slug}</span>
                </button>
                {isFailing(rule) ? (
                  <span className="graph-rule-fixes">
                    <FixButton label="Fix this one" title={`Send the fix of ${rule.slug} on ${entry.node.name} to the chat chosen for messages`} testId="graph-fix-one" fix={() => page.graph.fix({ rule: rule.slug, nodeId: entry.node.node_id })} />
                    <FixButton label="Fix rule" title={`Send the fix of ${rule.slug} on every node the graph view shows to the chat chosen for messages`} testId="graph-fix-rule" fix={() => page.graph.fix({ rule: rule.slug })} />
                  </span>
                ) : null}
              </div>
            </li>
          ))}
        </ul>
      ) : null}
    </li>
  )
}


// Fix all above the trees, for every broken rule the graph view shows, then what the pane says of the edits sent from
// the list: Saving, Saved or Not saved and why, as every view that edits the graph says it.
function GraphFixAllView({ page }: { page: FilesPage }) {
  const { graph } = useFilesState(page)
  return (
    <>
      {graph.trees?.length ? (
        <div className="graph-filter-bar">
          <FixButton label="Fix all" title="Send the fix of every broken rule the graph view shows to the chat chosen for messages" testId="graph-fix-all" fix={() => page.graph.fix()} />
        </div>
      ) : null}
      <PanelSavingView saving={graph.saving} pane="File Explorer" />
    </>
  )
}

// The file bar's graph view: Fix all, then the practice trees of the session's graph holding only the nodes of the files
// the bar lists, each collapsed until a person opens it. The tree it shows draws every edit the page makes while the
// list shows it, as the base decides (NodeTree).
export function FilesGraphView({ page }: { page: FilesPage }) {
  const { graph } = useFilesState(page)
  return (
    <>
      <GraphFixAllView page={page} />
      <GraphTreesView page={page} graph={graph} />
    </>
  )
}

function GraphTreesView({ page, graph }: { page: FilesPage; graph: FilesGraphState }) {
  if (page.graph.isListingFiles) return <LoadProgressView loadingLabel={WAITING_FOR_FILES} loadingLog={[]} />
  if (graph.isReading) return <LoadProgressView loadingLabel="Reading the session's graph…" loadingLog={graph.log} />
  if (!Array.isArray(graph.trees) || !graph.trees.length) return <p className="files-note">The graph holds no node of these files.</p>
  return (
    <ul className="tree graph-tree" aria-label="Graph">
      {graph.trees.map(tree => (
        <GraphEntryView key={tree.node.node_id} page={page} entry={tree} />
      ))}
    </ul>
  )
}
