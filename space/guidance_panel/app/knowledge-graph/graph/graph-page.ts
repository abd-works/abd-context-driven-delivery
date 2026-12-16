import { chatOfPage } from '@cdd/cdd-shared';

import { pageApi } from '../../page-api';
import { GraphFailures } from './graph-failures';
import { WindowSync } from '../../shared/sync/window-sync';

// The page's one way to its server, and the one place its failures go: to a toast and to the chat that opened it.
export const api = pageApi;
export const failures = new GraphFailures(api, chatOfPage());
// The Knowledge Graph app as one of the project's windows: it says the node a person chose, and
// follows the selection of the window that drives it.
export const sync = new WindowSync(api, 'knowledge-graph', 'Knowledge Graph', (reason) => failures.fail(reason, 'Keeping the Knowledge Graph app in step with the other windows'));
