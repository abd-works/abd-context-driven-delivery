import { useEffect, useState } from 'react';
import { KindMark } from '../../shared/labels/kind-mark';
import { ViolationCount, violationsSaid } from '@guidance-app/violation-count';
import type { ExplorerEntryData, RuleOnNodeData, NodeMetricData } from '@cdd/harness/graph/graph';
import { ExplorerTrees, labelOf, rowsBelow } from '../../shared/graph/explorer-trees';
import { NOT_CHECKED_YET, UNCHECKED, isAlso, ruleHits, selectionForRule, type GraphSelection } from '../../shared/graph/graph-selection';
import { reasonOf } from '@cdd/cdd-page-failures';
import { failures } from './graph-page';
import { LoadProgressView } from '../../shared/graph/LoadProgressView';
import { NodeCommentView } from '../../shared/files/node-comment-view';
import { NodeGraphView, nodeDragging, useDragEndedWhenGone, type NodeAround, type NodeDrop, type NodeEditing } from './node-graph-view';

type GraphViewProps = {
  trees: ExplorerTrees;
  loading: boolean;
  loadingLabel?: string;
  loadingLog?: string[];
  error: string;
  selectedIds: string[];
  activeRule: string;
  // Whether the guidance panel's Rules is on: off, no entry shows its rules or is marked as breaking one.
  rulesShownOf: (entry: ExplorerEntryData) => RuleOnNodeData[];
  onSelect: (selection: GraphSelection, also: boolean) => void;
  // Reads the entries a closed entry left out, the first time a person opens it.
  onOpenBranch: (nodeId: string) => Promise<void>;
  editing: NodeEditing;
  // Opens the violations of a practice in the right panel, as a press on an entry's count asks; without it a count is
  // only shown.
  onOpenViolations?: (practice: string) => void;
};

// The entries of the tree a person opened, by their key, kept by the tree rather than by each entry: a read that answers
// no tree for a moment, such as All files while the session lists its files, takes every entry away, and each that comes
// back opens again as the person left it. A node's relationship, metrics, warnings and rules rows are kept under the
// node's key and the row's name (<node>:metrics).
class OpenEntries {
  constructor(private readonly state: [ReadonlySet<string>, (change: (open: ReadonlySet<string>) => ReadonlySet<string>) => void]) {}

  isOpen(key: string): boolean {
    return this.state[0].has(key);
  }

  // Opens each entry of keys, so a node added under it shows; one open already stays open.
  opened(keys: string[]): void {
    this.state[1]((open) => (keys.every((key) => open.has(key)) ? open : new Set([...open, ...keys])));
  }

  // The entry from opened as to instead, as a node an edit gave another id stays open under it; from is open no longer,
  // so once the person closes to it stays closed, whenever its entry is drawn again.
  movedTo(from: string, to: string): void {
    this.state[1]((open) => {
      if (!open.has(from)) return open;
      const changed = new Set(open);
      changed.delete(from);
      return changed.add(to);
    });
  }

  toggle(key: string): void {
    this.state[1]((open) => {
      const changed = new Set(open);
      if (!changed.delete(key)) changed.add(key);
      return changed;
    });
  }
}

export function GraphView({ trees, loading, loadingLabel, loadingLog = [], error, selectedIds, activeRule, rulesShownOf, onSelect, onOpenBranch, editing, onOpenViolations }: GraphViewProps) {
  const opened = new OpenEntries(useState<ReadonlySet<string>>(() => new Set()));
  return (
    <div className="panel" data-testid="practice-graph-tree">
      {error && !loading ? (
        <div className="scan-error empty-state" data-testid="scan-error">
          <button type="button" className="copy-diagnosis" onClick={() => void copyDiagnosis(error)}>
            Copy for AI
          </button>
          <pre>{error}</pre>
        </div>
      ) : null}
      <ul className="tree">
        {trees.entries.map((node) => (
          <TreeNode key={node.node.node_id || node.node.name} node={node} around={aroundOf(trees.entries, node, null)} trees={trees} opened={opened} selectedIds={selectedIds} activeRule={activeRule} rulesShownOf={rulesShownOf} onSelect={onSelect} onOpenBranch={onOpenBranch} editing={editing} onOpenViolations={onOpenViolations} />
        ))}
      </ul>
      {/* The load steps under the tree, so the tree stays at the top while the log grows (the person, 2026-12-16:
          "can we put the display log below the graph?"). */}
      {loading ? <LoadProgressView loadingLabel={loadingLabel} loadingLog={loadingLog} /> : null}
    </div>
  );
}

