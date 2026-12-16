import { useEffect, useSyncExternalStore } from 'react';
import type { ChosenNodes } from '../shared/files/chosen-nodes';
import type { WindowSync } from '../shared/sync/window-sync';
import { WindowSyncBar } from '../shared/sync/WindowSyncBar';
import { PaneActions } from '@panes-app/pane-actions';
import { api } from '../knowledge-graph/graph/graph-page';
import { NODE_VIEWS } from '../knowledge-graph/graph/practice-node-views';
import { NodeEditorView } from './node-editor-view';
import type { EditSending } from '../shared/graph/drawn-edits';
import './node-editor.css';

const CHOOSE_ONE = 'Choose a node in any pane, or press Edit on one, to edit it here.';

// The Node Editor pane: the node chosen last in any pane of the page (ChosenNodes.edited), as its practice edits it.
// With none chosen it says to choose one; while the graph reads a node another window named, it says so. Each edit
// has every tree read its nodes again (ChosenNodes.changedByEdit).
export function NodeEditorPane({ nodes, sync }: { nodes: ChosenNodes; sync: WindowSync }) {
  useSyncExternalStore(nodes.store.subscribe, () => nodes.store.state);
  // The Node Editor's window joins the others while this pane shows, and leaves once it is turned off.
  useEffect(() => sync.start(), [sync]);
  const { edited } = nodes;
  return (
    <section className="node-editor-pane" data-testid="node-editor" aria-label="Node Editor">
      <PaneActions>
        <WindowSyncBar sync={sync} />
      </PaneActions>
      {edited?.node ? (
        <NodeEditorView node={edited.node} editing={{ views: NODE_VIEWS, api, sending: sentThenReadAgain(nodes) }} />
      ) : (
        <p className="node-editor-note" role="status">{edited ? `Reading ${edited.name || 'the node'} to edit…` : CHOOSE_ONE}</p>
      )}
    </section>
  );
}

// How the Node Editor sends an edit: it shows no tree to draw it on, so once the edit answers every tree reads its
// nodes again, and each draws it as the graph holds it.
function sentThenReadAgain(nodes: ChosenNodes): EditSending {
  return {
    async sent(_drawing, send) {
      const answer = await send();
      await nodes.changedByEdit();
      return answer;
    },
  };
}
