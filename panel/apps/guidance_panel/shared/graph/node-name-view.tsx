import { useCallback, useState, type ReactNode } from 'react';
import type { NodeData } from '@cdd/harness/graph/graph';
import { editFailed, NodeEditRefused, renamed, renames, type NodeEditing } from '@cdd/harness/graph/node-edits';
import { NameInput, RefusalView } from '@cdd/harness/graph/node-graph-view';
import type { NodeGraphViews } from '@cdd/harness/graph/node-graph-views';
import type { FilesPage } from '../files/files-page';
import { reasonOf } from '../files/reason';
import type { TreeSending } from '@cdd/harness/graph/explorer-trees';

// A node's name, as every pane that draws nodes shows it: the Knowledge Graph's tree, the File Explorer's graph list and
// the Content Viewer (the person, 2026-12-17: "double click a node name --> edit box for node, esc cancel, enter saves
// default for all nodes"). A double-click puts an edit box holding the name in its place; Enter renames the node through
// its generated edits, sent through the pane's sending (renamed), which draws the new name at once and says Saving, Saved
// or Not saved; Escape, or leaving the box, puts the name back and sends nothing. A refusal the graph wrote for the person
// is said beside the name; any other failure goes where the pane sends failures (NodeEditing.failed). A pane that edits
// nothing, or a node whose kind gives no rename, such as a practice's root, shows the name as it is.
export function NodeNameView({ node, editing, children }: { node: NodeData; editing?: NodeEditing; children: ReactNode }) {
  const [isRenaming, setRenaming] = useState(false);
  const [refusal, setRefusal] = useState('');
  const closeRefusal = useCallback(() => setRefusal(''), []);
  if (!editing || !renames(editing, node)) return <>{children}</>;
  const rename = async (name: string) => {
    try {
      await renamed(editing, node, name);
    } catch (error) {
      if (error instanceof NodeEditRefused) return setRefusal(error.message);
      editFailed(editing, error, `rename ${node.name} to ${name}`);
    }
  };
  if (isRenaming) {
    return <NameInput initial={node.name} label="New name" onCancel={() => setRenaming(false)} onDone={(name) => { setRenaming(false); if (name && name !== node.name) void rename(name); }} />;
  }
  return (
    <span className="node-name-view" title="Double-click to rename" onDoubleClick={() => { setRefusal(''); setRenaming(true); }}>
      {children}
      {refusal ? <RefusalView refusal={refusal} onClose={closeRefusal} /> : null}
    </span>
  );
}

// How a pane of the Files app edits the nodes it draws, through sending, with the node views the pane's app registers
// (views): the File Explorer's graph list through its trees' edits, the Content Viewer through the chosen nodes' sending. The chosen nodes take a node an edit changed, and a
// failure that is no refusal is told among the page's failures.
export function filesPageEditing(page: FilesPage, sending: TreeSending, views: NodeGraphViews): NodeEditing {
  return {
    views,
    api: page.api,
    sending,
    changed: (nodeId, node) => page.nodes.nodeChanged(nodeId, node),
    failed: (failure, context) => page.notices.fail(`The Files app did not ${context}: ${reasonOf(failure)}`, `Renaming a node in place, calling graph.batch`, { kind: 'graph_view' }),
  };
}