type TreeRowProps = {
  trees: ExplorerTrees;
  opened: OpenEntries;
  selectedIds: string[];
  activeRule: string;
  rulesShownOf: (entry: ExplorerEntryData) => RuleOnNodeData[];
  onSelect: (selection: GraphSelection, also: boolean) => void;
  onOpenBranch: (nodeId: string) => Promise<void>;
  editing: NodeEditing;
  onOpenViolations?: (practice: string) => void;
};

// What a drop after entry needs of the entries beside it: the next of its own type among them, and the parent they are under.
function aroundOf(entries: ExplorerEntryData[], entry: ExplorerEntryData, parent: ExplorerEntryData | null): NodeAround {
  const next = entries.slice(entries.indexOf(entry) + 1).find((each) => each.node.type === entry.node.type);
  return { next: next?.node ?? null, parent: parent?.node ?? null };
}

// How an entry looks while a node dragged over it would go before it, after it or inside it, as the Kanban backlog shows it.
const DROP_LOOKS: Record<NodeDrop, string> = { before: 'is-drop-before', after: 'is-drop-after', inside: 'is-drop-over' };

// One entry of the tree: its node's row, then, opened, the entries below it and a row for the rules its node runs.
// The violations of the node and of every node under it, added up (ExplorerEntry.violation_total), so a broken story
// shows on its epic while the epic is closed; nothing while none is broken. Where the page opens violations, the count
// is a button of its own beside the node's, which opens the violations of the node's practice in the right panel (the
// person, 2026-12-17: "click from kg should open violation panel!").
function ViolationTotal({ entry, onOpen }: { entry: ExplorerEntryData; onOpen?: (practice: string) => void }) {
  if (!entry.violation_total) return null;
  const said = `${violationsSaid(entry.violation_total)} in ${labelOf(entry)} and the nodes under it`;
  const count = <ViolationCount count={entry.violation_total} title={said} testId="tree-violation-total" />;
  const practice = entry.node.practice;
  if (!onOpen || !practice) return count;
  return (
    <button type="button" className="tree-violations" aria-label={`${said}: open them in the right panel`} onClick={() => onOpen(practice)}>
      {count}
    </button>
  );
}

function TreeNode({ node: entry, around = {}, ...row }: TreeRowProps & { node: ExplorerEntryData; around?: NodeAround }) {
  const { trees, opened, selectedIds, rulesShownOf, onSelect, onOpenBranch, editing, onOpenViolations } = row;
  const key = entry.node.node_id || entry.node.name;
  const open = opened.isOpen(key);
  // A node an edit gave another id, such as a renamed story, stays open as the person left it, so the branch it had
  // open is read again under its new path, its story test with it; a whole read of the trees later keeps it open too.
  const firstId = trees.firstIdOf(entry.node.node_id);
  useEffect(() => {
    if (firstId !== key && opened.isOpen(firstId)) opened.movedTo(firstId, key);
  }, [firstId, key]);
  // The trees the entry's children were last asked for and answered, or failed to be.
  const [answeredFor, setAnsweredFor] = useState<object | null>(null);
  const shown = entry.node;
  const leftOut = entry.children_left_out;
  const opening = open && leftOut > 0 && answeredFor !== trees.firstRead;
  // An open entry whose answer left its children out reads them: when a person opens it, and when new trees, after a
  // change of filter, arrive under an entry already open. Until they answer, the entry says it is opening.
  useEffect(() => {
    if (!open || leftOut === 0) return;
    void onOpenBranch(shown.node_id).finally(() => setAnsweredFor(trees.firstRead));
  }, [open, leftOut, shown.node_id, trees.firstRead]);
  const rules = rulesShownOf(entry);
  const opens = entry.children.length > 0 || entry.metrics.length > 0 || entry.warnings.length > 0 || rules.length > 0 || leftOut > 0;
  const violating = rules.some((rule) => rule.status === 'violating');
  const isSelected = selectedIds.includes(shown.node_id);
  const [drop, setDrop] = useState<NodeDrop | null>(null);
  useDragEndedWhenGone(shown);
  const below = rowsBelow(entry);
  const children = below.flatMap((each) => ('entry' in each ? [each.entry] : []));
  return (
    <li data-node-id={shown.node_id} data-kind={shown.type} className={isSelected ? 'is-selected' : undefined}>
      <div className={['tree-row', drop ? DROP_LOOKS[drop] : ''].filter(Boolean).join(' ')} {...nodeDragging(shown, editing, shown.path ? around : { ...around, children: children.map((each) => each.node) }, setDrop)}>
        <TreeTwist opens={opens} open={open} label={labelOf(entry)} testId="tree-expand" onToggle={() => opened.toggle(key)} />
        <NodeCommentView node={shown}>
          <button
            type="button"
            className={[isSelected ? 'selected' : '', violating ? 'tree-violating' : rules.some((rule) => rule.status === 'candidate') ? 'tree-candidate' : ''].filter(Boolean).join(' ')}
            aria-pressed={isSelected}
            onClick={(event) => onSelect({ nodeId: shown.node_id }, isAlso(event))}
          >
            <KindMark label={shown.type_label} />
            <span className="node-name">{labelOf(entry)}</span>
          </button>
        </NodeCommentView>
        <ViolationTotal entry={entry} onOpen={onOpenViolations} />
        <NodeGraphView node={shown} editing={editing} creations={entry.creations} shownUnder={(ids) => opened.opened(ids)} />
      </div>
      {open && opens ? (
        <ul aria-busy={opening}>
          {opening ? <OpeningNode label={labelOf(entry)} /> : null}
          {below.map((each) =>
            'relation' in each ? (
              <RelationNode key={`${shown.node_id}:${each.relation}`} ownerKey={key} relation={each.relation} entries={each.entries} {...row} />
            ) : (
              <TreeNode key={each.entry.node.node_id || each.entry.node.name} node={each.entry} around={aroundOf(children, each.entry, entry)} {...row} />
            ),
          )}
          {entry.metrics.length > 0 ? <MetricsNode ownerKey={key} opened={opened} metrics={entry.metrics} /> : entry.is_unread ? <NotKnownNode of="metrics" /> : null}
          {entry.warnings.length > 0 ? <WarningsNode ownerKey={key} opened={opened} warnings={entry.warnings} /> : entry.is_unread ? <NotKnownNode of="warnings" /> : null}
          {rules.length > 0 ? <RulesNode ownerKey={key} ownerId={shown.node_id} rules={rules} {...row} /> : null}
        </ul>
      ) : null}
    </li>
  );
}

