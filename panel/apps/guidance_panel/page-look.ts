import { PageLook } from './shared/page-look';
import { failures } from './shared/page-failures';

// The look of the guidance page, one for the panel and every pane.
export const look = new PageLook('kg-theme', 'light', (failure) => failures.fail(failure, "The guidance page's look"));
