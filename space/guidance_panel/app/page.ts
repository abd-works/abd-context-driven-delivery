import { GuidancePanel } from './guidance-panel';
import { failures } from './knowledge-graph/graph/graph-page';
import { pageApi } from './page-api';

export { failures };
// The page's one guidance panel, over the one way the page reaches its server.
export const panel = new GuidancePanel(pageApi, (failure, context) => failures.fail(failure, context));
