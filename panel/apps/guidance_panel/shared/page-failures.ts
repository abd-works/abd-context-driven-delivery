import { PageFailureList } from '@cdd/cdd-page-failures';
import { chatOfPage, type CddApi } from '@cdd/cdd-shared';

import { pageApi } from '../page-api';
import { MOST_FAILURES_SHOWN, MOST_REPEATS_COUNTED, metNext } from './files/failure-fixes';

// The guidance page's failure list, which its error icon opens, told through api and naming chat as the chat that
// opened the page; it keeps as many failures, and counts each as often, as the Files pane's list beside it.
export function guidanceFailures(api: CddApi, chat: string): PageFailureList {
  return new PageFailureList({ api, openedFrom: chat, metNext, mostShown: MOST_FAILURES_SHOWN, mostRepeatsCounted: MOST_REPEATS_COUNTED });
}

// The one place the page's failures go, whichever pane met them: to the failure list and to the chat that opened the page.
export const failures = guidanceFailures(pageApi, chatOfPage());
