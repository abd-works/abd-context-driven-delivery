import { ANCHOR_QUERY, FILE_QUERY, LINE_QUERY, PANES_QUERY, SESSION_QUERY } from './shared/files/files-paths';

// What the page's address asks it to open, as the chat bar, the board or a diagram's link wrote it: the session, the panes
// to show, and a file to open in them. The session and the panes are asked for once: the person may open another session
// or turn a pane off after it. The page keeps the session it has open in its address (kept), its own and no other page's,
// so a reload opens it again.
export class PageLink {
  readonly session: string;
  // The panes to turn on, by kind.
  readonly panes: string[];

  constructor(search: string) {
    const query = new URLSearchParams(search);
    this.session = query.get(SESSION_QUERY) ?? '';
    this.panes = (query.get(PANES_QUERY) ?? '').split(',').filter(Boolean);
  }

  // The panes were turned on, so the address asks for them no more.
  opened(): void {
    this.forget([PANES_QUERY]);
  }

  // The page has the session called name open, which a reload opens again.
  kept(name: string): void {
    const address = new URL(window.location.href);
    address.searchParams.set(SESSION_QUERY, name);
    window.history.replaceState(null, '', address);
  }

  // The person opened another session, which the file the address names is no file of.
  left(): void {
    this.forget([FILE_QUERY, LINE_QUERY, ANCHOR_QUERY]);
  }

  private forget(names: string[]): void {
    const address = new URL(window.location.href);
    for (const name of names) address.searchParams.delete(name);
    window.history.replaceState(null, '', address);
  }
}
