import { cleanup, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import type { GuidanceSelectionData, SessionData } from '../../../space/session/web/generated/session';
import type { PaneData } from '../../../harness/panes/web/generated/pane';
import type { ChatData } from '../../../harness/chat/web/generated/chat';
import type { FixSendingData } from '../../../space/session/web/generated/fix-sending';
import { NO_CHAT_CONNECTED } from '@session-web/fix-sending-view';

// The Knowledge Graph's own page is proven in knowledge-graph-pane.test.tsx; here it says what the page gives it, and
// stops drawing once told to.
const graph = vi.hoisted(() => ({ fails: false, made: 0 }));
// One pane header context for every load of the page, so the Knowledge Graph's stand-in, made once, puts its actions
// in the header of the page each test loads anew.
vi.mock('@panes-web/pane-actions', async (original) => await original());
// Its header holds what the real pane puts there (knowledge-graph-pane.test.tsx): its window's toggle and Force reload.
vi.mock('../knowledge_graph/KnowledgeGraphPane', async () => {
  const { useEffect, useState } = await import('react');
  const { PaneActions, PaneSync, usePaneParent } = await import('@panes-web/pane-actions');
  const { WindowSyncBar } = await import('@cdd/harness/windows/window-sync-bar');
  const { SiteNav } = await import('../knowledge_graph/SiteNav');
  const { sync } = await import('../knowledge_graph/graph/graph-page');
  return {
    KnowledgeGraphPane: ({ practicesOn, nodeFilter, rulesCounted, rulesShownOf, paths }: { practicesOn: string | null; nodeFilter: string | null; rulesCounted?: string | null; rulesShownOf: (entry: unknown) => unknown[]; paths: string[] }) => {
      const [made] = useState(() => (graph.made += 1));
      useEffect(() => sync.start(), []);
      const pane = usePaneParent();
      if (graph.fails) throw new Error('the tree has no root');
      const project = new URL(window.location.href).searchParams.get('project');
      return (
        <>
          <PaneSync>
            <WindowSyncBar sync={sync} pane={pane} />
          </PaneSync>
          <PaneActions>
            <SiteNav canReload onReload={() => undefined} />
          </PaneActions>
          <p data-testid="graph" data-filter={nodeFilter ?? undefined} data-counted={rulesCounted ?? undefined} data-rules={String(rulesShownOf(STORY_WITH_RULE).length)} data-paths={paths.join(',')}>{`${project} with ${practicesOn} made ${made}`}</p>
        </>
      );
    },
  };
});

const REPOSITORY = 'C:/dev/abd-cdd';
const WORKTREE = 'C:/dev/abd-c-graph-fixes';
const PANES: [string, string][] = [['kanban', 'CDD Kanban'], ['story-ui', 'Story UI'], ['knowledge-graph', 'Knowledge Graph'], ['file-explorer', 'File Explorer'], ['content-viewer', 'Content Viewer'], ['node-editor', 'Node Editor'], ['story-explorer', 'Story Explorer']];
// The panes whose UI is in this application.
const IN_APP = ['knowledge-graph', 'file-explorer', 'content-viewer', 'node-editor'];
const PRACTICES: [string, string][] = [['stories', 'Stories'], ['clean_engineering', 'Clean Eng'], ['ux', 'UX'], ['ddd', 'DDD'], ['bdd', 'BDD']];

// A story the graph holds that breaks verb-noun-format, a rule of the Stories story map.
const STORY_WITH_RULE = { node: { node_id: 'pay', name: 'Pay', practice: 'stories' }, rules: [{ slug: 'verb-noun-format', status: 'violating', violations: [] }] };
// The collections of rules the panel offers for the selection: the Stories story map's and Clean Engineering code's.
const RULES = { 'stories/story_map': ['verb-noun-format', 'story-name-captures-system-mechanic'], 'clean_engineering/code': ['keep-operations-small-focused'] };
const rulesOf = (on: string[]) =>
  Object.entries(RULES).map(([key, slugs]) => ({ key, is_on: on.includes(key), violation_count: key === 'stories/story_map' ? 2 : 0, rules: slugs.map((slug) => ({ slug, body: `${slug} says`, is_on: on.includes(key) })) }));
const CHECKOUT_CHAT: ChatData = { id: 'checkout-chat', name: 'checkout', is_busy: false, folder: WORKTREE };
const BILLING_CHAT: ChatData = { id: 'billing-chat', name: 'billing', is_busy: true, folder: REPOSITORY };
const session = (name: string, root: string) => ({ name, session_file: name, root, repo_name: 'abd-cdd' }) as SessionData;
// A chip of the session's formats as a test seeds it: its name, the formats it uses, whether it is on, and whether every
// fidelity offering it draws from it (Formats.leading), with how far it has written.
type ChipSeed = { label: string; used: string[]; is_chosen: boolean; is_master?: boolean; behind?: number; failure?: string };
const formatsOf = (chips: ChipSeed[]): GuidanceSelectionData['formats'] => ({
  session_file: '',
  every: chips.map((chip) => ({ name: chip.label, fidelity: 'stories-scenarios', enabled: chip.is_chosen, used: chip.used, master: chip.is_master ?? false, behind: chip.behind ?? 0, failure: chip.failure ?? '' })),
  names: chips.map((chip) => chip.label),
  enabled: chips.filter((chip) => chip.is_chosen).map((chip) => chip.label),
  master: '',
  leading: chips.filter((chip) => chip.is_master).map((chip) => chip.label),
});

// The session's formats after a press: a chip turned on or off, made the master and on, or caught up and on.
const formatsPressed = (formats: GuidanceSelectionData['formats'], operation: string, name: string, isEnabled: boolean): GuidanceSelectionData['formats'] => {
  const on = [...new Set([...formats.enabled, name])];
  if (operation === 'make-master') return { ...formats, enabled: on, leading: [name] };
  if (operation === 'synch') return { ...formats, enabled: on, every: formats.every.map((format) => (format.name === name ? { ...format, enabled: true, behind: 0, failure: '' } : format)) };
  return { ...formats, enabled: isEnabled ? on : formats.enabled.filter((each) => each !== name) };
};

const selection = (version: number, on: string[], stages: string[] = ['Specification'], rulesOn: string[] = [], isCrossFile = false, areRulesCounted = true): GuidanceSelectionData => ({
  version,
  is_stage_chosen: true,
  stages: ['Discovery', 'Specification', 'Implementation', 'Hardening'].map((title) => ({ session_file: '', name: title.toLowerCase(), title, enabled: stages.includes(title) })),
  covered_stages: stages,
  practices: PRACTICES.map(([key, short_name]) => ({ name: key, session_file: '', short_name, colour: '#888', fidelity_slugs: [], enabled: on.includes(key), design_view: '' })),
  // Each practice's own count, as Practice.violation_count answers it: each violation of its rules once.
  violation_counts: Object.fromEntries(PRACTICES.map(([key]) => [key, key === 'stories' ? 2 : 0])),
  formats: { session_file: '', every: [], names: [], enabled: [], master: '', leading: [] },
  fidelities: [],
  files_shown: 'session',
  rules: rulesOf(rulesOn),
  is_cross_file: isCrossFile,
  shows_scenarios: true,
  are_rules_counted: areRulesCounted,
  change_count: 0,
  changes_mark: '',
  changes_at: 0,
  commands: {},
});

// The files under each session's workpath, and what one of them says.
const listed = (path: string) => ({ path, exists: true, is_changed: false, link: '', format: 'markdown', fidelities: [], is_listed: true, is_in_changes: true, hidden_by_formats: [] });
const FILES: Record<string, ReturnType<typeof listed>[]> = { main: [listed('docs/shipping.md')], 'graph-fixes': [listed('docs/cart.md'), listed('docs/order.md')] };
const opened = (path: string) => ({ path, text: `# What ${path} says\n`, language: 'markdown', rendered_form: 'markdown', comments: [], folds: [], violations: [], changes: [], callouts: [], steps: [], reaches: [], outline_fold_lines: [] });

// The server as the page meets it: abd-cdd with main in the repository and graph-fixes in a checkout of its own.
class GuidancePageServer {
  sessions: Record<string, SessionData> = { main: session('main', REPOSITORY), 'graph-fixes': session('graph-fixes', WORKTREE), loose: session('loose', REPOSITORY) };
  // The session a call naming no chat finds open in a checkout, by the checkout, as another chat or page may leave it;
  // else the first session working there.
  openInCheckout: Record<string, string> = {};
  selections: Record<string, GuidanceSelectionData> = { main: selection(1, ['stories', 'ux']), 'graph-fixes': selection(41, ['stories', 'clean_engineering']) };
  // What each session's selection narrows the graph to, which a press in the panel changes.
  graphFilters: Record<string, Record<string, string[]> | null> = { main: { types: ['Epic'] }, 'graph-fixes': { types: ['Epic', 'Story'] } };
  // What a press narrows the graph to, and how many violations of the Clean Engineering code's rules the selection
  // counts after it.
  filterAfterPress: Record<string, string[]> = { types: ['Epic', 'Story', 'Scenario'], written_in: ['story-map.md'] };
  codeCountAfterPress = 0;
  // Where every window's messages go, as FixSending keeps it beside the board: Send directly, the chats checking in, and
  // the one chosen, which the chat that opened a page becomes while none is chosen (open_from).
  sendsDirectly = false;
  chats: ChatData[] = [CHECKOUT_CHAT, BILLING_CHAT];
  chosenChat = '';
  // The pattern overlays the session has laid over its graph.
  patternsOn: string[] = ['cdd_architecture'];
  // The collections of rules turned on and Cross-file, as the session keeps them, and how many presses changed them.
  rulesOn: string[] = [];
  isCrossFile = false;
  areRulesCounted = true;
  presses = 0;
  // The page's waiting reads of a session's selection, each answered once the selection changes elsewhere.
  waitingReads: { session: string; answered: (selection: GuidanceSelectionData) => void }[] = [];
  panes: PaneData[] = PANES.map(([kind, title]) => ({ kind, title, is_in_app: IN_APP.includes(kind), is_on: IN_APP.includes(kind), is_parent: false, width: 0 }));
  // The checkout each call named, beside its path.
  readonly calls: { path: string; project: string | null; body: Record<string, unknown> }[] = [];
  // What a test holds back until it lets it answer, by path, and what it makes fail.
  // The project's windows hub (harness/windows): each pane's window with its sync, the first to join the parent, one
  // parent at most.
  windows: { window: string; kind: string; title: string; sync: string }[] = [];
  // The version of the windows themselves, raised when one joins or is synchronized anew, and the version each window
  // read them at, by joining: since tells a window that read them earlier they changed (WindowMessage.tells_windows_changed).
  windowsVersion = 0;
  private readonly windowsReadAt = new Map<string, number>();

  // The hub changed the windows by itself, as when it hands the parent on.
  windowsChanged(): void {
    this.windowsVersion += 1;
  }
  // The kind of the page's window the hub lists the parent once it joins; null, the first window to join, as the hub
  // makes it; an empty name, none of them, as while a window of another page drives.
  parentKind: string | null = null;
  readonly held = new Map<string, Promise<void>>();
  readonly failing = new Map<string, string>();

  readonly fetch = async (url: string, init?: RequestInit): Promise<Response> => {
    const path = url.replace('/api', '');
    const project = new Headers(init?.headers).get('X-CDD-Project');
    this.calls.push({ path, project, body: JSON.parse(String(init?.body ?? '{}')) });
    await this.held.get(path);
    const failure = this.failing.get(path);
    if (failure) return Response.json({ error: failure }, { status: 500 });
    return Response.json(await this.answer(path, JSON.parse(String(init?.body ?? '{}')), project));
  };

  private hub(path: string, body: Record<string, unknown>): unknown {
    // Each window's id as Windows.new_window_id makes it: its kind and digits no other window has.
    if (path === '/windows/new-window-id') return `${String(body.kind)}-${String(this.windows.length + 1).padStart(6, '0')}`;
    const window = String(body.window ?? '');
    const kept = this.windows.find((each) => each.window === window);
    if (path === '/windows/since-each') {
      const told = (asking: string) => {
        const readAt = this.windowsReadAt.get(asking);
        return readAt === undefined || readAt < this.windowsVersion ? [{ version: 0, window: '', kind: '', topic: 'windows', payload: '', tells_windows_changed: true }] : [];
      };
      return Object.fromEntries(Object.keys(body.versions as Record<string, number>).map((asking) => [asking, told(asking)]));
    }
    if (path === '/windows/join' && !kept) {
      this.windows.push({ window, kind: String(body.kind), title: String(body.title), sync: this.syncOnJoining(String(body.kind)) });
      this.windowsChanged();
    }
    if (path === '/windows/join') this.windowsReadAt.set(window, this.windowsVersion);
    if (path === '/windows/choose-sync' && kept) {
      if (body.sync === 'parent') for (const each of this.windows) if (each.sync === 'parent') each.sync = 'child';
      kept.sync = String(body.sync);
      this.windowsChanged();
    }
    // Each window with the sync a press turns it to (OpenWindow.next_sync): Parent, Child, Off and round again.
    const NEXT: Record<string, string> = { parent: 'child', child: 'off', off: 'parent' };
    return { version: 0, kinds: [], windows: this.windows.map((each) => ({ ...each, next_sync: NEXT[each.sync] })) };
  }

  private syncOnJoining(kind: string): string {
    if (this.parentKind !== null) return kind === this.parentKind ? 'parent' : 'child';
    return this.windows.some((each) => each.sync === 'parent') ? 'child' : 'parent';
  }

  private async answer(path: string, body: Record<string, unknown>, project: string | null): Promise<unknown> {
    const names = Object.keys(this.sessions);
    if (path === '/sessions/show') return { names, open_session: this.sessions[this.openInCheckout[project ?? '']] ?? Object.values(this.sessions).find(({ root }) => root === project) };
    if (path === '/sessions/open') return this.sessions[String(body.name)];
    // The session's pattern overlays (pattern-overlays.show), cdd_architecture on, and a press laying one on beside it
    // (pattern-overlay.apply).
    const overlays = /^\/pattern-overlays\/([^/]+)\/show$/.exec(path);
    if (overlays) return { session_file: overlays[1], every: ['cdd_architecture', 'lern_domain_driven'].map((name) => ({ session_file: overlays[1], name, icon: '', folder: `cdd_guidance/patterns/${name}`, applied: this.patternsOn.includes(name) })) };
    const applying = /^\/pattern-overlay\/([^/]+)\/([^/]+)\/apply$/.exec(path);
    if (applying) {
      const name = decodeURIComponent(applying[2]!);
      this.patternsOn = body.is_applied ? [...this.patternsOn.filter((each) => each !== name), name] : this.patternsOn.filter((each) => each !== name);
      return { session_file: applying[1], name, icon: '', folder: `cdd_guidance/patterns/${name}`, applied: Boolean(body.is_applied) };
    }
    if (path === '/pane-layout/show') return { panes: this.panes };
    // A wait on where messages go is held as the cdd server holds it while nothing changes elsewhere.
    if (path === '/fix-sending/show-after') return new Promise<never>(() => undefined);
    if (path.startsWith('/fix-sending/')) return this.fixSending(path.slice('/fix-sending/'.length), body);
    // The chat's comments, which the guidance panel counts and every pane shows (Comments.show): none here.
    if (path.startsWith('/comments/')) return { chat_id: '', every: [], count: 0, version: 0 };
    // The project's windows (harness/windows): synchronized, with no window driving, as the hub starts.
    if (path.startsWith('/windows/')) return this.hub(path, body);
    // The pane layout keeps a pane turned on or off for the next read of the panes (PaneLayout.keep).
    const pane = /^\/pane\/(.+)\/turn-on$/.exec(path);
    if (pane) {
      this.panes = this.panes.map((each) => (each.kind === pane[1] ? { ...each, is_on: Boolean(body.is_on) } : each));
      return this.panes.find(({ kind }) => kind === pane[1]);
    }
    // One pane is the parent at most: making one the parent makes the one before a child (PaneLayout.lead_with).
    const parent = /^\/pane\/(.+)\/make-parent$/.exec(path);
    if (parent) {
      this.panes = this.panes.map((each) => ({ ...each, is_parent: each.kind === parent[1] ? Boolean(body.is_parent) : body.is_parent ? false : each.is_parent }));
      return this.panes.find(({ kind }) => kind === parent[1]);
    }
    // A press goes to the resource it changes (SessionStage, Practice, Formats, FilesFilter, SessionRulesChosen).
    const resource = /^\/(session-stage|practice|formats|files-filter|session-rules-chosen)\/([^/]+)\/(?:([^/]+)\/)?([^/]+)$/.exec(path);
    if (resource) return this.pressed(resource[2]!, resource[1]!, resource[3] ?? '', resource[4]!, body);
    const name = /^\/session\/(.+)\/(.+)$/.exec(path);
    if (name?.[2] === 'guidance-selection') return this.selections[name[1]];
    if (name?.[2] === 'graph-filter') return this.graphFilters[name[1]];
    // The waiting read of the selection answers once the selection changes elsewhere (changedElsewhere).
    if (name?.[2] === 'guidance-selection-after') {
      const session = name[1];
      return new Promise((answered) => this.waitingReads.push({ session, answered }));
    }
    if (name?.[2] === 'show') return this.sessions[name[1]];
    if (name?.[2] === 'all-files') return FILES[name[1]];
    if (name?.[2] === 'listed-files') return { files: this.filesUnder(name[1]).filter((file) => file.is_listed), hidden_by_formats: [] };
    if (name?.[2] === 'file') return opened(String(body.path));
    if (name?.[2] === 'graph-members') return [];
    // The edits of the session's graph, as session.graph_changes_after answers them: where the change log stands for the
    // first call, then a call held until a node changes, which none does here.
    if (name?.[2] === 'graph-changes-after') return Number(body.position) < 0 ? { position: 0, changed: [] } : new Promise<never>(() => undefined);
    // The violations report a count opens, as Session.open_report answers it: none here, under the title it gives.
    if (name?.[2] === 'open-report') {
      const fidelities = body.fidelities as string[];
      const title = fidelities.length === 1 ? `${String(body.practice)} ${fidelities[0].replaceAll('_', ' ') || 'shared rules'}` : String(body.practice);
      return { practice: body.practice, fidelities, title, violations: [], files_listed: 0, files_read: 0, problems: [] };
    }
    // The cdd server's progress (cdd.progress): no step told.
    if (path === '/cdd/progress') return [];
    const ticket = /^\/ticket\/(.+)\/files-under-workpath$/.exec(path);
    if (ticket) return this.filesUnder(ticket[1]);
    return {};
  }

  // The files under a session's workpath, its code among them while the code format is chosen.
  private filesUnder(session: string): ReturnType<typeof listed>[] {
    const isCodeChosen = this.selections[session]?.formats.enabled.includes('code');
    return [...(FILES[session] ?? []), ...(isCodeChosen ? [{ ...listed('src/cart.py'), format: 'python' }] : [])];
  }

  // A press on the resource it changes, as Python answers it: the session's selection moves past its version, narrowing
  // the graph to what a press narrows it to, every waiting read of it answers, and the resource is answered as the press
  // left it. A format's count pressed writes what it has not written (Formats.synch): caught up, and on.
  private pressed(session: string, resource: string, named: string, operation: string, body: Record<string, unknown>): unknown {
    this.graphFilters[session] = this.filterAfterPress;
    if (operation === 'turn-rules-on') this.rulesOn = body.is_on ? [...this.rulesOn, String(body.key)] : this.rulesOn.filter((key) => key !== body.key);
    if (operation === 'turn-cross-file-on') this.isCrossFile = Boolean(body.is_on);
    if (operation === 'count') this.areRulesCounted = Boolean(body.is_on);
    this.presses += 1;
    const fresh = selection(99 + this.presses, ['stories', 'clean_engineering', 'ux'], ['Specification'], this.rulesOn, this.isCrossFile, this.areRulesCounted);
    const rules = fresh.rules.map((each) => (each.key === 'clean_engineering/code' ? { ...each, violation_count: this.codeCountAfterPress } : each));
    const formats = this.selections[session]!.formats;
    const after = { ...fresh, rules, formats: resource === 'formats' ? formatsPressed(formats, operation, String(body.name), Boolean(body.is_enabled)) : formats, files_shown: operation === 'show' ? (body.value as GuidanceSelectionData['files_shown']) : 'session' };
    this.changedElsewhere(session, () => after);
    if (resource === 'session-stage') return { session_file: session, name: named, title: named, enabled: Boolean(body.is_enabled) };
    if (resource === 'practice') return after.practices.find((practice) => practice.name === named);
    if (resource === 'formats') return { ...after.formats, session_file: session };
    if (resource === 'files-filter') return { session_file: session, value: after.files_shown };
    return { session_file: session, shown: after.rules, is_cross_file: after.is_cross_file, are_counted: after.are_rules_counted };
  }

  // A press made elsewhere, such as on the chat bar: the session's selection changes, and every waiting read of it answers.
  changedElsewhere(session: string, change: (selection: GuidanceSelectionData) => GuidanceSelectionData): void {
    const changed = change(this.selections[session]!);
    this.selections[session] = changed;
    const answering = this.waitingReads.filter((read) => read.session === session);
    this.waitingReads = this.waitingReads.filter((read) => read.session !== session);
    for (const read of answering) read.answered(changed);
  }

  private fixSending(operation: string, body: Record<string, unknown>): FixSendingData {
    if (operation === 'open-from') this.chosenChat ||= String(body.chat);
    if (operation === 'choose-chat') this.chosenChat = String(body.chat);
    if (operation === 'send-directly') this.sendsDirectly = Boolean(body.is_on);
    const chat = this.chats.find(({ id }) => id === this.chosenChat) ?? null;
    return { chat, chats: this.chats, sends_directly: this.sendsDirectly, version: 0 };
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
// The count of violations a person sees, without the words only a screen reader reads.
const shownCount = (counted: HTMLElement) => counted.querySelector('.violation-count [aria-hidden="true"]')?.textContent ?? null;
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
  it('should draw one theme toggle, in the guidance panel, that sets the look of every pane', async () => {
    await openPage();
    await screen.findByTestId('graph');
    expect(screen.getAllByRole('button', { name: /look$/ })).toHaveLength(1);
    const toggle = within(panel()).getByRole('button', { name: /look$/ });
    const before = document.documentElement.dataset.theme;
    await userEvent.click(toggle);
    expect(document.documentElement.dataset.theme).not.toBe(before);
    await userEvent.click(toggle);
    expect(document.documentElement.dataset.theme).toBe(before);
  });

  // The person, 2026-12-16, on the wordmark at the top of the Knowledge Graph pane: "belongs on the panel top right;
  // title is CDD Interface".
  it('should draw the abd.works wordmark titled CDD Interface at the end of the panel\'s first line', async () => {
    await openPage();
    await screen.findByTestId('graph');
    const wordmark = within(panel()).getByRole('link', { name: 'abd.works CDD Interface' });
    expect([wordmark.textContent, wordmark.parentElement?.lastElementChild === wordmark, wordmark.parentElement === panel().firstElementChild]).toEqual(['CDD Interface', true, true]);
  });

  // The person, 2026-12-16, accepting the wordmark with one cheap test added: a wordmark that kept one image would stay
  // the wrong colour on the other look, unnoticed.
  it('should draw the white wordmark on the engineering look and the black on the light, swapping when the look changes', async () => {
    await openPage();
    await screen.findByTestId('graph');
    const image = () => within(within(panel()).getByRole('link', { name: 'abd.works CDD Interface' })).getByRole('img');
    const colourOf = () => (document.documentElement.dataset.theme === 'engineering' ? 'white' : 'black');
    const before = [image().getAttribute('src')?.includes(colourOf())];
    await userEvent.click(within(panel()).getByRole('button', { name: /look$/ }));
    expect([...before, image().getAttribute('src')?.includes(colourOf())]).toEqual([true, true]);
  });

  it('should draw the guidance panel above the panes', async () => {
    await openPage();
    await screen.findByTestId('graph');
    expect(panel().compareDocumentPosition(screen.getByRole('main')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it('should give the Knowledge Graph what the session narrows the graph to', async () => {
    await openPage();
    await waitFor(() => expect(screen.getByTestId('graph').dataset.filter).toBe('{"types":["Epic","Story"]}'));
  });

  it('should give the Knowledge Graph the files the session lists, with no other pane on', async () => {
    server.panes = server.panes.map((pane) => ({ ...pane, is_on: pane.kind === 'knowledge-graph' }));
    await openPage();
    await waitFor(() => expect(screen.getByTestId('graph').dataset.paths).toBe('docs/cart.md,docs/order.md'));
  });

  it('should give the Knowledge Graph what the session narrows the graph to once a stage is pressed', async () => {
    await openPage();
    await screen.findByTestId('graph');
    await userEvent.click(within(screen.getByRole('group', { name: 'Stages' })).getByRole('button', { name: /Implementation/ }));
    await waitFor(() => expect(screen.getByTestId('graph').dataset.filter).toBe('{"types":["Epic","Story","Scenario"],"written_in":["story-map.md"]}'));
  });

  // Count Violations, The Knowledge Graph counts again when the Person chooses another stage (card c77daee41733): with
  // every file shown the filter is {} whatever the stages, so the Knowledge Graph is handed what the panel counts too,
  // and reads its trees again when that changes.
  it('should give the Knowledge Graph what the panel counts once a stage is pressed, though every file shows and the filter stays {}', async () => {
    server.graphFilters['graph-fixes'] = {};
    server.filterAfterPress = {};
    server.codeCountAfterPress = 1;
    await openPage();
    await waitFor(() => expect(screen.getByTestId('graph').dataset.counted).toBe('stories/story_map:2\nclean_engineering/code:0'));
    await userEvent.click(within(screen.getByRole('group', { name: 'Stages' })).getByRole('button', { name: /Implementation/ }));
    await waitFor(() => expect(screen.getByTestId('graph').dataset.counted).toBe('stories/story_map:2\nclean_engineering/code:1'));
    expect(screen.getByTestId('graph').dataset.filter).toBe('{}');
  });

  it('should say it reads the open session until the server answers it', async () => {
    server.held.set('/sessions/show', new Promise(() => undefined));
    await openPage();
    expect(panel().textContent).toContain('Reading the open session…');
  });

  it('should draw the panel for a session its address names while the server still reads every session', async () => {
    window.history.replaceState(null, '', `/?project=${WORKTREE}&session=graph-fixes`);
    server.held.set('/sessions/show', new Promise(() => undefined));
    await openPage();
    expect((await screen.findByRole<HTMLSelectElement>('combobox', { name: 'Session' })).value).toBe('graph-fixes');
  });

  it('should name the repository, not the checkout the session works in', async () => {
    await openPage();
    expect((await screen.findByText('abd-cdd')).title).toBe(WORKTREE);
  });

  it('should offer every session with the open one chosen', async () => {
    await openPage();
    const picker = await screen.findByRole<HTMLSelectElement>('combobox', { name: 'Session' });
    expect([picker.value, Array.from(picker.options).map((option) => option.value)]).toEqual(['graph-fixes', ['main', 'graph-fixes', 'loose']]);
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

  it('should draw the Node Editor as a pane of its own, saying to choose a node', async () => {
    await openPage();
    const editor = await screen.findByTestId('node-editor');
    expect([paneSwitch('Node Editor').disabled, editor.textContent]).toEqual([false, 'Choose a node in any pane, or press Edit on one, to edit it here.']);
  });

  it("should lay a pattern over every pane's graph from the panel, beside those on", async () => {
    await openPage();
    await userEvent.click(await screen.findByRole('button', { name: 'Lern domain driven' }));
    await waitFor(() => expect(pressed('Patterns')).toEqual(['Cdd architecture', 'Lern domain driven']));
  });
});

describe('the guidance panel of a session with Stories on', () => {
  it('should draw the stages and the practices, and no fidelity of its own', async () => {
    await openPage();
    await screen.findByRole('group', { name: 'Stages' });
    expect(within(panel()).getAllByRole('group').map((group) => group.getAttribute('aria-label')).filter((name) => ['Stages', 'Practices', 'Fidelities'].includes(String(name)))).toEqual(['Stages', 'Practices']);
  });
});

// Which files every pane shows is chosen in the panel (the person, 2026-12-15: "belongs in the panel anyway").
describe('the guidance panel choosing which files every pane shows', () => {
  const chosenFiles = () => within(screen.getByRole('group', { name: 'Files shown' })).getAllByRole('button').filter((button) => button.getAttribute('aria-pressed') === 'true').map((button) => button.getAttribute('aria-label'));

  it('should show Session files chosen beside the formats', async () => {
    await openPage();
    await screen.findByRole('group', { name: 'Files shown' });
    expect(chosenFiles()).toEqual(['Session files']);
  });

  it('should name on Changes how many files changed', async () => {
    await openPage();
    await screen.findByRole('group', { name: 'Files shown' });
    expect(within(panel()).getByRole('button', { name: /^Changes/ }).getAttribute('aria-label')).toBe('Changes, 0 changed');
  });

  // A screen reader reads each chip by its name, Session files or Changes with its count, never the mark ▤ or Δ.
  it("should hide the chips' marks and count from a screen reader", async () => {
    await openPage();
    const group = await screen.findByRole('group', { name: 'Files shown' });
    expect([...group.querySelectorAll('[aria-hidden="true"]')].map((hidden) => hidden.textContent)).toEqual(['▤', 'Δ', '0']);
  });

  // The person, 2026-12-16: "actual file filter e.g. all, session etc behaviour is correct but format better on mockup":
  // one compact set of chips, All files in words, Session files as ▤ and Changes as Δ with its count.
  it('should draw the choices as the mockup does, All files in words, Session files as ▤ and Changes as Δ with its count', async () => {
    await openPage();
    const group = await screen.findByRole('group', { name: 'Files shown' });
    expect(within(group).getAllByRole('button').map((button) => button.textContent)).toEqual(['All files', '▤', 'Δ0']);
  });

  it('should ask the session to show the changes in every pane when Changes is pressed', async () => {
    await openPage();
    await userEvent.click(await within(panel()).findByRole('button', { name: /^Changes/ }));
    await waitFor(() => expect(chosenFiles()).toEqual(['Changes, 0 changed']));
    expect(server.calls.filter(({ path }) => path.startsWith('/files-filter/')).map(({ body }) => body)).toEqual([{ value: 'changes' }]);
  });

  it('should ask the session to show the session files in every pane when Session files is pressed', async () => {
    await openPage();
    await userEvent.click(await within(panel()).findByRole('button', { name: 'Session files' }));
    await waitFor(() => expect(server.calls.filter(({ path }) => path.startsWith('/files-filter/')).map(({ body }) => body)).toEqual([{ value: 'session' }]));
  });
});

describe('the guidance panel choosing which rules every pane shows and where fixes go', () => {
  const explorer = () => screen.getByRole('region', { name: 'File Explorer' });
  const fileReads = () => server.calls.filter(({ path }) => path.endsWith('/file') && path.startsWith('/session/'));


  const practiceCount = (name: string) => within(panel()).findByRole('button', { name: new RegExp(`^\\d+ violations of ${name}:`) });

  // The person, 2026-12-17: "aggregate number beside the practice box 0->Stories"; "i never asked for direct fidelity
  // switches": the chosen stages turn a fidelity's rules on, so the panel draws no switch or count of a fidelity's own.
  it('should draw no switch or count of a fidelity, only Cross-file, and none in the File Explorer', async () => {
    await openPage();
    await practiceCount('Stories');
    expect([within(panel()).queryAllByRole('group', { name: / rules$/ }).length, panel().querySelectorAll('.rules-collection, .rule-toggle').length, within(panel()).getByRole('button', { name: 'Cross-file' }).getAttribute('aria-pressed'), within(explorer()).queryByRole('button', { name: 'Cross-file' })]).toEqual([0, 0, 'false', null]);
  });

  it('should read the open file with the rules across the whole working copy once Cross-file is on in the panel', async () => {
    window.history.replaceState(null, '', `/?project=${WORKTREE}&file=docs/cart.md`);
    await openPage();
    await waitFor(() => expect(fileReads().length).toBeGreaterThan(0));
    await userEvent.click(within(panel()).getByRole('button', { name: 'Cross-file' }));
    await waitFor(() => expect(fileReads().at(-1)?.body.cross_file).toBe(true));
  });

  it("should show on each practice's chip the one count the session gives the practice, in the look every count of violations shares", async () => {
    await openPage();
    const practices = await within(panel()).findByRole('group', { name: 'Practices' });
    await practiceCount('Stories');
    expect([...practices.querySelectorAll('.practice-chip')].map((chip) => [chip.querySelector('.practice-toggle')?.textContent, shownCount(chip as HTMLElement), chip.querySelector('.violation-count')?.className])).toEqual([
      ['Stories', '2', 'violation-count has-violations'],
      ['Clean Eng', '0', 'violation-count'],
      ['UX', '0', 'violation-count'],
      ['DDD', '0', 'violation-count'],
      ['BDD', '0', 'violation-count'],
    ]);
  });

  // The person, 2026-12-17: "we need a turn rules off button so we can isolate the issues without calculating rule
  // counts all the time".
  it('should draw Rules on, and turn it off in the session when pressed', async () => {
    await openPage();
    const rules = await within(panel()).findByRole('button', { name: 'Rules' });
    const before = rules.getAttribute('aria-pressed');
    await userEvent.click(rules);
    await waitFor(() => expect(within(panel()).getByRole('button', { name: 'Rules' }).getAttribute('aria-pressed')).toBe('false'));
    expect([before, server.areRulesCounted]).toEqual(['true', false]);
  });

  it('should draw Cross-file as a toggle of its own, apart from the files shown', async () => {
    await openPage();
    expect((await within(panel()).findByRole('button', { name: 'Cross-file' })).className).toBe('cross-file-toggle');
  });

  describe("with the Stories count pressed", () => {
    const rightPanel = () => screen.queryByRole('complementary', { name: /^Violations of / });

    it("should open the violations of every Stories fidelity the stages turn on in the right panel", async () => {
      await openPage();
      await userEvent.click(await practiceCount('Stories'));
      await waitFor(() => expect(rightPanel()).not.toBeNull());
    });

    it('should give the panes the whole width again once the right panel is closed', async () => {
      await openPage();
      await userEvent.click(await practiceCount('Stories'));
      await waitFor(() => expect(rightPanel()).not.toBeNull());
      await userEvent.click(within(rightPanel()!).getByRole('button', { name: 'Close the right panel' }));
      expect(rightPanel()).toBeNull();
    });
  });

  it("should say on the panel's last line that fixes go through you, and none in the File Explorer", async () => {
    await openPage();
    const sending = await within(panel()).findByRole('button', { name: /through you/ });
    expect([sending.textContent, within(explorer()).queryByText('Send fixes directly')]).toEqual(['✎ through you', null]);
  });

  it('should send fixes direct to chat once pressed, as the repository keeps it', async () => {
    await openPage();
    await userEvent.click(await within(panel()).findByRole('button', { name: /through you/ }));
    await within(panel()).findByRole('button', { name: /direct to chat/ });
    expect(server.sendsDirectly).toBe(true);
  });
});

// Choose Chat For Messages, as the guidance panel shows it: the chat every window's messages go to, picked beside Send
// directly on the panel's last line. Which chat is chosen is FixSending's (space/session/fix_sending_spec.py).
describe('the guidance panel choosing the chat messages go to', () => {
  const picker = () => within(panel()).findByRole<HTMLSelectElement>('combobox', { name: 'Chat to send messages to' });
  const shown = async () => [...(await picker()).options].map((option) => option.textContent);

  it('should list the chats checking in, and ask for one while none is chosen', async () => {
    await openPage();
    expect(await shown()).toEqual(['Pick a chat', 'checkout', 'billing (busy)']);
  });

  it('should choose the chat picked for every window', async () => {
    await openPage();
    await userEvent.selectOptions(await picker(), 'billing-chat');
    await waitFor(() => expect(server.chosenChat).toBe('billing-chat'));
  });

  it('should choose the chat that opened the page while none is chosen', async () => {
    window.history.replaceState(null, '', `/?project=${WORKTREE}&chat=checkout-chat`);
    await openPage();
    await waitFor(async () => expect((await picker()).value).toBe('checkout-chat'));
  });

  it('should keep the chat a person chose when another chat opens the page', async () => {
    server.chosenChat = 'billing-chat';
    window.history.replaceState(null, '', `/?project=${WORKTREE}&chat=checkout-chat`);
    await openPage();
    await waitFor(async () => expect((await picker()).value).toBe('billing-chat'));
  });

  it('should say no chat is connected while none checks in', async () => {
    server.chats = [];
    await openPage();
    expect((await within(panel()).findByText(NO_CHAT_CONNECTED)).getAttribute('role')).toBe('status');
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

  it('should draw no choice of the files listed in the File Explorer, and list every file once All files is pressed in the panel', async () => {
    await openAsList();
    expect(within(explorer()).queryByRole('group', { name: 'Files listed' })).toBeNull();
    await userEvent.click(within(panel()).getByRole('button', { name: 'All files' }));
    await waitFor(() => expect(asked('/all-files').length).toBeGreaterThan(0));
  });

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

    it('should keep the session it opened in its address and ask for the panes once, so a reload keeps what the person left', async () => {
      await openPage();
      await within(await screen.findByRole('region', { name: 'Content Viewer' })).findByRole('heading', { name: 'What docs/shipping.md says' });
      const address = new URLSearchParams(window.location.search);
      expect([address.get('project'), address.get('session'), address.get('panes')]).toEqual([REPOSITORY, 'main', null]);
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
    expect((await failurePane()).textContent).toContain('no session is called gone');
  });

  it('should list every file while the files of the selection are still being worked out', async () => {
    server.held.set('/ticket/graph-fixes/files-under-workpath', new Promise(() => undefined));
    await openAsList();
    await userEvent.click(within(panel()).getByRole('button', { name: 'All files' }));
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

describe('the guidance page keeping its own session on a checkout another page works in', () => {
  beforeEach(() => window.history.replaceState(null, '', `/?project=${REPOSITORY}&session=loose`));

  async function openLoose() {
    await openPage();
    await waitFor(() => expect(screen.getByRole<HTMLSelectElement>('combobox', { name: 'Session' }).value).toBe('loose'));
  }

  // Card b4ff53a63098, step 5 (e): a return to the window reads nothing, in every pane alike, since only an edit moving the
  // change log or a choice moving the guidance version changes what the page shows, and the page already waits on both.
  it('should read nothing and keep loose open when another page opens main there and the person comes back', async () => {
    await openLoose();
    server.openInCheckout[REPOSITORY] = 'main';
    const sinceEach = () => server.calls.filter(({ path }) => path === '/windows/since-each').length;
    // The hub's read of the windows is made once the page is open and, answered, waits on a held call, so no timer of it
    // is left running for the window below.
    await vi.waitFor(() => expect(sinceEach()).toBeGreaterThanOrEqual(1));
    vi.useFakeTimers();
    try {
      const before = server.calls.length;
      window.dispatchEvent(new Event('focus'));
      await vi.advanceTimersByTimeAsync(100);
      expect(server.calls.slice(before)).toEqual([]);
    } finally {
      vi.useRealTimers();
    }
    expect(screen.getByRole<HTMLSelectElement>('combobox', { name: 'Session' }).value).toBe('loose');
  });

  it('should name loose in its address once another session is chosen and back again', async () => {
    await openLoose();
    await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Session' }), 'main');
    await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Session' }), 'loose');
    await waitFor(() => expect(new URLSearchParams(window.location.search).get('session')).toBe('loose'));
  });
});

describe('the guidance page with every pane turned off', () => {
  it('should keep the panel and say every pane is off', async () => {
    await openPage();
    for (const title of ['Knowledge Graph', 'File Explorer', 'Content Viewer', 'Node Editor']) await userEvent.click(await screen.findByRole('button', { name: `Turn off ${title}` }));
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
    expect((await within(await failurePane()).findByText('Opening the session main failed: no session called main')).closest('li')?.getAttribute('role')).toBe('alert');
    expect(screen.getByTestId('graph').textContent).toContain(WORKTREE);
  });
});

// Every failure the page meets turns the guidance panel's error icon red, and shows in the failure list at the right of
// the page once the person presses the icon, each with ✕ to take it off; never in a line or a band at the top of the
// panel or of a pane (the person, 2026-12-16: "panels should not display failures on the top panel and right most
// failure panel does that"; 2026-12-17: "you need to notify the icon on the panel and hover to see details, and click to
// see error list").
const failurePane = async () => {
  const icon = await within(panel()).findByRole('button', { name: /^Failures/ });
  if (icon.getAttribute('aria-expanded') !== 'true') await userEvent.click(icon);
  return screen.findByRole('complementary', { name: 'Failures' });
};
describe('the guidance page that meets a failure', () => {
  it('should show a session that does not open in the failure pane, and nothing at the top of the panel', async () => {
    server.failing.set('/sessions/open', 'no session called main');
    await openPage();
    await waitFor(() => expect(screen.getByTestId('graph').textContent).toContain('with stories'));
    await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Session' }), 'main');
    await within(await failurePane()).findByText('Opening the session main failed: no session called main');
    expect(within(panel()).queryByRole('alert')).toBeNull();
  });

  it('should show files that do not list in the failure pane, and nothing at the top of the File Explorer', async () => {
    server.failing.set('/ticket/graph-fixes/files-under-workpath', 'the workpath is gone');
    await openPage();
    await within(await failurePane()).findByText(/did not list.*the workpath is gone/);
    expect(within(screen.getByRole('region', { name: 'File Explorer' })).queryAllByRole('alert')).toEqual([]);
  });

  it('should keep a failure in the failure pane until ✕ takes it off', async () => {
    server.failing.set('/ticket/graph-fixes/files-under-workpath', 'the workpath is gone');
    await openPage();
    const pane = await failurePane();
    await within(pane).findByText(/the workpath is gone/);
    await userEvent.click(within(pane).getAllByRole('button', { name: 'Dismiss this failure' })[0]!);
    await waitFor(() => expect(screen.queryByRole('complementary', { name: 'Failures' })).toBeNull());
  });

  // Card c6003285135f: repeats of one failure are one line with how often it was met, not a line for each time.
  it('should show a failure met twice once, with how many times it was met', async () => {
    const { FailuresPaneView } = await import('./failures-pane-view');
    const { guidanceFailures } = await import('./shared/page-failures');
    const failures = guidanceFailures({ post: async () => null }, '');
    failures.fail('Reading the progress failed: the server stopped', 'Reading the progress');
    failures.fail('Reading the progress failed: the server stopped', 'Reading the progress');
    failures.toggleList();
    render(<FailuresPaneView failures={failures} files={null} />);
    const pane = await screen.findByRole('complementary', { name: 'Failures' });
    expect([within(pane).getAllByText('Reading the progress failed: the server stopped').length, within(pane).getByTitle('Met 2 times').textContent]).toEqual([1, '×2met 2 times']);
  });

  it('should draw no failure list until the error icon is pressed', async () => {
    server.failing.set('/ticket/graph-fixes/files-under-workpath', 'the workpath is gone');
    await openPage();
    await within(panel()).findByRole('button', { name: /^Failures/ });
    expect(screen.queryByRole('complementary', { name: 'Failures' })).toBeNull();
  });

  it('should draw no failure list while nothing failed', async () => {
    await openPage();
    await waitFor(() => expect(screen.getByTestId('graph').textContent).toContain('with stories'));
    expect(screen.queryByRole('complementary', { name: 'Failures' })).toBeNull();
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

// Only the File Explorer takes several formats at once; while another pane is the parent, a format is chosen alone
// (the person, 2026-12-07, "toggle formats (only multiple allowed for file explorer)"). The session decides that
// (Formats.enable, PaneLayout.chooses_one_format, card c4f072ef9c9d): the page sends the press alone.
describe('the guidance panel choosing formats', () => {
  const formatPresses = () => server.calls.filter(({ path }) => path.startsWith('/formats/')).map(({ path, body }) => ({ operation: path.split('/').at(-1), ...body }));
  const pressCode = async () => {
    await openPage();
    await waitFor(() => expect(server.calls.filter(({ path }) => path === '/windows/join').length).toBeGreaterThan(1));
    await userEvent.click(await within(panel()).findByTitle(/^code:/));
    await waitFor(() => expect(formatPresses()).toHaveLength(1));
  };

  // The chips every example of the format toggles starts from: the markdown on and drawn from, the code off.
  const BASE_CHIPS: ChipSeed[] = [
    { label: 'markdown', used: ['markdown'], is_chosen: true, is_master: true },
    { label: 'code', used: ['python'], is_chosen: false },
  ];

  beforeEach(() => {
    // A window of another page drives, so no pane is the parent until a test makes one so, as the hub lists it.
    server.parentKind = '';
    for (const each of Object.values(server.selections)) {
      each.formats = formatsOf(BASE_CHIPS);
    }
  });

  // The person, 2026-12-16: "given the requirement to have a master format at any one time the format buttons need a
  // three way toggle eg off on and master right?". Each button is one toggle, Off, On and Master in turn; the session
  // keeps one master at a time, so the page only shows the state and sends the press.
  const formatStates = () => within(within(panel()).getByRole('group', { name: 'Formats' })).getAllByRole('button').map((button) => button.getAttribute('aria-label'));
  const withDiagramOn = () => {
    for (const each of Object.values(server.selections)) each.formats = formatsOf([...BASE_CHIPS, { label: 'diagram', used: ['drawio'], is_chosen: true }]);
  };

  it('should show each format Off, On or Master', async () => {
    withDiagramOn();
    await openPage();
    await within(panel()).findByTitle(/^diagram:/);
    expect(formatStates()).toEqual(['markdown: Master', 'code: Off', 'diagram: On']);
  });

  // Card 927e1a9fa8e2: with Discovery and Specification in view and no master made, each fidelity is drawn from its own
  // default, so no format is the master of both; the chip showed the first stage's master as the master of all.
  describe('with two stages in view, each drawn from its own default', () => {
    const withStagesApart = () => {
      for (const each of Object.values(server.selections)) {
        each.formats = formatsOf([
          { label: 'markdown', used: ['markdown'], is_chosen: true },
          { label: 'diagram', used: ['drawio'], is_chosen: true },
        ]);
      }
    };

    it('should show no format as the master', async () => {
      withStagesApart();
      await openPage();
      await within(panel()).findByTitle(/^diagram:/);
      expect(formatStates()).toEqual(['markdown: On', 'diagram: On']);
    });

    it('should make a format the master of every stage when pressed', async () => {
      withStagesApart();
      await openPage();
      await userEvent.click(await within(panel()).findByTitle(/^diagram:/));
      await waitFor(() => expect(formatPresses()).toEqual([{ operation: 'make-master', name: 'diagram' }]));
    });
  });

  it('should make a format that is on the master when pressed', async () => {
    withDiagramOn();
    await openPage();
    await userEvent.click(await within(panel()).findByTitle(/^diagram:/));
    await waitFor(() => expect(formatPresses()).toEqual([{ operation: 'make-master', name: 'diagram' }]));
  });

  it('should set the master off when pressed', async () => {
    await openPage();
    await userEvent.click(await within(panel()).findByTitle(/^markdown:/));
    await waitFor(() => expect(formatPresses()).toEqual([{ operation: 'enable', name: 'markdown', is_enabled: false }]));
  });

  it('should send a format pressed with no word of whether it is chosen alone, whichever pane is the parent', async () => {
    server.parentKind = 'knowledge-graph';
    await pressCode();
    expect(formatPresses()).toEqual([{ operation: 'enable', name: 'code', is_enabled: true }]);
  });

  it('should show within a second a format chosen on the chat bar, in the panel and in the File Explorer, with no press on the page', async () => {
    const explorer = () => screen.getByRole('region', { name: 'File Explorer' });
    await openPage();
    await screen.findByTestId('graph');
    await userEvent.click(await within(explorer()).findByRole('button', { name: 'List' }));
    await within(explorer()).findByTitle('docs/cart.md');
    await waitFor(() => expect(server.waitingReads.length).toBeGreaterThan(0));
    expect([within(panel()).getByTitle(/^code:/).getAttribute('aria-pressed'), within(explorer()).queryByTitle('src/cart.py') !== null]).toEqual(['false', false]);
    const pressedAt = Date.now();
    server.changedElsewhere('graph-fixes', (selection) => ({ ...selection, version: selection.version + 1, formats: { ...selection.formats, enabled: [...selection.formats.names] } }));
    await waitFor(
      () => expect([within(panel()).getByTitle(/^code:/).getAttribute('aria-pressed'), within(explorer()).queryByTitle('src/cart.py') !== null]).toEqual(['true', true]),
      { timeout: 1_000 },
    );
    expect(Date.now() - pressedAt).toBeLessThan(1_000);
  });

});

// Story Switch Format On And Synch It: each format's chip in the guidance panel says how many changes it has not written
// and what failed on its last write, and a press on that count writes them (the person, 2026-12-18, of the Story UI's
// format badges: "aslo belongs on the panel"). The session decides the count, the failure and what a press writes.
describe('the guidance panel showing how far each format has written', () => {
  const formatsGroup = () => within(panel()).getByRole('group', { name: 'Formats' });
  const standing = (label: string) => within(formatsGroup()).queryByRole('button', { name: new RegExp(`^${label} changes not written`) });
  const withFormats = (chips: ChipSeed[]) => {
    for (const each of Object.values(server.selections)) each.formats = formatsOf(chips);
  };
  const markdown: ChipSeed = { label: 'markdown', used: ['markdown'], is_chosen: true, is_master: true };
  const diagram: ChipSeed = { label: 'diagram', used: ['drawio'], is_chosen: false };

  it('should show on a format that is on how many changes it has not written', async () => {
    withFormats([{ ...markdown, behind: 2 }, diagram]);
    await openPage();
    await waitFor(() => expect(standing('markdown')?.textContent).toBe('2'));
  });

  it('should show a format whose last write failed as failed, saying why', async () => {
    withFormats([{ ...markdown, behind: 1, failure: '.context/story-map.md was changed by hand' }, diagram]);
    await openPage();
    const failed = await waitFor(() => standing('markdown')!);
    expect([failed.classList.contains('is-failed'), failed.title.includes('.context/story-map.md was changed by hand')]).toEqual([true, true]);
  });

  it('should show the count of a format that is off as off', async () => {
    withFormats([markdown, { ...diagram, behind: 3 }]);
    await openPage();
    const off = await waitFor(() => standing('diagram')!);
    expect([off.textContent, off.classList.contains('is-off')]).toEqual(['3', true]);
  });

  it('should show no count on a format that has written every change', async () => {
    withFormats([markdown, diagram]);
    await openPage();
    await within(panel()).findByTitle(/^markdown:/);
    expect([standing('markdown'), standing('diagram')]).toEqual([null, null]);
  });

  it('should ask the session to write the waiting changes when the count is pressed, and show it caught up', async () => {
    withFormats([{ ...markdown, behind: 1, failure: '.context/story-map.md was changed by hand' }, diagram]);
    await openPage();
    await userEvent.click(await waitFor(() => standing('markdown')!));
    await waitFor(() => expect(standing('markdown')).toBeNull());
    expect(server.calls.filter(({ path }) => path.endsWith('/synch')).map(({ body }) => body)).toEqual([{ name: 'markdown' }]);
  });

  it('should wait for the change log to move past where the counts were drawn', async () => {
    withFormats([markdown, diagram]);
    server.selections['graph-fixes'] = { ...server.selections['graph-fixes']!, changes_at: 7 };
    await openPage();
    await waitFor(() => expect(server.calls.filter(({ path }) => path.endsWith('/guidance-selection-after')).map(({ body }) => body.changes_at)).toContain(7));
  });

  it('should draw the count anew once an edit moves the change log, with the version as it was', async () => {
    withFormats([markdown, diagram]);
    await openPage();
    await within(panel()).findByTitle(/^diagram:/);
    await waitFor(() => expect(server.waitingReads.length).toBeGreaterThan(0));
    server.changedElsewhere('graph-fixes', (selection) => ({ ...selection, changes_at: selection.changes_at + 1, formats: { ...selection.formats, every: selection.formats.every.map((format) => (format.name === 'diagram' ? { ...format, behind: 1 } : format)) } }));
    await waitFor(() => expect(standing('diagram')?.textContent).toBe('1'));
  });
});

// Each pane's own actions sit in its header beside its title, the same place in every pane, with one Parent, Child and
// Off toggle each (the person, 2026-12-16: "belongs in top of panel and all panels should have this"; "Diagnose top panel
// action!"; "comments in content viewer belong on top").
// The master app's folder, whose stylesheets every pane of the page loads.
const APP_FOLDER = dirname(fileURLToPath(import.meta.url));
const PANE_TITLES = ['Knowledge Graph', 'File Explorer', 'Content Viewer', 'Node Editor'];
const paneOf = (title: string) => document.querySelector<HTMLElement>(`section.pane[aria-label="${title}"]`)!;
const paneHead = (title: string) => paneOf(title).querySelector<HTMLElement>('.pane-head')!;
const syncToggle = async (title: string): Promise<HTMLElement> => {
  await waitFor(() => expect(paneOf(title)).not.toBeNull());
  return await waitFor(() => within(paneHead(title)).getByRole('button', { name: /^Sync this window/ }));
};
// Presses a pane's one sync toggle until it shows state, as a person does: Parent, Child and Off come in turn.
async function turnSync(title: string, state: string): Promise<void> {
  for (let press = 0; press < 3 && (await syncToggle(title)).textContent !== state; press += 1) {
    const before = (await syncToggle(title)).textContent;
    await userEvent.click(await syncToggle(title));
    await waitFor(async () => expect((await syncToggle(title)).textContent).not.toBe(before));
  }
}
const chosenSyncs = () => PANE_TITLES.map((title) => within(paneHead(title)).queryByRole('button', { name: /^Sync this window/ })?.textContent ?? '');

describe("each pane's header", () => {
  async function eachPane<T>(of: (title: string) => T): Promise<T[]> {
    await openPage();
    for (const title of PANE_TITLES) await syncToggle(title);
    return PANE_TITLES.map(of);
  }

  it('should hold one sync toggle button in every pane header', async () => {
    expect(await eachPane((title) => within(paneHead(title)).getAllByRole('button', { name: /^Sync this window/ }).length)).toEqual(PANE_TITLES.map(() => 1));
  });

  it('should hold exactly one sync toggle in each pane, inside its header', async () => {
    expect(await eachPane((title) => within(paneOf(title)).getAllByRole('button', { name: /^Sync this window/ }).map((toggle) => paneHead(title).contains(toggle)))).toEqual(PANE_TITLES.map(() => [true]));
  });

  it('should hold no radio choices in any pane', async () => {
    expect(await eachPane((title) => within(paneOf(title)).queryAllByRole('radio').length)).toEqual(PANE_TITLES.map(() => 0));
  });

  // Card cca7f15a0a3a: Tab reaches each header's buttons in the order a person sees them, so the sync toggle is last in
  // the page's order too, just before the close button, whichever action its pane put in the header first.
  it('should put the sync toggle last before the close button in every pane header, in page order', async () => {
    await openPage();
    await waitFor(() => within(paneHead('File Explorer')).getByRole('button', { name: 'Diagnose' }));
    const lastTwo = await eachPane((title) => within(paneHead(title)).getAllByRole('button').slice(-2).map((button) => /^Sync this window/.test(button.getAttribute('aria-label') ?? '') ? 'sync' : button.getAttribute('aria-label')));
    expect(lastTwo).toEqual(PANE_TITLES.map((title) => ['sync', `Turn off ${title}`]));
  });

  it('should make the File Explorer the parent and every other pane a child once its toggle is turned to Parent', async () => {
    await openPage();
    for (const title of PANE_TITLES) await syncToggle(title);
    await turnSync('Knowledge Graph', 'Child');
    await turnSync('File Explorer', 'Parent');
    await waitFor(() => expect(chosenSyncs()).toEqual(['Child', 'Parent', 'Child', 'Child']));
  });

  it("should ask the session to make the Knowledge Graph a parent no longer once its toggle is turned to Child", async () => {
    server.panes = server.panes.map((pane) => ({ ...pane, is_parent: pane.kind === 'knowledge-graph' }));
    await openPage();
    await turnSync('Knowledge Graph', 'Parent');
    await turnSync('Knowledge Graph', 'Child');
    await waitFor(() => expect(server.calls.filter(({ path }) => path.endsWith('/make-parent')).map(({ path, body }) => [path, body]).at(-1)).toEqual(['/pane/knowledge-graph/make-parent', { is_parent: false }]));
  });

  it('should make the File Explorer the parent of the layout once its toggle is turned to Parent', async () => {
    await openPage();
    for (const title of PANE_TITLES) await syncToggle(title);
    await turnSync('File Explorer', 'Parent');
    await waitFor(() => expect(server.calls.filter(({ path }) => path.endsWith('/make-parent')).map(({ path, body }) => [path, body]).at(-1)).toEqual(['/pane/file-explorer/make-parent', { is_parent: true }]));
  });

  // Card 6ca69e300aec: the layout keeps the parent the person chose and the hub follows it (Windows.lead), so a window
  // the hub made the parent by itself, as the first to join after a cdd server restart or by a hand-over, never takes
  // the person's choice from the layout.
  it('should keep the pane the person made the parent when the hub hands the parent to another window', async () => {
    server.panes = server.panes.map((pane) => ({ ...pane, is_parent: pane.kind === 'knowledge-graph' }));
    await openPage();
    for (const title of PANE_TITLES) await syncToggle(title);
    server.windows = server.windows.map((each) => ({ ...each, sync: each.kind === 'file-explorer' ? 'parent' : 'child' }));
    server.windowsChanged();
    await waitFor(async () => expect((await syncToggle('File Explorer')).textContent).toBe('Parent'), { timeout: 3_000 });
    expect([server.panes.filter((pane) => pane.is_parent).map((pane) => pane.kind), server.calls.filter(({ path }) => path.endsWith('/make-parent'))]).toEqual([['knowledge-graph'], []]);
  });

  it('should leave the layout as it is when a toggle that was not the parent is pressed to Off', async () => {
    await openPage();
    for (const title of PANE_TITLES) await syncToggle(title);
    const before = server.calls.filter(({ path }) => path.endsWith('/make-parent')).length;
    await userEvent.click(await syncToggle('Node Editor'));
    await waitFor(async () => expect((await syncToggle('Node Editor')).textContent).toBe('Off'));
    expect(server.calls.filter(({ path }) => path.endsWith('/make-parent')).length).toBe(before);
  });

  it('should keep the windows of panes that are off out of the hub, so none of them can become the parent', async () => {
    server.panes = server.panes.map((pane) => ({ ...pane, is_on: pane.kind === 'knowledge-graph' || pane.kind === 'file-explorer' }));
    await openPage();
    await syncToggle('Knowledge Graph');
    await syncToggle('File Explorer');
    expect(server.windows.map((each) => each.kind).sort()).toEqual(['file-explorer', 'knowledge-graph']);
  });

  // The person, 2026-12-16, of the actions floating in dark boxes over the headers: "are u druk or unfiniehed". The
  // Knowledge Graph's own stylesheet still placed .pane-actions (sticky, negative margins, its own background), a name
  // from its old toolbar that the page's pane header now uses; the page's stylesheet alone may place it.
  // Card cca7f15a0a3a: a rule nested under another selector, such as .explorer .pane-actions button, places the header's
  // actions as much as one of its own, so every selector naming them counts.
  const sheetsIn = (folder: string): string[] => readdirSync(folder, { withFileTypes: true }).flatMap((entry) => (entry.isDirectory() ? (entry.name === 'node_modules' || entry.name === 'dist' ? [] : sheetsIn(join(folder, entry.name))) : entry.name.endsWith('.css') ? [join(folder, entry.name)] : []));
  const placesHeaderActions = (css: string): boolean => [...css.replace(/\/\*[\s\S]*?\*\//g, '').matchAll(/([^{}]+)\{[^{}]*\}/g)].some(([, selectors]) => /\.pane-(actions|sync|off)(?![\w-])/.test(selectors!));

  it("should leave the header's actions to the page's stylesheet, placed by no UI's own", () => {
    expect(sheetsIn(APP_FOLDER).filter((sheet) => !sheet.endsWith('guidance-page.css') && placesHeaderActions(readFileSync(sheet, 'utf-8')))).toEqual([]);
  });

  it('should count a rule nested under another selector as placing the actions', () => {
    expect(placesHeaderActions('@media (max-width: 30em) { .explorer .pane-actions > button { margin: 0 } }')).toBe(true);
  });

  // Card cca7f15a0a3a: in a narrow pane a crowded header pushed the close button out of view. The actions now give way,
  // wrapping inside their own place, and the close button never shrinks.
  describe('in a narrow pane', () => {
    const PAGE_RULES = [...readFileSync(join(APP_FOLDER, 'guidance-page.css'), 'utf-8').replace(/\/\*[\s\S]*?\*\//g, '').matchAll(/([^{}]+)\{([^{}]*)\}/g)];
    const declared = (selector: string): string => PAGE_RULES.filter(([, selectors]) => selectors!.split(',').map((each) => each.trim()).includes(selector)).map(([, , body]) => body).join(';');

    // Card 2fefc9db19a7: actions shrunk below their widest action were drawn over the sync toggle.
    it('should let the actions shrink down to their widest action', () => {
      expect(declared('.pane-actions')).toMatch(/min-width:\s*min-content/);
    });

    // Card 48669ed1404d: the page's one column took the guidance panel's widest line, 766 px in a 390 px window, so the
    // row of panes was wider than the window and the Content Viewer a link opened a file in lay outside it, where the
    // person saw nothing happen. The panes share the window's width, as Show Panes Left To Right says.
    it("should hold the page's column to the width of the window", () => {
      expect(declared('.guidance-page')).toMatch(/grid-template-columns:\s*minmax\(0,\s*1fr\)/);
    });

    // Card 2fefc9db19a7: the pane's column took the header's widest line, so the close button lay outside the pane.
    it("should hold the pane's column to the width of the pane", () => {
      expect(declared('.pane')).toMatch(/grid-template-columns:\s*minmax\(0,\s*1fr\)/);
    });

    it('should let the header be narrower than its line', () => {
      expect(declared('.pane-head')).toMatch(/min-width:\s*0/);
    });

    // Card f869bdccf9f7: in a 174 px Knowledge Graph pane the title, Force reload, the sync toggle and the close button
    // need more than the pane, so the close button lay 6 px outside it; the header now wraps instead.
    it('should wrap the header when its line does not fit', () => {
      expect(declared('.pane-head')).toMatch(/flex-wrap:\s*wrap/);
    });

    it('should keep a few letters of the title before the header wraps', () => {
      expect(declared('.pane-head .pane-title')).toMatch(/flex:\s*1 1 0[^;]*;[\s\S]*min-width:\s*4em|min-width:\s*4em[\s\S]*flex:\s*1 1 0/);
    });

    it('should keep the close button at the right edge of a line of its own', () => {
      expect(declared('.pane-off')).toMatch(/margin-left:\s*auto/);
    });

    it('should let the actions wrap inside their place', () => {
      expect(declared('.pane-actions')).toMatch(/flex-wrap:\s*wrap/);
    });

    it('should never shrink the close button', () => {
      expect(declared('.pane-off')).toMatch(/flex:\s*none/);
    });
  });

  it('should hold Force reload in the Knowledge Graph header', async () => {
    await openPage();
    await waitFor(() => expect(within(paneHead('Knowledge Graph')).queryByRole('button', { name: 'Force reload' })).not.toBeNull());
  });

  it('should hold Diagnose in the File Explorer header', async () => {
    await openPage();
    await syncToggle('File Explorer');
    await waitFor(() => expect(within(paneHead('File Explorer')).queryByRole('button', { name: 'Diagnose' })).not.toBeNull());
  });
});

// The person, 2026-12-16, of the Knowledge Graph tree's red pill: "look beter for vilations why did you chan ge it in the
// gfraph? FSS stay comnsisnte with branfding gfuideliones! and cacross interface". Every count of violations, in the
// tree, the practice chips, the rules, the File Explorer and the right panel, wears one look, kept once in the page's
// stylesheet from the brand's tokens: the error colour as text, the smallest text size, weight 600, no fill.
describe('the look of every count of violations', () => {
  // The rules of a stylesheet, each its selectors and its declarations, comments left out.
  const rulesOf = (sheet: string): { selectors: string[]; body: string }[] =>
    [...readFileSync(sheet, 'utf-8').replace(/\/\*[\s\S]*?\*\//g, '').matchAll(/([^{}]+)\{([^{}]*)\}/g)].map(([, selectors, body]) => ({ selectors: selectors!.split(',').map((each) => each.trim()), body: body!.trim() }));
  const stylesheetsOf = (folder: string): string[] => readdirSync(folder, { withFileTypes: true }).flatMap((entry) => (entry.isDirectory() ? (entry.name === 'node_modules' || entry.name === 'dist' ? [] : stylesheetsOf(join(folder, entry.name))) : entry.name.endsWith('.css') ? [join(folder, entry.name)] : []));
  const COUNT_SELECTOR = /violation-count|violation-total|has-violations/;
  const PAGE_SHEET = join(APP_FOLDER, 'guidance-page.css');
  const countRulesOf = (sheet: string) => rulesOf(sheet).filter(({ selectors }) => selectors.some((selector) => COUNT_SELECTOR.test(selector)));

  it("should be styled by no pane's own stylesheet", () => {
    const styling = stylesheetsOf(APP_FOLDER).filter((sheet) => sheet !== PAGE_SHEET && countRulesOf(sheet).length > 0);
    expect(styling).toEqual([]);
  });

  it("should be one look in the page's stylesheet, a count and a count with violations", () => {
    expect(countRulesOf(PAGE_SHEET).map(({ selectors }) => selectors.join(', '))).toEqual(['.violation-count', '.violation-count.has-violations']);
  });

  it("should take its colour and size from the brand's tokens alone, with no fill", () => {
    const bodies = countRulesOf(PAGE_SHEET).map(({ body }) => body).join(' ');
    expect([/#[0-9a-f]{3,8}\b|rgb|hsl/i.test(bodies), /background/.test(bodies), /color:\s*var\(--error\)/.test(bodies), /font-size:\s*var\(--text-xs\)/.test(bodies), /font-weight:\s*600/.test(bodies)]).toEqual([false, false, true, true, true]);
  });

  // A chip a person presses is at least about 24 pixels each way, the smallest target a pointer hits reliably.
  it('should give each chip of the files shown at least 24 pixels each way', () => {
    const chip = rulesOf(PAGE_SHEET).find(({ selectors }) => selectors.includes('.guidance-panel .files-shown-toggle'))!.body;
    expect([/min-height:\s*24px/.test(chip), /min-width:\s*24px/.test(chip)]).toEqual([true, true]);
  });

  it('should give Cross-file a border of its own', () => {
    const toggle = rulesOf(PAGE_SHEET).find(({ selectors }) => selectors.includes('.guidance-panel .cross-file-toggle'))?.body ?? '';
    expect([/border:\s*1px solid var\(--border\)/.test(toggle), /min-height:\s*24px/.test(toggle)]).toEqual([true, true]);
  });
});
