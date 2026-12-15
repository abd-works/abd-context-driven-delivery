import { chatOfPage } from '@cdd/cdd-shared';

import { GraphClient } from './GraphClient';
import { pageApi } from '../../page-api';
import { GraphFailures } from './graph-failures';
import { WindowSync } from '../../shared/sync/window-sync';

// The page's one way to its server, and the one place its failures go: to a toast and to the chat that opened it.
export const api = pageApi;
export const failures = new GraphFailures(api, chatOfPage());
// The explorer's graph, the one the cdd server holds for the page's project.
export const graphs = new GraphClient(api);
// The Knowledge Graph app as one of the project's windows: it says the node a person chose and the filter they set, and
// follows the selection and filter of the window that drives it.
export const sync = new WindowSync(api, 'knowledge-graph', 'Knowledge Graph', (reason) => failures.fail(reason, 'Keeping the Knowledge Graph app in step with the other windows'));
