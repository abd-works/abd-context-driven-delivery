import { useEffect, useSyncExternalStore } from 'react';
import type { ChosenInPanes } from '@guidance-panel/shared/files/chosen-nodes';
import type { WindowSync } from '@cdd/harness/windows/window-sync';
import { WindowSyncBar } from '@cdd/harness/windows/window-sync-bar';
import { PaneSync, usePaneParent } from '@panes-app/pane-actions';
import { NODE_EDITOR_NODE_VIEWS } from './practice-node-views';
import { NodeEditorView } from './node-editor-view';
import { PanelSavingView } from '@guidance-panel/shared/panel-saving-view';
import { failures } from '@guidance-panel/shared/page-failures';
import { useEntriesCaught } from '@cdd/harness/graph/node-view';
import './node-editor.css';

const CHOOSE_ONE = 'Choose a node in any pane, or press Edit on one, to edit it here.';

// The Node Editor pane: the node chosen last in any pane of the page (ChosenNodes.edited), as its practice edits it.
// With none chosen it says to choose one; while the graph reads a node another window named, it says so. Each edit is
// sent through the page's one sending, drawn at once on every pane of the page, the Knowledge Graph's tree and the File
// Explorer's graph list included (ChosenNodes.editorSending), said Saving and Saved under the node, and a node an edit renamed is edited as it is now (ChosenNodes.nodeChanged).
export function NodeEditorPane({ nodes, sync }: { nodes: ChosenInPanes; sync: WindowSync }) {
  useSyncExternalStore(nodes.chosen.store.subscribe, () => nodes.chosen.store.state);
  // The Node Editor's window joins the others while this pane shows, and leaves once it is turned off.
  useEffect(() => sync.start(), [sync]);
  const { edited } = nodes.chosen;
  const caught = useEntriesCaught();
  // The pane the sync toggle sits in, which it marks the parent while the hub lists this window the parent.
  const pane = usePaneParent();
  return (
    <section className="node-editor-pane" data-testid="node-editor" aria-label="Node Editor">
      <PaneSync>
        <WindowSyncBar sync={sync} pane={pane} />
      </PaneSync>
      {edited?.node ? (
        <>
          <NodeEditorView node={edited.node} editing={{ views: NODE_EDITOR_NODE_VIEWS, api: nodes.chosen.api, sending: nodes.chosen.editorSending, changed: (nodeId, node) => nodes.chosen.nodeChanged(nodeId, node), caught, failed: (failure, context) => failures.failWith(failure, context) }} />
          <PanelSavingView saving={nodes.chosen.editorSending.saving} pane="Node Editor" />
        </>
      ) : (
        <p className="node-editor-note" role="status">{edited ? `Reading ${edited.name || 'the node'} to edit…` : CHOOSE_ONE}</p>
      )}
    </section>
  );
}
