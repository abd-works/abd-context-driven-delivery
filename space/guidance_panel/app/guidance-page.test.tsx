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
    KnowledgeGraphPane: ({ practicesOn, nodeFilter }: { practicesOn: string | null; nodeFilter: string | null }) => {
      const [made] = useState(() => (graph.made += 1));
      if (graph.fails) throw new Error('the tree has no root');
      const project = new URL(window.location.href).searchParams.get('project');
      return <p data-testid="graph" data-filter={nodeFilter ?? undefined}>{`${project} with ${practicesOn} made ${made}`}</p>;
    },
  };
});

const REPOSITORY = 'C:/dev/abd-cdd';
const WORKTREE = 'C:/dev/abd-c-graph-fixes';
const PANES: [string, string][] = [['kanban', 'CDD Kanban'], ['story-ui', 'Story UI'], ['knowledge-graph', 'Knowledge Graph'], ['file-explorer', 'File Explorer'], ['content-viewer', 'Content Viewer'], ['story-explorer', 'Story Explorer']];
// The panes whose UI is in this application.
const IN_APP = ['knowledge-graph', 'file-explorer', 'content-viewer'];
const PRACTICES: [string, string][] = [['stories', 'Stories'], ['clean_engineering', 'Clean Eng'], ['ux', 'UX'], ['ddd', 'DDD'], ['bdd', 'BDD']];

const session = (name: string, root: string) => ({ name, session_file: name, root, repo_name: 'abd-cdd' }) as SessionData;
// The fidelities of each practice, each with its stage; those of the practices it leaves out are empty.
const FIDELITIES: Record<string, [string, string][]> = { stories: [['Story map', 'discovery'], ['Scenarios', 'specification']], ddd: [['Bounded context', 'discovery']] };
const selection = (version: number, on: string[], selected: string[] = [], stages: string[] = ['Specification']): GuidanceSelectionData => ({
  version,
  is_stage_chosen: true,
  stages: ['Discovery', 'Specification', 'Implementation', 'Hardening'].map((title) => ({ name: title.toLowerCase(), title, is_selected: stages.includes(title) })),
  covered_stages: stages,
  practices: PRACTICES.map(([key, short_name]) => ({
    key,
    short_name,
    colour: '#888',
    is_selected: on.includes(key),
    fidelity_outputs: (FIDELITIES[key] ?? []).map(([title, stage]) => ({ session_file: '.sessions/graph-fixes/session.json', practice_name: key, name: title.toLowerCase().replace(' ', '_'), title, stage, is_selected: selected.includes(title), offered_formats: [], chosen_formats: [] })),
  })),
  formats: [],
  fidelities: [],
  node_filter: { types: ['Epic', 'Story'] },
  commands: {},
});

// The files under each session's workpath, and what one of them says.
const listed = (path: string) => ({ path, exists: true, is_changed: false, link: '', format: 'markdown', fidelities: [], is_listed: true, is_session_work: true, hidden_by_formats: [] });
const FILES: Record<string, ReturnType<typeof listed>[]> = { main: [listed('docs/shipping.md')], 'graph-fixes': [listed('docs/cart.md'), listed('docs/order.md')] };
const opened = (path: string) => ({ path, text: `# What ${path} says\n`, language: 'markdown', rendered_form: 'markdown', comments: [], folds: [], violations: [], changes: [], callouts: [] });

// The server as the page meets it: abd-cdd with main in the repository and graph-fixes in a checkout of its own.
class GuidancePageServer {
  sessions: Record<string, SessionData> = { main: session('main', REPOSITORY), 'graph-fixes': session('graph-fixes', WORKTREE) };
  selections: Record<string, GuidanceSelectionData> = { main: selection(1, ['stories', 'ux']), 'graph-fixes': selection(41, ['stories', 'clean_engineering']) };
  panes: PaneData[] = PANES.map(([kind, title]) => ({ kind, title, is_in_app: IN_APP.includes(kind), is_on: IN_APP.includes(kind), is_parent: false }));
  // The checkout each call named, beside its path.
  readonly calls: { path: string; project: string | null }[] = [];
  readonly selects: { path: string; isSelected: unknown }[] = [];
  // What a test holds back until it lets it answer, by path, and what it makes fail.
  readonly held = new Map<string, Promise<void>>();
  readonly failing = new Map<string, string>();
  // The selection a fidelity's press leaves, which the waiting read of it then answers.
  afterSelect: GuidanceSelectionData | null = null;
  private tellSelection: (changed: GuidanceSelectionData) => void = () => undefined;

  readonly fetch = async (url: string, init?: RequestInit): Promise<Response> => {
    const path = url.replace('/api', '');
    const project = new Headers(init?.headers).get('X-CDD-Project');
    this.calls.push({ path, project });
    await this.held.get(path);
    const failure = this.failing.get(path);
    if (failure) return Response.json({ error: failure }, { status: 500 });
    return Response.json(await this.answer(path, JSON.parse(String(init?.body ?? '{}')), project));
  };

