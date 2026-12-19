import type { NodeEditing } from '@cdd/harness/graph/node-edits';
import type { NodeGraphViews } from '@cdd/harness/graph/node-graph-views';
import type { TreeSending } from '@cdd/harness/graph/explorer-trees';
import type { FilesPage } from './files-page';
import { reasonOf } from '@cdd/cdd-page-failures';

// How a pane of the Files app edits the nodes it draws, through sending, with the node views the pane's app registers
// (views): the File Explorer's graph list through its trees' edits, the Content Viewer through the chosen nodes' sending. The chosen nodes take a node an edit changed, and a
// failure that is no refusal is told among the page's failures.
export function filesPageEditing(page: FilesPage, sending: TreeSending, views: NodeGraphViews): NodeEditing {
  return {
    views,
    api: page.api,
    sending,
    changed: (nodeId, node) => page.nodes.chosen.nodeChanged(nodeId, node),
    failed: (failure, context) => page.notices.fail(`The Files app did not ${context}: ${reasonOf(failure)}`, `Renaming a node in place`, { kind: 'graph_view' }),
  };
}