// Where an entry's children go, while the graph reads them.
function OpeningNode({ label }: { label: string }) {
  return (
    <li className="tree-opening" data-testid="tree-opening" role="status">
      <div className="tree-row">
        <span className="tree-twist-spacer" />
        Opening {label}…
      </div>
    </li>
  );
}

// The metrics or the warnings of a node whose files the graph has not all read: what they are is not known, which is not
// the same as having none.
function NotKnownNode({ of }: { of: 'metrics' | 'warnings' }) {
  return (
    <li className="tree-unread" data-kind={of} title={`The ${of} of this node show once the graph has read every file that holds it`}>
      <div className="tree-row">
        <span className="tree-twist-spacer" />
        {of}: not known yet
      </div>
    </li>
  );
}

// The entries one relationship puts below a node, one row named for its kind a person opens to see them.
function RelationNode({ ownerKey, relation, entries, ...row }: TreeRowProps & { ownerKey: string; relation: string; entries: ExplorerEntryData[] }) {
  const key = `${ownerKey}:${relation}`;
  const open = row.opened.isOpen(key);
  return (
    <li data-kind={relation} data-relation={relation}>
      <div className="tree-row">
        <TreeTwist opens open={open} label={relation} testId="tree-expand" onToggle={() => row.opened.toggle(key)} />
        <button type="button" onClick={() => row.opened.toggle(key)}>
          <KindMark label={relation} />
          <span className="node-name">{relation}</span>
        </button>
      </div>
      {open ? (
        <ul>
          {entries.map((entry) => (
            <TreeNode key={entry.node.node_id || entry.node.name} node={entry} {...row} />
          ))}
        </ul>
      ) : null}
    </li>
  );
}

// A node's metrics, one row a person opens to see each metric as the graph says it, with its value and its limit; kept
// open by the tree under its node's key, as the node's own entry is.
function MetricsNode({ ownerKey, opened, metrics }: { ownerKey: string; opened: OpenEntries; metrics: NodeMetricData[] }) {
  const key = `${ownerKey}:metrics`;
  const open = opened.isOpen(key);
  return (
    <li data-kind="metrics">
      <div className="tree-row">
        <TreeTwist opens open={open} label="metrics" testId="tree-expand-metrics" onToggle={() => opened.toggle(key)} />
        <button type="button" onClick={() => opened.toggle(key)}>
          <KindMark label="Metrics" />
          <span className="node-name">metrics</span>
        </button>
      </div>
      {open ? (
        <ul>
          {metrics.map((metric) => (
            <li key={metric.name} data-kind="Metric">
              <div className="tree-row">
                <span className="tree-twist-spacer" />
                <span className={metric.is_past_limit ? 'tree-violating' : undefined}>
                  <KindMark label="Metric" />
                  <span className="node-name">{metric.said}</span>
                </span>
              </div>
            </li>
          ))}
        </ul>
      ) : null}
    </li>
  );
}