    if (/^\/ticket\/.+\/(overlay-choices|choose-overlays)$/.test(path)) return ['cdd_architecture', 'lern_domain_driven'].map((pattern) => ({ pattern, icon: '', is_chosen: ((body.overlays as string[]) ?? ['cdd_architecture']).includes(pattern) }));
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
    // The waiting read of the selection answers only once a fidelity's press changes it.
    if (name?.[2] === 'guidance-selection-after') return new Promise<GuidanceSelectionData>((resolve) => (this.tellSelection = resolve));
    if (path.startsWith('/fidelity-session-output/')) {
      this.selects.push({ path: decodeURIComponent(path), isSelected: body.is_selected });
      if (this.afterSelect) this.tellSelection(this.afterSelect);
      return {};
    }
    if (path.startsWith('/windows/')) return path.endsWith('/since') ? [] : { is_on: true, parent: '', version: 1, windows: [] };
    if (name?.[2] === 'show') return this.sessions[name[1]];
    if (name?.[2] === 'all-files') return FILES[name[1]];
    if (name?.[2] === 'file') return opened(String(body.path));
    if (name?.[2] === 'graph-members') return [];
    const ticket = /^\/ticket\/(.+)\/files-under-workpath$/.exec(path);
    if (ticket) return FILES[ticket[1]];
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

