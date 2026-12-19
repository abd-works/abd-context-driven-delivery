import { PageFailureList } from '@cdd/cdd-page-failures';
import { chatOfPage, type CddApi } from '@cdd/cdd-shared';

import { pageApi } from '../page-api';

// The guidance page's failure list, which its error icon opens, told through api and naming chat as the chat that
// opened the page.
export function guidanceFailures(api: CddApi, chat: string): PageFailureList {
  return new PageFailureList({ api, openedFrom: chat });
}

// The one place the page's failures go, whichever pane met them: to the failure list and to the chat that opened the page.
export const failures = guidanceFailures(pageApi, chatOfPage());
