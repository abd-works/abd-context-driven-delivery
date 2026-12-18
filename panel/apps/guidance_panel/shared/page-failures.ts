import { chatOfPage } from '@cdd/cdd-shared';

import { pageApi } from '../page-api';
import { GraphFailures } from './graph-failures';

// The one place the page's failures go, whichever pane met them: to a toast and to the chat that opened the page.
export const failures = new GraphFailures(pageApi, chatOfPage());