// A node's warnings, one row a person opens to see each as the graph says it, such as a fidelity that still keeps the
// node in a folder named as it was before a rename. A warning is no violation, so its row is drawn as a warning.
function WarningsNode({ ownerKey, opened, warnings }: { ownerKey: string; opened: OpenEntries; warnings: ExplorerEntryData['warnings'] }) {
  const key = `${ownerKey}:warnings`;
  const open = opened.isOpen(key);
  return (
    <li data-kind="warnings">
      <div className="tree-row">
        <TreeTwist opens open={open} label="warnings" testId="tree-expand-warnings" onToggle={() => opened.toggle(key)} />
        <button type="button" className="tree-warning" onClick={() => opened.toggle(key)}>
          <KindMark label="Warnings" />
          <span className="node-name">warnings</span>
        </button>
      </div>
      {open ? (
        <ul>
          {warnings.map((warning) => (
            <li key={`${warning.fidelity}:${warning.kept_in}`} data-kind="Warning">
              <div className="tree-row">
                <span className="tree-twist-spacer" />
                <span className="tree-warning">
                  <KindMark label="Warning" />
                  <span className="node-name">{warning.message}</span>
                </span>
              </div>
            </li>
          ))}
        </ul>
      ) : null}
    </li>
  );
}

// The rules a node runs, one row a person opens to see each rule's row.
function RulesNode({ ownerKey, ownerId, rules, ...row }: TreeRowProps & { ownerKey: string; ownerId: string; rules: RuleOnNodeData[] }) {
  const key = `${ownerKey}:rules`;
  const open = row.opened.isOpen(key);
  return (
    <li data-kind="rules" data-testid="tree-rules">
      <div className="tree-row">
        <TreeTwist opens open={open} label="rules" testId="tree-expand-rules" onToggle={() => row.opened.toggle(key)} />
        <button type="button" onClick={() => row.opened.toggle(key)}>
          <KindMark label="Rules" />
          <span className="node-name">rules</span>
        </button>
      </div>
      {open ? (
        <ul>
          {rules.map((rule) => (
            <RuleNode key={rule.slug} ownerId={ownerId} rule={rule} {...row} />
          ))}
        </ul>
      ) : null}
    </li>
  );
}

// One rule a node runs, marked by its status; choosing it chooses the node, whose broken lines show.
function RuleNode({ ownerId, rule, selectedIds, activeRule, onSelect }: TreeRowProps & { ownerId: string; rule: RuleOnNodeData }) {
  const hits = ruleHits(rule);
  const isCandidate = rule.status === 'candidate';
  const hitHint = (rule.status === 'violating' || isCandidate) && hits.length > 0 ? hits.map((hit) => hit.message).join('\n') : undefined;
  const violationHint = hitHint && isCandidate ? `Candidate for a judge to read, not an error:\n${hitHint}` : hitHint;
  const isUnchecked = rule.status === UNCHECKED;
  const selected = ownerId === selectedIds.at(-1) && rule.slug === activeRule;
  return (
    <li data-kind="Rule" className={selected ? 'is-selected' : undefined}>
      <div className="tree-row">
        <span className="tree-twist-spacer" />
        <button
          type="button"
          className={[selected ? 'selected' : '', `rule-status ${rule.status}`].filter(Boolean).join(' ')}
          title={isUnchecked ? NOT_CHECKED_YET : violationHint}
          data-testid={isCandidate ? 'tree-candidate-rule' : violationHint ? 'tree-violation-rule' : 'tree-rule'}
          onClick={() => onSelect(selectionForRule(ownerId, rule), false)}
        >
          <KindMark label="Rule" />
          <span className="node-name">{rule.slug}</span>
          {isUnchecked ? <span className="rule-unchecked">not checked yet</span> : null}
        </button>
      </div>
    </li>
  );
}

// The twist that opens a row, or the space it would take on a row that opens nothing.
function TreeTwist({ opens, open, label, testId, onToggle }: { opens: boolean; open: boolean; label: string; testId: string; onToggle: () => void }) {
  if (!opens) return <span className="tree-twist-spacer" />;
  return (
    <button type="button" className="tree-twist" data-testid={testId} aria-expanded={open} aria-label={`${open ? 'Collapse' : 'Expand'} ${label}`} onClick={onToggle}>
      {open ? '▼' : '▶'}
    </button>
  );
}

// The diagnosis copied for a person to paste to an agent; a copy the browser refuses is shown and sent to the chat.
async function copyDiagnosis(error: string) {
  try {
    await navigator.clipboard.writeText(error);
  } catch (cause) {
    failures.fail(`The diagnosis was not copied: ${reasonOf(cause)}`, 'Copy for AI in the Graph app');
  }
}
