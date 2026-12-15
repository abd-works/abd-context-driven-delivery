import { cleanup, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import type { GuidanceSelectionData, SessionData } from '@cdd/space/session/session';
import type { PaneData } from '@cdd/harness/panes/pane';

// The Knowledge Graph's own page is proven in knowledge-graph-pane.test.tsx; here it says what the page gives it, and
// stops drawing once told to.
const graph = vi.hoisted(() => ({ fails: false, made: 0 }));
vi.mock('./knowledge-graph/KnowledgeGraphPane', async () => {
  const { useState } = await import('react');
  return {
    KnowledgeGraphPane: ({ practicesOn }: { practicesOn: string | null }) => {
      const [made] = useState(() => (graph.made += 1));
      if (graph.fails) throw new Error('the tree has no root');
      const project = new URL(window.location.href).searchParams.get('project');
      return <p data-testid="graph">{`${project} with ${practicesOn} made ${made}`}</p>;
    },
  };
});

const REPOSITORY = 'C:/dev/abd-cdd';
const WORKTREE = 'C:/dev/abd-c-graph-fixes';
const PANES: [string, string][] = [['kanban', 'CDD Kanban'], ['story-ui', 'Story UI'], ['knowledge-graph', 'Knowledge Graph'], ['file-explorer', 'File Explorer'], ['content-viewer', 'Content Viewer'], ['story-explorer', 'Story Explorer']];
const PRACTICES: [string, string][] = [['stories', 'Stories'], ['clean_engineering', 'Clean Eng'], ['ux', 'UX'], ['ddd', 'DDD'], ['bdd', 'BDD']];

const session = (name: string, root: string) => ({ name, session_file: name, root, repo_name: 'abd-cdd' }) as SessionData;
const selection = (version: number, on: string[]): GuidanceSelectionData => ({
  version,
  is_stage_chosen: true,
  stages: ['Discovery', 'Specification', 'Implementation', 'Hardening'].map((title) => ({ name: title.toLowerCase(), title, is_selected: title === 'Specification' })),
  covered_stages: [],
  practices: PRACTICES.map(([key, short_name]) => ({ key, short_name, colour: '#888', is_selected: on.includes(key) })),
  formats: [],
  fidelities: [],
  commands: {},
});

// The server as the page meets it: abd-cdd with main in the repository and graph-fixes in a checkout of its own.
class GuidancePageServer {
  sessions: Record<string, SessionData> = { main: session('main', REPOSITORY), 'graph-fixes': session('graph-fixes', WORKTREE) };
  selections: Record<string, GuidanceSelectionData> = { main: selection(1, ['stories', 'ux']), 'graph-fixes': selection(41, ['stories', 'clean_engineering']) };
  panes: PaneData[] = PANES.map(([kind, title]) => ({ kind, title, is_in_app: kind === 'knowledge-graph', is_on: kind === 'knowledge-graph' }));
  // The checkout each call named, beside its path.
  readonly calls: { path: string; project: string | null }[] = [];
  // What a test holds back until it lets it answer, by path, and what it makes fail.
  readonly held = new Map<string, Promise<void>>();
  readonly failing = new Map<string, string>();

  readonly fetch = async (url: string, init?: RequestInit): Promise<Response> => {
    const path = url.replace('/api', '');
    const project = new Headers(init?.headers).get('X-CDD-Project');
    this.calls.push({ path, project });
    await this.held.get(path);
    const failure = this.failing.get(path);
    if (failure) return Response.json({ error: failure }, { status: 500 });
    return Response.json(await this.answer(path, JSON.parse(String(init?.body ?? '{}')), project));
  };

  private async answer(path: string, body: Record<string, unknown>, project: string | null): Promise<unknown> {
    const names = Object.keys(this.sessions);
    if (path === '/sessions/show') return { names, open_session: Object.values(this.sessions).find(({ root }) => root === project) };
    if (path === '/sessions/open') return { names, open_session: this.sessions[String(body.name)] };
    if (path === '/pane-layout/show') return { panes: this.panes };
    const pane = /^\/pane\/(.+)\/turn-on$/.exec(path);
    if (pane) return this.panes.find(({ kind }) => kind === pane[1]) && { ...this.panes.find(({ kind }) => kind === pane[1]), is_on: body.is_on };
    const name = /^\/session\/(.+)\/(.+)$/.exec(path);
    if (name?.[2] === 'guidance-selection') return this.selections[name[1]];
    if (name?.[2] === 'toggle-guidance') return { ...selection(99, ['stories', 'clean_engineering', 'ux']) };
    // The waiting read of the selection answers only once something changes it, which no test here does.
    if (name?.[2] === 'guidance-selection-after') return new Promise(() => undefined);
    return {};
  }
}

let server: GuidancePageServer;

// The page as a person opens it on graph-fixes' checkout. Its panel is the module's own, so each test loads it anew.
async function openPage() {
  vi.resetModules();
  const { GuidancePage } = await import('./guidance-page');
  render(<GuidancePage />);
}
const panel = () => screen.getByRole('banner', { name: 'Guidance panel' });
const pressed = (group: string) => within(screen.getByRole('group', { name: group })).getAllByRole('button').filter((button) => button.getAttribute('aria-pressed') === 'true').map((button) => button.textContent);
const paneSwitch = (title: string) => within(screen.getByRole('group', { name: 'Panes' })).getByRole<HTMLButtonElement>('button', { name: title });

beforeEach(() => {
  server = new GuidancePageServer();
  graph.fails = false;
  graph.made = 0;
  window.history.replaceState(null, '', `/?project=${WORKTREE}`);
  vi.stubGlobal('fetch', server.fetch);
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe('the guidance page opened on the session graph-fixes', () => {
  it('should draw the guidance panel above the panes', async () => {
    await openPage();
    await screen.findByTestId('graph');
    expect(panel().compareDocumentPosition(screen.getByRole('main')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('should say it reads the open session until the server answers it', async () => {
    server.held.set('/sessions/show', new Promise(() => undefined));
    await openPage();
    expect(panel().textContent).toContain('Reading the open session…');
  });

  it('should name the repository, not the checkout the session works in', async () => {
    await openPage();
    expect((await screen.findByText('abd-cdd')).title).toBe(WORKTREE);
  });

  it('should offer every session with the open one chosen', async () => {
    await openPage();
    const picker = await screen.findByRole<HTMLSelectElement>('combobox', { name: 'Session' });
    expect([picker.value, Array.from(picker.options).map((option) => option.value)]).toEqual(['graph-fixes', ['main', 'graph-fixes']]);
  });

  it('should show the stage and the practices the session saved', async () => {
    await openPage();
    await screen.findByRole('group', { name: 'Stages' });
    expect([pressed('Stages'), pressed('Practices')]).toEqual([['▤Specification'], ['Stories', 'Clean Eng']]);
  });

  it('should turn a practice on in the session', async () => {
    await openPage();
    await userEvent.click(await screen.findByRole('button', { name: 'UX' }));
    await waitFor(() => expect(pressed('Practices')).toEqual(['Stories', 'Clean Eng', 'UX']));
  });

  it('should give the Knowledge Graph the practices on', async () => {
    await openPage();
    await waitFor(() => expect(screen.getByTestId('graph').textContent).toContain('with stories,clean_engineering'));
  });

  it('should keep one Knowledge Graph while the practices arrive and change', async () => {
    await openPage();
    await userEvent.click(await screen.findByRole('button', { name: 'UX' }));
    await waitFor(() => expect(screen.getByTestId('graph').textContent).toBe(`${WORKTREE} with stories,clean_engineering,ux made 1`));
  });

  it('should dim the switch of a pane the application does not have yet, saying so', async () => {
    await openPage();
    await screen.findByTestId('graph');
    expect([paneSwitch('CDD Kanban').disabled, paneSwitch('CDD Kanban').title]).toEqual([true, 'CDD Kanban: not in this application yet']);
  });
});

describe('the guidance page with its one pane turned off', () => {
  it('should keep the panel and say every pane is off', async () => {
    await openPage();
    await userEvent.click(await screen.findByRole('button', { name: 'Turn off Knowledge Graph' }));
    await screen.findByText('Every pane is off. Turn one on in the guidance panel above.');
    expect([within(panel()).getByText('abd-cdd').textContent, pressed('Panes')]).toEqual(['abd-cdd', []]);
  });

  it('should show the pane again from its switch in the panel', async () => {
    server.panes = server.panes.map((pane) => ({ ...pane, is_on: false }));
    await openPage();
    await screen.findByText(/Every pane is off/);
    await userEvent.click(paneSwitch('Knowledge Graph'));
    expect(await screen.findByTestId('graph')).toBeTruthy();
  });
});

describe('the guidance page switched to the main session', () => {
  async function switchToMain() {
    await openPage();
    await waitFor(() => expect(screen.getByTestId('graph').textContent).toContain('with stories'));
    await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Session' }), 'main');
  }

  it('should say it opens the session, and draw no pane of the one before, until it answers', async () => {
    server.held.set('/sessions/open', new Promise(() => undefined));
    await switchToMain();
    expect([within(panel()).getByRole('status').textContent, screen.queryByTestId('graph')]).toEqual(['Opening main…', null]);
  });

  it('should make the Knowledge Graph anew on the checkout main works in', async () => {
    await switchToMain();
    await waitFor(() => expect(screen.getByTestId('graph').textContent).toBe(`${REPOSITORY} with stories,ux made 2`));
  });

  it('should show the practices main saved', async () => {
    await switchToMain();
    await waitFor(() => expect(pressed('Practices')).toEqual(['Stories', 'UX']));
  });

  it('should name main\'s checkout in every later call', async () => {
    await switchToMain();
    await waitFor(() => expect(server.calls.find(({ path }) => path === '/session/main/guidance-selection')?.project).toBe(REPOSITORY));
  });

  it('should keep graph-fixes open and say why when the session does not open', async () => {
    server.failing.set('/sessions/open', 'no session called main');
    await switchToMain();
    expect((await within(panel()).findByRole('alert')).textContent).toBe('Opening the session main failed: no session called main');
    expect(screen.getByTestId('graph').textContent).toContain(WORKTREE);
  });
});

describe('the guidance page whose Knowledge Graph stops drawing', () => {
  beforeEach(() => {
    // React writes the error it caught to the console, which would read as a failure of this test.
    vi.spyOn(console, 'error').mockImplementation(() => undefined);
    graph.fails = true;
  });
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('should say so in the pane\'s own place and keep the panel', async () => {
    await openPage();
    const pane = await screen.findByRole('region', { name: 'Knowledge Graph' });
    await within(pane).findByText('The Knowledge Graph pane stopped rendering.');
    expect([within(pane).getByText('the tree has no root').tagName, within(panel()).getByText('abd-cdd').textContent]).toEqual(['PRE', 'abd-cdd']);
  });
});
