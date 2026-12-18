import { pageApi } from '@guidance-panel/page-api';
import { failures } from '@guidance-panel/shared/page-failures';
import { WindowSync } from '@guidance-panel/shared/sync/window-sync';

// The page's one way to its server.
export const api = pageApi;
// The Knowledge Graph app as one of the project's windows: it says the node a person chose, and
// follows the selection of the window that drives it.
export const sync = new WindowSync(api, 'knowledge-graph', 'Knowledge Graph', (reason) => failures.fail(reason, 'Keeping the Knowledge Graph app in step with the other windows'));
