import { ANCHOR_QUERY, FILE_QUERY, LINE_QUERY, PANES_QUERY, SESSION_QUERY } from './shared/files/files-paths';

// What the page's address asks it to open, as the chat bar, the board or a diagram's link wrote it: the session, the panes
// to show, and a file to open in them. The session and the panes are asked for once: the person may open another session
// or turn a pane off after it, and a reload keeps what they left.
export class PageLink {
  readonly session: string;
  // The panes to turn on, by kind.
  readonly panes: string[];

  constructor(search: string) {
    const query = new URLSearchParams(search);
    this.session = query.get(SESSION_QUERY) ?? '';
    this.panes = (query.get(PANES_QUERY) ?? '').split(',').filter(Boolean);
  }

  // The session and the panes were opened, so the address asks for them no more.
  opened(): void {
    this.forget([SESSION_QUERY, PANES_QUERY]);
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