  it('should give the Knowledge Graph what the chosen stages and fidelities show', async () => {
    await openPage();
    await waitFor(() => expect(screen.getByTestId('graph').dataset.filter).toBe('{"types":["Epic","Story"]}'));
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

describe('the fidelities in the guidance panel, at the Specification stage with Stories on', () => {
  const ON = ['stories'];
  const offered = () => within(screen.getByRole('group', { name: 'Fidelities' })).getAllByRole('button').map((button) => button.textContent);
  beforeEach(() => {
    server.selections['graph-fixes'] = selection(41, ON);
  });

  it('should show those of the practice on alone, none selected', async () => {
    await openPage();
    await screen.findByRole('group', { name: 'Fidelities' });
    expect([offered(), pressed('Fidelities')]).toEqual([['Story map', 'Scenarios'], []]);
  });

  it('should write them on one line in stage order, each naming its stage only as it is pointed at', async () => {
    server.selections['graph-fixes'] = selection(41, ['stories', 'ddd']);
    await openPage();
    const fidelities = await screen.findByRole('group', { name: 'Fidelities' });
    expect([offered(), fidelities.textContent]).toEqual([['Story map', 'Bounded context', 'Scenarios'], 'FidelitiesStory mapBounded contextScenarios']);
    expect(within(fidelities).getByRole('button', { name: 'Stories Scenarios' }).title).toContain('Specification');
  });

  it('should select one in its session, and show it selected', async () => {
    server.afterSelect = selection(42, ON, ['Scenarios']);
    await openPage();
    await userEvent.click(await screen.findByRole('button', { name: 'Stories Scenarios' }));
    await waitFor(() => expect(pressed('Fidelities')).toEqual(['Scenarios']));
    expect(server.selects).toEqual([{ path: '/fidelity-session-output/.sessions/graph-fixes/session.json/stories/scenarios/select', isSelected: true }]);
  });

  it('should take a selected one out', async () => {
    server.selections['graph-fixes'] = selection(41, ON, ['Scenarios']);
    server.afterSelect = selection(42, ON);
    await openPage();
    await userEvent.click(await screen.findByRole('button', { name: 'Stories Scenarios' }));
    await waitFor(() => expect(pressed('Fidelities')).toEqual([]));
    expect(server.selects.map(({ isSelected }) => isSelected)).toEqual([false]);
  });

  it('should offer one of a stage not chosen, saying its stage is selected with it', async () => {
    server.afterSelect = selection(42, ON, ['Story map'], ['Discovery', 'Specification']);
    await openPage();
    const storyMap = await screen.findByRole('button', { name: 'Stories Story map' });
    expect(storyMap.title).toBe('Stories Story map, Discovery: press to select it and its stage');
    await userEvent.click(storyMap);
    await waitFor(() => expect([pressed('Stages'), pressed('Fidelities')]).toEqual([['⌕Discovery', '▤Specification'], ['Story map']]));
  });

  it('should say why when one is not selected', async () => {
    server.failing.set('/fidelity-session-output/.sessions%2Fgraph-fixes%2Fsession.json/stories/scenarios/select', 'session.json cannot be written');
    await openPage();
    await userEvent.click(await screen.findByRole('button', { name: 'Stories Scenarios' }));
    expect((await within(panel()).findByRole('alert')).textContent).toBe('Selecting the fidelity Scenarios failed: session.json cannot be written');
  });
});

describe('the guidance page with the File Explorer and the Content Viewer on', () => {
  const explorer = () => screen.getByRole('region', { name: 'File Explorer' });
  const viewer = () => screen.getByRole('region', { name: 'Content Viewer' });
  const asked = (ending: string) => server.calls.filter(({ path }) => path.endsWith(ending));
  const press = async (path: string) => userEvent.click(await within(explorer()).findByTitle(path));

  async function openAsList() {
    await openPage();
    await screen.findByTestId('graph');
    await userEvent.click(await within(explorer()).findByRole('button', { name: 'List' }));
  }

  it("should list the session's files in the File Explorer and open none", async () => {
    await openAsList();
    await within(explorer()).findByTitle('docs/cart.md');
    expect([within(explorer()).queryByTitle('docs/order.md') !== null, within(viewer()).getByText('Choose a file.').textContent, asked('/file')]).toEqual([true, 'Choose a file.', []]);
  });

  describe('by a link naming main, the two panes and a file', () => {
    beforeEach(() => {
      for (const pane of server.panes) pane.is_on = pane.kind === 'knowledge-graph';
      window.history.replaceState(null, '', `/?project=${WORKTREE}&session=main&panes=file-explorer,content-viewer&file=docs/shipping.md`);
    });

    it('should turn both panes on and open the file in the Content Viewer', async () => {
      await openPage();
      expect(await within(await screen.findByRole('region', { name: 'Content Viewer' })).findByRole('heading', { name: 'What docs/shipping.md says' })).toBeTruthy();
      expect([paneSwitch('File Explorer'), paneSwitch('Content Viewer'), paneSwitch('Knowledge Graph')].map((pane) => pane.getAttribute('aria-pressed'))).toEqual(['true', 'true', 'true']);
    });

    it('should open main, though the checkout has another session open', async () => {
      await openPage();
      expect((await screen.findByRole<HTMLSelectElement>('combobox', { name: 'Session' })).value).toBe('main');
    });

    it('should ask for the session and the panes once, so a reload keeps what the person left', async () => {
      await openPage();
      await within(await screen.findByRole('region', { name: 'Content Viewer' })).findByRole('heading', { name: 'What docs/shipping.md says' });
      const address = new URLSearchParams(window.location.search);
      expect([address.get('project'), address.get('session'), address.get('panes')]).toEqual([REPOSITORY, null, null]);
    });

    it('should forget the file once the person opens another session', async () => {
      await openPage();
      await userEvent.selectOptions(await screen.findByRole('combobox', { name: 'Session' }), 'graph-fixes');
      expect(new URLSearchParams(window.location.search).get('file')).toBeNull();
    });
  });

  it('should open the session of the checkout when the one its link names is not there, saying so', async () => {
    server.failing.set('/sessions/open', 'no session is called gone');
    window.history.replaceState(null, '', `/?project=${WORKTREE}&session=gone`);
    await openPage();
    expect((await screen.findByRole<HTMLSelectElement>('combobox', { name: 'Session' })).value).toBe('graph-fixes');
    expect(panel().textContent).toContain('no session is called gone');
  });

  it('should list every file while the files of the selection are still being worked out', async () => {
    server.held.set('/ticket/graph-fixes/files-under-workpath', new Promise(() => undefined));
    await openAsList();
    await userEvent.click(within(explorer()).getByRole('button', { name: 'All files' }));
    expect(await within(explorer()).findByTitle('docs/cart.md')).toBeTruthy();
  });

  it('should open a file pressed in the File Explorer in the Content Viewer', async () => {
    await openAsList();
    await press('docs/cart.md');
    expect(await within(viewer()).findByRole('heading', { name: 'What docs/cart.md says' })).toBeTruthy();
    expect(within(explorer()).queryByRole('heading', { name: 'What docs/cart.md says' })).toBeNull();
  });

  it('should open a file pressed while the Content Viewer is off once it is turned on', async () => {
    await openAsList();
    await userEvent.click(paneSwitch('Content Viewer'));
    await press('docs/order.md');
    expect(asked('/file')).toEqual([]);
    await userEvent.click(paneSwitch('Content Viewer'));
    expect(await within(viewer()).findByRole('heading', { name: 'What docs/order.md says' })).toBeTruthy();
  });

  it('should list the files again for a practice turned on in the panel', async () => {
    await openAsList();
    await within(explorer()).findByTitle('docs/cart.md');
    const before = asked('/files-under-workpath').length;
    await userEvent.click(await screen.findByRole('button', { name: 'UX' }));
    await waitFor(() => expect(asked('/files-under-workpath').length).toBeGreaterThan(before));
  });

  it('should wait for one change of the selection, not one for each pane', async () => {
    await openAsList();
    await within(explorer()).findByTitle('docs/cart.md');
    expect(asked('/guidance-selection-after').length).toBe(1);
  });

  it("should list main's files, and none of graph-fixes', once main is open", async () => {
    await openAsList();
    await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Session' }), 'main');
    await waitFor(() => expect(screen.queryByRole('region', { name: 'File Explorer' })).not.toBeNull());
    await userEvent.click(await within(explorer()).findByRole('button', { name: 'List' }));
    await within(explorer()).findByTitle('docs/shipping.md');
    expect(within(explorer()).queryByTitle('docs/cart.md')).toBeNull();
  });
});

describe('the guidance page with every pane turned off', () => {
  it('should keep the panel and say every pane is off', async () => {
    await openPage();
    for (const title of ['Knowledge Graph', 'File Explorer', 'Content Viewer']) await userEvent.click(await screen.findByRole('button', { name: `Turn off ${title}` }));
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
