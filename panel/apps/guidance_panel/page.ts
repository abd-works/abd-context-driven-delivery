import { GuidancePanel } from './guidance-panel';
import { failures } from './shared/page-failures';
import { pageApi } from './page-api';
import { PageLink } from './page-link';

export { failures };
// The page's one guidance panel, over the one way the page reaches its server.
export const panel = new GuidancePanel(pageApi, new PageLink(window.location.search), (failure, context) => failures.fail(failure, context));
