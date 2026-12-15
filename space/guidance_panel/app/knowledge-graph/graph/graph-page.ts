import { chatOfPage } from '@cdd/cdd-shared';
import { GraphClientGenerated } from '@cdd/harness/graph/graph';

import { pageApi } from '../../page-api';
import { GraphFailures } from './graph-failures';

// The page's one way to its server, and the one place its failures go: to a toast and to the chat that opened it.
export const api = pageApi;
export const failures = new GraphFailures(api, chatOfPage());
// The explorer's graph, the one the cdd server holds for the page's project.
export const graphs = new GraphClientGenerated(api);
