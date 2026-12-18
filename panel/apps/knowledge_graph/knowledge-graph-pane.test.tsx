import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import userEvent, { type UserEvent } from '@testing-library/user-event';
import { StrictMode, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { NodePlaces } from '@cdd/harness/graph/drawn-edits';
import { KnowledgeGraphPane } from './KnowledgeGraphPane';
import { ContentViewerPane } from '../content_viewer/content-viewer-pane';
import { NodeEditorPane } from '../node_editor/node-editor-pane';
import { PaneView } from '@panes-app/pane-view';
import { pageApi } from '@guidance-panel/page-api';
import { NO_CHAT_CHOSEN } from '@guidance-panel/shared/files/fix-sending';
import { FilesPage } from '@guidance-panel/shared/files/files-page';
import { linkTo } from '@guidance-panel/shared/files/panel-of-files';
import { ExplorerTrees } from '@cdd/harness/graph/explorer-trees';
import { PagelessGraphView } from './graph/graph-view-fixtures';
import { failures } from '@guidance-panel/shared/page-failures';
import type { BatchAnsweredData, ExplorerEntryData, HeadingFoldData, NodeSourceData, ReachedOnData } from '@cdd/harness/graph/graph';
import type { FileEntryData, GuidanceSelectionData } from '@cdd/space/session/session';
import { useFilesState } from '@guidance-panel/shared/files/use-files-state';
import { SourceView } from '@guidance-panel/shared/source/SourceView';
import type { Monaco } from '@monaco-editor/react';
import type { SourceCallout } from '@guidance-panel/shared/source/source-callouts';
import { FoldKeys, VS_CODE_FOLD_KEYS } from '@guidance-panel/shared/source/source-folding';
import { NodeGraphViews } from '@cdd/harness/graph/node-graph-views';
import type { NodeEditing } from '@cdd/harness/graph/node-edits';

// The files the page lists, which the Knowledge Graph reads the session's graph for.
const PAGE_FILES = ['src'];

// The Knowledge Graph app beside the Content Viewer and the Node Editor, as the guidance page draws them: a node chosen
// in the one shows in the others. showEditor stands for the page turning the Node Editor on.
// isGraphOn stands for the Knowledge Graph's pane turned on or off, which PanesView draws only while it is on;
// isPageFollowing for the page following the graph's changes for its tree, shown or not, as a started page does;
// isListShown for the File Explorer's graph list shown beside it, listing the same files, as a started page shows it.
function PanesOfPage({ practicesOn = 'stories', patternsOn = '', nodeFilter = '{}', rulesCounted = '', rulesShown = true, paths = PAGE_FILES, showEditor = () => undefined, isGraphOn = true, isPageFollowing = false, isListShown = false }: { practicesOn?: string | null; patternsOn?: string | null; nodeFilter?: string | null; rulesCounted?: string; rulesShown?: boolean; paths?: string[]; showEditor?: () => void; isGraphOn?: boolean; isPageFollowing?: boolean; isListShown?: boolean }) {
  const [files] = useState(() => new FilesPage(pageApi, linkTo('checkout-flow'), () => undefined, showEditor));
  useEffect(() => (isPageFollowing ? files.tree.followsChanges() : undefined), [files, isPageFollowing]);
  // The patterns are set as the page draws, as useSessionFiles sets them, and the list checks them once drawn.
  files.graph.patternsShown(patternsOn ?? '');
  useEffect(() => files.graph.checked(), [files, patternsOn]);
  // Beside the list, the Knowledge Graph reads the files the page lists, none until they are listed, as the page draws it.
  useFilesState(files);
  const graphPaths = isListShown ? files.graph.paths : paths;
  useEffect(() => {
    if (!isListShown) return undefined;
    files.store.change(() => ({ isListing: false, entries: paths.map(listed) }));
    files.fileBar.show('graph');
    return files.graph.follow();
  }, [files, isListShown]);
  return (
    <>
      {isGraphOn && <KnowledgeGraphPane practicesOn={practicesOn} patternsOn={patternsOn} nodeFilter={nodeFilter} rulesCounted={rulesCounted} rulesShownOf={(entry) => (rulesShown ? entry.rules : [])} nodes={files.nodes} tree={files.tree} session={files.session} paths={graphPaths} />}
      <ContentViewerPane page={files} />
      <NodeEditorPane nodes={files.nodes} sync={files.editorSync} />
    </>
  );
}

// A file the page lists, there to read.
const listed = (path: string): FileEntryData => ({ path, exists: true, is_changed: false, link: '', published_kind: '', published_name: '', format: '', fidelities: [], is_listed: true, is_in_changes: false, hidden_by_formats: [] });

// A tree whose nodes no practice registered views for, so no entry offers edits.
const NO_EDITING: NodeEditing = { views: new NodeGraphViews(), api: { post: async () => null }, sending: { sent: async (_drawing, send) => send(), places: new NodePlaces() }, failed: () => undefined };

// A node's source as graph.source answers it, from a fixture that names the node's place beside what the answer adds.
type SourceFixture = { node_id: string; name: string; type: string; file: string; start_line: number; end_line: number; owner: string; text: string; files: string[]; heading_folds: HeadingFoldData[]; members: NodeSourceData[]; reaches: ReachedOnData[] };
function sourced({ node_id, name, type, file, start_line, end_line, ...answer }: SourceFixture): NodeSourceData {
  return { node: { node_id, name, type, type_label: type, removal_question: '', practice: '', source: { file, start_line, end_line }, path: '', file_named_by_tools: '' }, whole_part: null, ...answer };
}

const foldMarks = vi.hoisted(() => ({
  names: [] as string[],
  scrollbar: undefined as { handleMouseWheel?: boolean; alwaysConsumeMouseWheel?: boolean } | undefined,
  wordWrap: undefined as string | undefined,
  scrollLeft: 0,
  // The fold actions run and commands triggered on the editor, in order.
  folding: [] as { command: string; args?: unknown }[],
  // The folding range providers and keybinding rules given to Monaco.
  providers: [] as { language: string; provider: { provideFoldingRanges: (model: { uri: { toString: () => string }; getLinesContent: () => string[] }) => unknown } }[],
  keybindings: [] as { keybinding: number; command: string }[],
  // The lines a closed fold hides, as Monaco keeps them while the page shows the file.
  hidden: [] as number[],
}));

// The address of the one model the fake editor holds, as Monaco names a model by its uri.
const FAKE_MODEL_URI = vi.hoisted(() => ({ toString: () => 'inmemory://model/1' }));

// Monaco's own keys, as a chord of two parts and modifiers: the fake keeps each code as a plain number.
const fakeMonaco = vi.hoisted(() => ({
  KeyMod: { CtrlCmd: 2048, Shift: 1024, Alt: 512, WinCtrl: 256, chord: (first: number, second: number) => first * 65536 + second },
  KeyCode: { KeyK: 41, KeyJ: 40, KeyL: 42, KeyM: 43, Digit0: 21, Digit1: 22, Digit2: 23, Digit3: 24, Digit4: 25, Digit5: 26, Digit6: 27, Digit7: 28, BracketLeft: 92, BracketRight: 94, F9: 66, Slash: 90, Backslash: 93, Minus: 88, Equal: 86, Period: 89, Comma: 87, Semicolon: 85 },
  languages: { registerFoldingRangeProvider: (_language: string, _provider: unknown) => undefined as unknown },
  editor: { addKeybindingRules: (_rules: unknown[]) => undefined as unknown },
}));

vi.mock('@monaco-editor/react', () => ({
  default: ({
    value,
    defaultValue,
    options,
    onMount,
  }: {
    value?: string;
    defaultValue?: string;
    options?: {
      scrollbar?: { handleMouseWheel?: boolean; alwaysConsumeMouseWheel?: boolean };
      wordWrap?: string;
      lineNumbers?: (line: number) => string;
    };
    onMount?: (editor: {
      getValue: () => string;
      setValue: (next: string) => void;
      getModel: () => { uri: { toString: () => string }; getLineCount: () => number; getLineMaxColumn: (line: number) => number };
      getDomNode: () => HTMLElement;
      getTargetAtClientPoint: () => null;
      createDecorationsCollection: (next: FakeMark[]) => {
        set: (items: FakeMark[]) => void;
        clear: () => void;
      };
      getAction: (id: string) => { run: () => Promise<void> };
      trigger: (source: string, handler: string, payload: unknown) => void;
      onDidContentSizeChange: (listener: (size: { contentHeight: number }) => void) => { dispose: () => void };
      getScrollLeft: () => number;
      addAction: (action: { id: string }) => { dispose: () => void };
      setScrollLeft: (left: number) => void;
      onMouseDown: (listener: (event: { target: { element: Element | null; position: { lineNumber: number } | null } }) => void) => { dispose: () => void };
      changeViewZones: (
        change: (accessor: { addZone: (zone: FakeZone) => string; removeZone: (id: string) => void }) => void,
      ) => void;
    }, monaco: typeof fakeMonaco) => void;
  }) => {
    const text = value ?? defaultValue ?? '';
    const host = useRef<HTMLDivElement>(null);
    type Mark = FakeMark;
    // Each decorations collection the editor made keeps its own marks, as Monaco's do; every one paints.
    const collections = useRef<Mark[][]>([]);
    const marks = { get current(): Mark[] { return collections.current.flat(); } };
    const zones = useRef<Map<string, FakeZone>>(new Map());
    const presses = useRef<((event: { target: { element: Element | null; position: { lineNumber: number } | null } }) => void)[]>([]);
    foldMarks.scrollbar = options?.scrollbar;
    foldMarks.wordWrap = options?.wordWrap;
    const paint = () => {
      const editor = host.current;
      if (!editor) {
        return;
      }
      foldMarks.names = marks.current.flatMap((item) => (item.options.glyphMarginClassName ? [item.options.glyphMarginClassName] : []));
      editor.replaceChildren();
      text.split('\n').forEach((line, index) => {
        const lineNumber = index + 1;
        const shown = options?.lineNumbers?.(lineNumber) || String(lineNumber);
        const row = document.createElement('div');
        row.dataset.line = shown;
        for (const item of marks.current) {
          if (item.range.startLineNumber === lineNumber && item.options.isWholeLine && item.options.className) {
            row.className = item.options.className;
          }
        }
        for (const item of marks.current) {
          const className = item.options.glyphMarginClassName;
          if (item.range.startLineNumber === lineNumber && className) {
            const mark = document.createElement('span');
            mark.className = className;
            row.appendChild(mark);
          }
        }
        row.dataset.editorLine = String(lineNumber);
        row.append(line);
        for (const item of marks.current) {
          // Monaco draws text added at an empty range only when the decoration says to show it collapsed.
          if (item.range.startLineNumber === lineNumber && item.options.after && item.options.showIfCollapsed) {
            const label = document.createElement('span');
            label.className = item.options.after.inlineClassName ?? '';
            label.textContent = item.options.after.content;
            row.appendChild(label);
          }
        }
        editor.appendChild(row);
        for (const zone of zones.current.values()) {
          if (zone.afterLineNumber === lineNumber) {
            zone.domNode.style.height = `${shownHeightOf(zone, text)}px`;
            editor.appendChild(zone.domNode);
          }
        }
      });
    };
    const pressed = (event: MouseEvent) => {
      const element = event.target instanceof Element ? event.target : null;
      const row = element?.closest<HTMLElement>('[data-editor-line]');
      const position = row ? { lineNumber: Number(row.dataset.editorLine) } : null;
      presses.current.forEach((listener) => listener({ target: { element, position } }));
    };
    // Monaco calls onMount once, with one editor; the fake calls it again only when its text changes.
    const mounting = useRef(onMount);
    mounting.current = onMount;
    useLayoutEffect(() => {
      mounting.current?.({
        getValue: () => text,
        setValue: () => undefined,
        getModel: () => ({ uri: FAKE_MODEL_URI, getLineCount: () => text.split('\n').length, getLineMaxColumn: (line) => (text.split('\n')[line - 1] ?? '').length + 1 }),
        getDomNode: () => host.current ?? document.body,
        getTargetAtClientPoint: () => null,
        createDecorationsCollection: (next) => {
          const index = collections.current.push(next) - 1;
          paint();
          return {
            set: (items) => {
              collections.current[index] = items;
              paint();
            },
            clear: () => {
              collections.current[index] = [];
              paint();
            },
          };
        },
        onMouseDown: (listener) => {
          presses.current.push(listener);
          return { dispose: () => (presses.current = presses.current.filter((held) => held !== listener)) };
        },
        changeViewZones: (change) => {
          change({
            addZone: (zone) => {
              const id = `zone-${zones.current.size + 1}-${zone.afterLineNumber}`;
              zones.current.set(id, zone);
              return id;
            },
            removeZone: (id) => zones.current.delete(id),
          });
          paint();
        },
        getAction: (id) => ({ run: async () => void foldMarks.folding.push({ command: id }) }),
        trigger: (_source, handler, payload) => void foldMarks.folding.push({ command: handler, args: payload }),
        onDidContentSizeChange: () => ({ dispose: () => undefined }),
        addAction: () => ({ dispose: () => undefined }),
        // A line as wide as any scroll asks, so the editor scrolls as far as it is told, never left of its start.
        getScrollLeft: () => foldMarks.scrollLeft,
        setScrollLeft: (left) => {
          foldMarks.scrollLeft = Math.max(0, left);
        },
      }, fakeMonaco);
    }, [text]);
    return <div ref={host} data-testid="source-editor" onMouseDown={(event) => pressed(event.nativeEvent)} />;
  },
}));

type FakeZone = { afterLineNumber: number; afterColumn?: number; heightInPx?: number; domNode: HTMLElement };

// The height Monaco lays a view zone out at: none while the position just after it is hidden by a closed fold. A zone
// after a line's end is followed by the next line, so a fold closed under that line hides it; a zone after a column
// before the end is followed by the rest of its own line.
function shownHeightOf(zone: FakeZone, text: string): number {
  const lastColumn = (text.split('\n')[zone.afterLineNumber - 1] ?? '').length + 1;
  const followingLine = (zone.afterColumn ?? lastColumn) >= lastColumn ? zone.afterLineNumber + 1 : zone.afterLineNumber;
  return foldMarks.hidden.includes(followingLine) ? 0 : (zone.heightInPx ?? 0);
}

type FakeMark = {
  range: { startLineNumber: number };
  options: { glyphMarginClassName?: string; className?: string; isWholeLine?: boolean; showIfCollapsed?: boolean; after?: { content: string; inlineClassName?: string } };
};

const registerText = 'register(input: Credentials) {\n  const account: AccountToken = input;\n  if (input) {\n    credentials.save();\n  }\n  credentials.notify();\n}';
const engineeringTree = {
  type: 'Practice',
  name: 'clean_engineering',
  node_id: 'practice',
  children: [
    {
      type: 'Module',
      name: 'account',
      node_id: 'module-1',
      children: [
        {
          type: 'OoadClass',
          name: 'AccountCredentials',
          node_id: 'class-1',
          children: [
            {
              type: 'Operation',
              name: 'register',
              node_id: 'op-1',
              children: [
                { type: 'Operation', name: 'save', node_id: 'save', children: [], edge: 'invokes' },
                { type: 'Operation', name: 'notify', node_id: 'notify', children: [], edge: 'invokes' },
              ],
              rules: [{ slug: 'limit-operation-parameters', status: 'passing' }],
            },
            {
              type: 'Operation',
              name: 'failure',
              node_id: 'op-failure',
              children: [],
              rules: [
                {
                  slug: 'limit-operation-parameters',
                  status: 'violating',
                  violations: [
                    {
                      rule: 'limit-operation-parameters',
                      message: "Operation 'failure' takes 4 parameters (maximum 2).",
                      location: 'register.ts',
                      line: 1,
                      end_line: 2,
                    },
                  ],
                },
              ],
            },
          ],
        },
        { type: 'OoadClass', name: 'Unused', node_id: 'class-2', children: [] },
      ],
    },
  ],
};
const domainTree = {
  type: 'Practice',
  name: 'ddd',
  node_id: 'ddd',
  children: [
    {
      type: 'BoundedContext',
      name: 'bounded context',
      node_id: 'bc',
      children: [
        {
          type: 'Aggregate',
          name: 'account-credentials',
          node_id: 'aggregate-account',
          children: [
            { type: 'EntityRoot', name: 'AccountCredentials', node_id: 'entity-account', children: [] },
          ],
        },
        {
          type: 'Aggregate',
          name: 'customer',
          node_id: 'aggregate-customer',
          children: [
            { type: 'EntityRoot', name: 'Customer', node_id: 'entity-customer', children: [] },
            { type: 'Repository', name: 'CustomerRepository', node_id: 'repo-customer', children: [] },
            { type: 'ValueObject', name: 'Address', node_id: 'vo-address', children: [] },
            { type: 'ValueObject', name: 'Identity', node_id: 'vo-identity', children: [] },
          ],
        },
      ],
    },
  ],
};
const storyText = [
  "shareStory('Create Account', () => {",
  "  scenario('Create account', ({ when, then }) => {",
  "    when('the User creates their account', async () => {",
  '      accountCredentials.register();',
  '    });',
  "    then('the account is unconfirmed', () => {",
  '      expect(accountCredentials.verified).toBe(false);',
  '    });',
  '  });',
  '});',
].join('\n');
const scenarioText = [
  "scenario('Create account', ({ when, then }) => {",
  "  when('the User creates their account', async () => {",
  '    accountCredentials.register();',
  '  });',
  "  then('the account is unconfirmed', () => {",
  '    expect(accountCredentials.verified).toBe(false);',
  '  });',
  '});',
].join('\n');
const stepText = [
  "when('the User creates their account', async () => {",
  '  accountCredentials.register();',
  '  if (input) {',
  '    accountCredentials.notify();',
  '  }',
  '});',
].join('\n');
const storiesTree = {
  type: 'Practice',
  name: 'stories',
  node_id: 'stories',
  children: [
    {
      type: 'Epic',
      name: 'Onboard',
      node_id: 'epic-1',
      path: 'onboard',
      children: [
        {
          type: 'Story',
          name: 'Create Account',
          node_id: 'story-1',
          path: 'onboard/create-account',
          children: [
            {
              type: 'Scenario',
              name: 'Create account',
              node_id: 'scenario-1',
              path: 'onboard/create-account/create-account',
              children: [{ type: 'When', name: 'when the User creates their account', node_id: 'step-1', children: [] }],
            },
          ],
        },
      ],
    },
  ],
};

const practiceTrees: Record<string, Entry> = { clean_engineering: engineeringTree, ddd: domainTree, stories: storiesTree };

const calls: { operation: string; body: Record<string, unknown>; url?: string }[] = [];
// What one test makes the server answer an operation with, in place of its fixture's answer.
const answeredInstead = new Map<string, (body: Record<string, unknown>, url?: string) => unknown>();
// The ids of the nodes each page shows open, kept as the session keeps them (OpenNodes): a branch opened naming the
// page, and the nodes opened and closed it sends, answered with each whole read made for the page.
const keptOpen = new Map<string, Set<string>>();
const openOn = (page: string) => keptOpen.get(page) ?? keptOpen.set(page, new Set()).get(page)!;

beforeEach(() => {
  hub.sync = 'parent';
  calls.length = 0;
  answeredInstead.clear();
  keptOpen.clear();
  foldMarks.names = [];
  foldMarks.scrollbar = undefined;
  foldMarks.folding = [];
  foldMarks.hidden = [];
  fakeMonaco.languages.registerFoldingRangeProvider = (language, provider) => foldMarks.providers.push({ language, provider: provider as (typeof foldMarks.providers)[number]['provider'] });
  fakeMonaco.editor.addKeybindingRules = (rules) => foldMarks.keybindings.push(...(rules as { keybinding: number; command: string }[]));
  window.localStorage.clear();
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init?: RequestInit) => {
      const operation = operationOf(url, init);
      const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {};
      calls.push({ operation, body, url: String(url) });
      const instead = answeredInstead.get(operation);
      const payload = instead ? await instead(body, String(url)) : await answer(operation, body, String(url));
      const serialized = JSON.stringify(payload);
      return {
        ok: true,
        text: async () => serialized,
        json: async () => payload,
      };
    }),
  );
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it('should leave every practice collapsed until it is opened', async () => {
  const user = userEvent.setup();
  await openPane(user);
  expect(screen.queryByText('account')).toBeNull();
  await expand(user, 'clean_engineering');
  expect(screen.getByText('account')).toBeTruthy();
  expect(screen.queryByText('AccountCredentials')).toBeNull();
});

// A node's mark is named by the label Python sends with it, as its practice reads the type.
it('should mark a class by the label Python sends with its type', async () => {
  const user = userEvent.setup();
  await openPane(user);
  await expand(user, 'clean_engineering');
  await expand(user, 'account');
  const row = screen.getByText('AccountCredentials').closest('button')!;
  expect(row.querySelector('.kind-mark')?.getAttribute('aria-label')).toBe('Class');
});

it('should read the entries a closed entry left out when it is opened', async () => {
  const user = userEvent.setup();
  await openPane(user);
  await expand(user, 'clean_engineering');
  await expand(user, 'account');
  expect(calls.filter((call) => call.operation === 'graph_branch').map((call) => call.body.node_id)).toEqual(['module-1']);
});

it('should show the customer aggregate with its entity, repository, and value objects', async () => {
  const user = userEvent.setup();
  await openPane(user);
  await expand(user, 'ddd');
  await expand(user, 'bounded context');
  await expand(user, 'customer');
  const aggregate = document.querySelector('[data-node-id="aggregate-customer"]');
  expect(aggregate).toBeTruthy();
  expect(within(aggregate as HTMLElement).getByText('Customer')).toBeTruthy();
  expect(within(aggregate as HTMLElement).getByText('CustomerRepository')).toBeTruthy();
  expect(within(aggregate as HTMLElement).getByText('Address')).toBeTruthy();
  expect(within(aggregate as HTMLElement).getByText('Identity')).toBeTruthy();
});

it('should list every invoke under an operation', async () => {
  const user = userEvent.setup();
  await openPane(user);
  await expand(user, 'clean_engineering');
  await expand(user, 'account');
  await expand(user, 'AccountCredentials');
  await expand(user, 'register');
  const invokes = document.querySelector('[data-relation="invokes"]');
  await expand(user, 'invokes');
  expect(invokes).toBeTruthy();
  expect(within(invokes as HTMLElement).getByText('save')).toBeTruthy();
  expect(within(invokes as HTMLElement).getByText('notify')).toBeTruthy();
});

const rowOf = (editor: HTMLElement, text: string) =>
  Array.from(editor.querySelectorAll<HTMLElement>('[data-line]')).find((row) => row.textContent?.includes(text));

function press(target: Element | null | undefined): void {
  if (!target) throw new Error('nothing to press');
  act(() => void target.dispatchEvent(new MouseEvent('mousedown', { bubbles: true })));
}

async function openRegister(user: UserEvent): Promise<HTMLElement> {
  await openPane(user);
  await expand(user, 'clean_engineering');
  await expand(user, 'account');
  await expand(user, 'AccountCredentials');
  await user.click(screen.getByText('register'));
  return screen.findByTestId('source-editor');
}

it('should label each call and class the code reaches, their lines closed', async () => {
  const user = userEvent.setup();
  const editor = await openRegister(user);
  await waitFor(() => expect(rowOf(editor, 'credentials.save()')?.querySelector('.callout-label')?.textContent).toBe(' ▸ Credentials.save'));
  expect(rowOf(editor, 'const account: AccountToken')?.querySelector('.callout-label')?.textContent).toBe(' ▸ AccountToken');
  expect(editor.querySelector('.callout-section')).toBeNull();
  expect(editor.textContent).not.toContain('only-in-class-body');
  expect(foldMarks.scrollbar).toMatchObject({ handleMouseWheel: false, alwaysConsumeMouseWheel: false });
});

it('should open a call in place with its label hidden, shaded once, and bring the label back when closed', async () => {
  const user = userEvent.setup();
  const editor = await openRegister(user);
  await waitFor(() => expect(rowOf(editor, 'credentials.save()')?.querySelector('.callout-mark')).toBeTruthy());
  press(rowOf(editor, 'credentials.save()')?.querySelector('.callout-mark'));
  await waitFor(() => expect(editor.querySelectorAll('.callout-section')).toHaveLength(1));
  const lines = Array.from(editor.querySelectorAll('.callout-section .callout-text')).map((row) => row.textContent);
  expect([lines, rowOf(editor, 'credentials.save()')?.querySelector('.callout-label')]).toEqual([['save() {', '  this.notify();', '}'], null]);
  press(rowOf(editor, 'credentials.save()')?.querySelector('.callout-mark'));
  await waitFor(() => expect(editor.querySelector('.callout-section')).toBeNull());
  expect(rowOf(editor, 'credentials.save()')?.querySelector('.callout-label')).toBeTruthy();
});

it('should open a call inside an open call, one shade deeper', async () => {
  const user = userEvent.setup();
  const editor = await openRegister(user);
  await waitFor(() => expect(rowOf(editor, 'credentials.save()')?.querySelector('.callout-mark')).toBeTruthy());
  press(rowOf(editor, 'credentials.save()')?.querySelector('.callout-mark'));
  await waitFor(() => expect(editor.querySelector('.callout-inner-mark')).toBeTruthy());
  press(editor.querySelector('.callout-inner-mark'));
  await waitFor(() => expect(editor.querySelector('.callout-section .callout-section')?.textContent).toBe('notify() {  sent();}'));
});

it('should open a call inside a method whose own block is still folded at its full height', async () => {
  const text = 'class AppServer:\n    def restart(self) -> bool:\n        if not self.stop():\n            return False\n        return True\n\n    def stop(self) -> bool:\n        return True';
  const member = (node_id: string, name: string, owner: string, start_line: number, end_line: number, reaches: ReachedOnData[] = []): NodeSourceData => sourced({ node_id, name, owner, type: owner ? 'Operation' : 'OoadClass', file: 'app.py', start_line, end_line, text: text.split('\n').slice(start_line - 1, end_line).join('\n'), files: [], heading_folds: [], members: [], reaches });
  const appServer = { ...member('app-server', 'AppServer', '', 1, 8, [{ edge: { kind: 'invokes', display: 'relationship', parent: '', child: 'stop', facts: {} }, line: 3 }]), members: [member('app-server', 'AppServer', '', 1, 8), member('restart', 'restart', 'AppServer', 2, 5, [{ edge: { kind: 'invokes', display: 'relationship', parent: '', child: 'stop', facts: {} }, line: 3 }]), member('stop', 'stop', 'AppServer', 7, 8)] };
  foldMarks.hidden = [4];
  render(<SourceView source={appServer} violation={null} rules={[]} activeRule="" language="python" />);
  const editor = await screen.findByTestId('source-editor');
  await waitFor(() => expect(rowOf(editor, 'if not self.stop()')?.querySelector('.callout-mark')).toBeTruthy());
  press(rowOf(editor, 'if not self.stop()')?.querySelector('.callout-mark'));
  await waitFor(() => expect(editor.querySelector('.callout-section')?.textContent).toContain('def stop(self) -> bool:'));
  expect(editor.querySelector<HTMLElement>('.callout-block')?.style.height).toBe('40px');
});

it('should open a class only on the line the graph reaches it, never where a comment or a docstring names it', async () => {
  const app = sourced({ node_id: 'class-app', name: 'App', type: 'OoadClass', owner: '', text: 'class App:\n    pass', file: 'app.py', start_line: 1, end_line: 2, files: [], heading_folds: [], members: [], reaches: [] });
  const story = sourced({ ...longLineFixture, node_id: 'story', file: 'explore.story.shared.py', text: '"""Explore Graph In Files App."""\n# App opens here\napp = App()', members: [app], reaches: [{ edge: { kind: 'dependsOn', display: 'relationship', parent: '', child: 'class-app', facts: {} }, line: 3 }] });
  render(<SourceView source={story} violation={null} rules={[]} activeRule="" />);
  const editor = await screen.findByTestId('source-editor');
  await waitFor(() => expect(rowOf(editor, 'app = App()')?.querySelector('.callout-label')).toBeTruthy());
  expect([rowOf(editor, 'Explore Graph')?.querySelector('.callout-label'), rowOf(editor, '# App opens')?.querySelector('.callout-label')]).toEqual([null, null]);
});

it('should number a step from its line in the file', async () => {
  render(
    <SourceView
      source={sourced({
        node_id: 'when-load',
        name: 'when My Paradise loads the customer',
        type: 'When',
        file: 'create_customer.story.shared.ts',
        text: "    when('My Paradise loads the customer', async () => {\n      customer = await ctx.customerRepository.load(accountCredentials);\n    });",
        start_line: 93,
        end_line: 95,
        owner: '',
        files: [], heading_folds: [], members: [], reaches: [],
      })}
      violation={null}
      rules={[]}
      activeRule=""
    />,
  );
  const editor = await screen.findByTestId('source-editor');
  expect(rowOf(editor, 'loads the customer')?.dataset.line).toBe('93');
  expect(editor.textContent).not.toContain("then('the result");
});

const longLineFixture: SourceFixture = {
  node_id: 'order',
  name: 'Order',
  type: 'OoadClass',
  file: 'order.py',
  text: `class Order:
    def place(self, cart: Cart) -> Order:
        raise EmptyCartError(cart.id, "${'a cart needs one item to be placed '.repeat(6)}")`,
  start_line: 1,
  end_line: 3,
  owner: '',
  files: [], heading_folds: [], members: [] as NodeSourceData[], reaches: [],
};
const longLine = sourced(longLineFixture);

function turnWheel(editor: HTMLElement, wheel: WheelEventInit): WheelEvent {
  const event = new WheelEvent('wheel', { bubbles: true, cancelable: true, ...wheel });
  editor.dispatchEvent(event);
  return event;
}

it('should scroll a long line sideways when the wheel turns with shift held', async () => {
  foldMarks.scrollLeft = 0;
  render(<SourceView source={longLine} violation={null} rules={[]} activeRule="" />);
  const editor = await screen.findByTestId('source-editor');
  const wheel = turnWheel(editor, { deltaY: 120, shiftKey: true });
  expect([foldMarks.scrollLeft, wheel.defaultPrevented]).toEqual([120, true]);
});

it('should scroll a long line sideways when the Person swipes sideways', async () => {
  foldMarks.scrollLeft = 0;
  render(<SourceView source={longLine} violation={null} rules={[]} activeRule="" />);
  const editor = await screen.findByTestId('source-editor');
  turnWheel(editor, { deltaX: 80, deltaY: 4 });
  expect(foldMarks.scrollLeft).toBe(80);
});

it('should leave the wheel without shift to the page', async () => {
  foldMarks.scrollLeft = 0;
  render(<SourceView source={longLine} violation={null} rules={[]} activeRule="" />);
  const editor = await screen.findByTestId('source-editor');
  const wheel = turnWheel(editor, { deltaY: 120 });
  expect([foldMarks.scrollLeft, wheel.defaultPrevented]).toEqual([0, false]);
});

// The Content Viewer's pane scrolls the source, which is as tall as its lines: the wheel and the touchpad reach the pane
// only while nothing between them holds the scroll, as the Knowledge Graph's own .panel does with its overscroll
// contained (the person, 2026-12-16: "Content Viewer can't scroll with keyboard or touchpad").
it('should wrap the source in no Knowledge Graph panel, whose contained scroll keeps the wheel and the touchpad from the pane', async () => {
  render(<SourceView source={longLine} violation={null} rules={[]} activeRule="" />);
  await screen.findByTestId('source-editor');
  expect(screen.getByTestId('source-file').closest('.panel')).toBeNull();
});

// A pane around the source that scrolls, as the Content Viewer does, with its height and how far it is scrolled.
function scrollingPane(height: number): HTMLElement {
  const pane = document.createElement('div');
  pane.className = 'file-pane';
  pane.style.overflowY = 'auto';
  Object.defineProperty(pane, 'clientHeight', { value: height });
  Object.defineProperty(pane, 'scrollHeight', { value: height * 10 });
  pane.scrollTop = 0;
  pane.scrollBy = ((options: ScrollToOptions) => { pane.scrollTop += options.top ?? 0; }) as typeof pane.scrollBy;
  document.body.append(pane);
  return pane;
}

it.each([
  ['PageDown', 900],
  ['ArrowDown', 40],
])('should scroll the pane around the source with %s pressed in the source', async (key, scrolled) => {
  const pane = scrollingPane(1000);
  render(<SourceView source={longLine} violation={null} rules={[]} activeRule="" />, { container: pane });
  const editor = await screen.findByTestId('source-editor');
  const pressed = fireEvent.keyDown(editor, { key });
  expect([pane.scrollTop, pressed]).toEqual([scrolled, false]);
  pane.remove();
});

it('should leave a key with shift held to the source, which selects with it', async () => {
  const pane = scrollingPane(1000);
  render(<SourceView source={longLine} violation={null} rules={[]} activeRule="" />, { container: pane });
  const editor = await screen.findByTestId('source-editor');
  fireEvent.keyDown(editor, { key: 'PageDown', shiftKey: true });
  expect(pane.scrollTop).toBe(0);
  pane.remove();
});

it('should leave long lines unwrapped until the page asks to wrap them', async () => {
  render(<SourceView source={longLine} violation={null} rules={[]} activeRule="" />);
  await screen.findByTestId('source-editor');
  expect(foldMarks.wordWrap).toBe('off');
});

it('should wrap long lines when the page asks', async () => {
  render(<SourceView source={longLine} violation={null} rules={[]} activeRule="" wordWrap />);
  await screen.findByTestId('source-editor');
  expect(foldMarks.wordWrap).toBe('on');
});

const storyMapFixture: SourceFixture = {
  node_id: '.context/story-map.md',
  name: 'story-map.md',
  type: 'File',
  file: '.context/story-map.md',
  text: '# Story Map\n\n(E) Manage Tickets\n    (S) Person --> [Delete Ticket](../story_tests/remove_tickets_story.test.md#story-delete-ticket)',
  start_line: 1,
  end_line: 4,
  owner: '',
  files: [], heading_folds: [], members: [], reaches: [],
};
const storyMap = sourced(storyMapFixture);
const deleteTicketScenarios: SourceCallout = {
  id: 'story_tests/remove_tickets_story.test.md:3',
  kind: 'section',
  line: 4,
  title: 'Delete Ticket',
  path: 'story_tests/remove_tickets_story.test.md',
  startLine: 3,
  endLine: 9,
  text: '## Story: Delete Ticket\n\n#### Scenario: a ticket is deleted\n\n*Given* a ticket on the board\n*When* the Person deletes it\n*Then* the board no longer shows it',
};

it('should mark and label a line whose link opens another file, its section closed', async () => {
  render(<SourceView source={storyMap} violation={null} rules={[]} activeRule="" language="markdown" keepGlyphMargin callouts={[deleteTicketScenarios]} />);
  const editor = await screen.findByTestId('source-editor');
  await waitFor(() => expect(editor.querySelector('[data-line="4"] .callout-mark')).toBeTruthy());
  expect([editor.querySelector('[data-line="4"] .callout-label')?.textContent, editor.querySelector('.callout-section')]).toEqual([' ▸ Delete Ticket', null]);
});

it('should open the linked section under its line in place of its label, naming its file only in its tooltip', async () => {
  render(<SourceView source={storyMap} violation={null} rules={[]} activeRule="" language="markdown" keepGlyphMargin callouts={[deleteTicketScenarios]} />);
  const editor = await screen.findByTestId('source-editor');
  await waitFor(() => expect(editor.querySelector('.callout-mark')).toBeTruthy());
  press(editor.querySelector('[data-line="4"] .callout-label'));
  await waitFor(() => expect(editor.querySelector('.callout-section')).toBeTruthy());
  const section = editor.querySelector<HTMLElement>('.callout-section');
  const lines = Array.from(section?.querySelectorAll('.callout-text') ?? []).map((row) => row.textContent);
  expect([lines, section?.title, editor.querySelector('.callout-label')]).toEqual([deleteTicketScenarios.text.split('\n'), 'Delete Ticket: story_tests/remove_tickets_story.test.md lines 3 to 9', null]);
});

it('should close the linked section and bring its label back when its mark is pressed again', async () => {
  render(<SourceView source={storyMap} violation={null} rules={[]} activeRule="" language="markdown" keepGlyphMargin callouts={[deleteTicketScenarios]} />);
  const editor = await screen.findByTestId('source-editor');
  await waitFor(() => expect(editor.querySelector('.callout-mark')).toBeTruthy());
  press(editor.querySelector('[data-line="4"] .callout-mark'));
  await waitFor(() => expect(editor.querySelector('.callout-section')).toBeTruthy());
  press(editor.querySelector('[data-line="4"] .callout-mark'));
  await waitFor(() => expect(editor.querySelector('.callout-section')).toBeNull());
  expect(editor.querySelector('[data-line="4"] .callout-label')).toBeTruthy();
});

function markedLines(editor: HTMLElement): string[] {
  return Array.from(editor.querySelectorAll<HTMLElement>('[data-line].selected-lines')).map((row) => row.dataset.line ?? '');
}

it('should mark the lines of the node the page asks to show', async () => {
  render(<SourceView source={longLine} violation={null} rules={[]} activeRule="" openAround={[{ start: 2, end: 3 }]} />);
  const editor = await screen.findByTestId('source-editor');
  await waitFor(() => expect(markedLines(editor)).toEqual(['2', '3']));
});

it('should mark no lines for a node that covers the whole file', async () => {
  render(<SourceView source={longLine} violation={null} rules={[]} activeRule="" openAround={[{ start: 1, end: 3 }]} />);
  const editor = await screen.findByTestId('source-editor');
  await screen.findAllByText(/class Order/);
  expect(markedLines(editor)).toEqual([]);
});

it("should fold everything with Monaco's Fold All, then unfold every fold around the lines asked to show", async () => {
  render(<SourceView source={longLine} violation={null} rules={[]} activeRule="" openAround={[{ start: 2, end: 3 }]} />);
  await screen.findByTestId('source-editor');
  await waitFor(() =>
    expect(foldMarks.folding).toEqual([{ command: 'editor.foldAll' }, { command: 'editor.unfold', args: { selectionLines: [1], direction: 'up', levels: 100 } }]),
  );
});

it('should leave the folds as the person left them when no lines are asked to show', async () => {
  render(<SourceView source={longLine} violation={null} rules={[]} activeRule="" />);
  await screen.findByTestId('source-editor');
  expect(foldMarks.folding).toEqual([]);
});

// The heading folds a markdown source holds are the session's (harness/graph/explorer.py NodeSource.heading_folds), read
// as every reader of markdown reads headings; the source view folds by them, numbered as the editor's lines.
it('should fold markdown by the heading folds its source holds, from the line the source starts on', async () => {
  const scenarios = sourced({ ...storyMapFixture, file: 'story_tests/remove_tickets_story.test.md', start_line: 3, end_line: 9, heading_folds: [{ anchor: 'story-delete-ticket', start_line: 3, end_line: 9 }, { anchor: 'scenario-a-ticket-is-deleted', start_line: 5, end_line: 9 }] });
  render(<SourceView source={scenarios} violation={null} rules={[]} activeRule="" language="markdown" />);
  await screen.findByTestId('source-editor');
  const markdown = foldMarks.providers.find((each) => each.language === 'markdown');
  expect(markdown?.provider.provideFoldingRanges({ uri: FAKE_MODEL_URI, getLinesContent: () => [] })).toEqual([
    { start: 1, end: 7 },
    { start: 3, end: 7 },
  ]);
});

const monacoApi = fakeMonaco as unknown as Monaco;
const chordOf = (first: number, second: number) => fakeMonaco.KeyMod.chord(fakeMonaco.KeyMod.CtrlCmd | first, fakeMonaco.KeyMod.CtrlCmd | second);

it("should bind VS Code's fold chords when no keybindings file says otherwise", () => {
  foldMarks.keybindings = [];
  FoldKeys.VS_CODE.bindIn(monacoApi);
  expect(foldMarks.keybindings).toContainEqual({ keybinding: chordOf(fakeMonaco.KeyCode.KeyK, fakeMonaco.KeyCode.Digit0), command: 'editor.foldAll' });
});

it('should bind the key a keybindings file gives a fold command in place of VS Code', () => {
  foldMarks.keybindings = [];
  const keys = FoldKeys.from('[{ "key": "ctrl+m ctrl+m", "command": "editor.toggleFold" }]').bindIn(monacoApi);
  const toggles = foldMarks.keybindings.filter((rule) => rule.command === 'editor.toggleFold');
  expect([keys.problem, toggles]).toEqual(['', [{ keybinding: chordOf(fakeMonaco.KeyCode.KeyM, fakeMonaco.KeyCode.KeyM), command: 'editor.toggleFold' }]]);
});

it("should keep VS Code's keys and say why when a keybindings file is no list of fold commands", () => {
  const keys = [FoldKeys.from('{ "editor.foldAll": "ctrl+m" }'), FoldKeys.from('[{ "key": "ctrl+m", "command": "workbench.action.quit" }]'), FoldKeys.from('[{')];
  expect(keys.map((each) => [each.keys === VS_CODE_FOLD_KEYS, each.problem.length > 0])).toEqual([
    [true, true],
    [true, true],
    [true, true],
  ]);
});

it('should bind a key with shift, and a function key, as a keybindings file writes them', () => {
  foldMarks.keybindings = [];
  FoldKeys.from('[{ "key": "f9", "command": "editor.toggleFold" }]').bindIn(monacoApi);
  expect(foldMarks.keybindings).toEqual(expect.arrayContaining([
    { keybinding: fakeMonaco.KeyMod.CtrlCmd | fakeMonaco.KeyMod.Shift | fakeMonaco.KeyCode.BracketLeft, command: 'editor.fold' },
    { keybinding: fakeMonaco.KeyCode.F9, command: 'editor.toggleFold' },
  ]));
});

it("should keep VS Code's keys and say why when a keybindings file names a key Monaco has none for", () => {
  const keys = FoldKeys.from('[{ "key": "hyper+q", "command": "editor.foldAll" }]').bindIn(monacoApi);
  expect([keys.keys, keys.problem]).toEqual([VS_CODE_FOLD_KEYS, 'no key Monaco knows in {"key":"hyper+q","command":"editor.foldAll"}']);
});

it("should open the calls of a step in place", async () => {
  const user = userEvent.setup();
  await openPane(user);
  await expand(user, 'stories');
  await expand(user, 'Onboard');
  await expand(user, 'Create Account');
  await expand(user, 'Create account');
  await user.click(screen.getByText('when the User creates their account'));
  const editor = await screen.findByTestId('source-editor');
  await waitFor(() => expect(rowOf(editor, 'accountCredentials.register()')?.querySelector('.callout-label')?.textContent).toBe(' ▸ AccountCredentials.register'));
});

it("should load the open session's graph as it opens and show its classes", async () => {
  const user = userEvent.setup();
  await openPane(user);
  await expand(user, 'clean_engineering');
  await expand(user, 'account');
  expect(screen.getByText('AccountCredentials')).toBeTruthy();
  // The graph's reads alone: each pane's window asks its id (new_window_id) whenever it starts, and the nodes opened are
  // kept for the page once the person pauses (graph_nodes_shown), neither a read of the graph.
  const notReads = ['progress', 'since_each', 'graph_changes_after', 'new_window_id', 'graph_nodes_shown', ...WINDOW_OPERATIONS];
  expect(calls.map((call) => call.operation).filter((operation) => !notReads.includes(operation))).toEqual([
    'graph_trees',
    'graph_branch',
  ]);
});

// The person, 2026-12-17: "fix errors SHOULD NOT DISPLAY IN KG OR ANY OF THE UI you need to notify the icon on the panel".
it("should send the backend traceback to the page's failures instead of loading forever, drawing none in the pane", async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init?: RequestInit) => {
      const operation = operationOf(url, init);
      const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {};
      calls.push({ operation, body });
      if (operation === 'graph_trees') {
        const payload = {
          error: 'No working copy for stories.',
          diagnosis:
            'I just encountered an error doing graph_trees on C:\\repo. Please diagnose and fix.\n\nTraceback (most recent call last):\n  File "host.py", line 1, in handle\nQueryFailure: missing',
        };
        const serialized = JSON.stringify(payload);
        return { ok: false, text: async () => serialized, json: async () => payload };
      }
      const payload = answer(operation, body);
      const serialized = JSON.stringify(payload);
      return { ok: true, text: async () => serialized, json: async () => payload };
    }),
  );
  render(<PanesOfPage />);
  await waitFor(() => expect(failures.shown.some((shown) => shown.failure.includes('Traceback (most recent call last)'))).toBe(true));
  expect([document.body.textContent?.includes('Traceback'), screen.queryByTestId('extraction-progress')]).toEqual([false, null]);
});

it('should draw no theme toggle, the guidance panel having the one', async () => {
  render(<PanesOfPage />);
  await screen.findByRole('button', { name: 'Expand clean_engineering' });
  expect(screen.queryByRole('group', { name: 'Theme' })).toBeNull();
  expect(screen.queryByRole('button', { name: /look$/ })).toBeNull();
});

// The person, 2026-12-16: the wordmark "belongs on the panel top right", so the pane draws none.
it('should draw no abd.works wordmark of its own', async () => {
  render(<PanesOfPage />);
  await screen.findByRole('button', { name: 'Expand clean_engineering' });
  expect([screen.queryAllByRole('link', { name: /abd\.works/ }).length, screen.queryAllByText(/knowledge graph/i, { selector: '.page-hero-label' }).length]).toEqual([0, 0]);
});

it('should force a reload from the top right of the page', async () => {
  const user = userEvent.setup();
  render(<PanesOfPage />);
  await screen.findByRole('button', { name: 'Expand clean_engineering' });
  calls.length = 0;
  await user.click(screen.getByRole('button', { name: 'Force reload' }));
  await waitFor(() =>
    expect(calls.some((call) => call.operation === 'graph_trees')).toBe(true),
  );
});

// Defect Flick-2 (card 856bbf716d8c): React.StrictMode runs each effect twice as the page opens,
// and the page read the whole graph twice.
it('should load the graph once when the pane opens in StrictMode', async () => {
  render(
    <StrictMode>
      <PanesOfPage />
    </StrictMode>,
  );
  await screen.findByRole('button', { name: 'Expand clean_engineering' });
  expect(calls.filter((call) => call.operation === 'graph_trees').length).toBe(1);
});

it('should draw no source of its own, the Content Viewer waiting for a node or a file', () => {
  render(<PanesOfPage />);
  expect([screen.queryByTestId('source-file'), screen.getByText('Choose a file.').closest('.content-viewer') !== null]).toEqual([null, true]);
});

it('should show a passing rule and a violating rule under the operation', async () => {
  const user = userEvent.setup();
  await openPane(user);
  await expand(user, 'clean_engineering');
  await expand(user, 'account');
  await expand(user, 'AccountCredentials');
  await expand(user, 'register');
  await user.click(screen.getAllByTestId('tree-expand-rules')[0]);
  const passing = document.querySelector('.rule-status.passing');
  expect(passing?.textContent).toContain('limit-operation-parameters');
  await expand(user, 'failure');
  const rules = screen.getAllByTestId('tree-expand-rules');
  await user.click(rules[rules.length - 1]);
  const violating = document.querySelector('.rule-status.violating');
  expect(violating?.textContent).toContain('limit-operation-parameters');
});

it("should show no rule and mark no node violating while the guidance panel's Rules is off", async () => {
  const user = userEvent.setup();
  render(<PanesOfPage rulesShown={false} />);
  await screen.findByRole('button', { name: 'Expand clean_engineering' });
  await expand(user, 'clean_engineering');
  await expand(user, 'account');
  await expand(user, 'AccountCredentials');
  await expand(user, 'failure');
  expect([screen.queryAllByTestId('tree-expand-rules'), document.querySelectorAll('.tree-violating').length]).toEqual([[], 0]);
});

it('should expose the violation message when hovering a violating rule', async () => {
  const user = userEvent.setup();
  await openPane(user);
  await expand(user, 'clean_engineering');
  await expand(user, 'account');
  await expand(user, 'AccountCredentials');
  await expand(user, 'failure');
  await user.click(screen.getByTestId('tree-expand-rules'));
  expect(screen.getByTestId('tree-violation-rule').getAttribute('title')).toBe(
    "Operation 'failure' takes 4 parameters (maximum 2).",
  );
});

it('should show the violation banner, highlight the source, and say Fix this one was not sent with no chat to send it to', async () => {
  // FixSending.send refuses a message while no chat is chosen for messages.
  answeredInstead.set('send', () => Promise.reject(new Error(NO_CHAT_CHOSEN)));
  const user = userEvent.setup();
  await openPane(user);
  await expand(user, 'clean_engineering');
  await expand(user, 'account');
  await expand(user, 'AccountCredentials');
  await expand(user, 'failure');
  await user.click(screen.getByTestId('tree-expand-rules'));
  await user.click(screen.getByTestId('tree-violation-rule'));
  const banner = await screen.findByTestId('violation-banner');
  expect(banner.textContent).toContain('limit-operation-parameters');
  expect(banner.textContent).toContain('takes 4 parameters (maximum 2)');
  expect(calls.some((call) => call.operation === 'graph_source' && call.body.node_id === 'op-failure')).toBe(true);
  const listed = await screen.findByTestId('source-rules');
  expect(listed.textContent).toContain('limit-operation-parameters');
  const editor = await screen.findByTestId('source-editor');
  await waitFor(() => expect(editor.querySelector('.violation-highlight')).toBeTruthy());
  await user.click(screen.getByTestId('violation-fix-one'));
  expect((await screen.findByTestId('violation-fix-one-outcome')).textContent).toBe('Not sent');
});

// Fix this one hands the page the broken place to fix, which Python writes the words of, and shows on the banner what the
// page answered.
it('should hand Fix this one the rule, the place, its node, and its lines, and show that it was sent', async () => {
  const one = vi.fn().mockResolvedValue({ isSent: true, words: 'Sent to chat' });
  const user = userEvent.setup();
  const place = { message: "Operation 'failure' takes 4 parameters (maximum 2).", startLine: 2, endLine: 3 };
  render(<SourceView source={longLine} violation={{ rule: 'limit-operation-parameters', places: [place] }} rules={[]} activeRule="" fixes={{ one }} />);
  await user.click(screen.getByTestId('violation-fix-one'));
  expect(one).toHaveBeenCalledWith({ rule: 'limit-operation-parameters', place, nodeId: longLine.node.node_id, startLine: 2, endLine: 3 });
  const outcome = await screen.findByTestId('violation-fix-one-outcome');
  expect(outcome.textContent).toBe('Sent to chat');
  expect(outcome.className).toContain('is-sent');
});

it('should show that Fix this one was not sent when the page answers so', async () => {
  const user = userEvent.setup();
  const violation = { rule: 'limit-operation-parameters', places: [{ message: 'Too many parameters.', startLine: 2, endLine: 3 }] };
  render(<SourceView source={longLine} violation={violation} rules={[]} activeRule="" fixes={{ one: async () => ({ isSent: false, words: 'Not sent' }) }} />);
  await user.click(screen.getByTestId('violation-fix-one'));
  const outcome = await screen.findByTestId('violation-fix-one-outcome');
  expect(outcome.textContent).toBe('Not sent');
  expect(outcome.className).toContain('is-failed');
});

describe('a broken rule at two places, on a page that fixes a whole rule', () => {
  const violation = { rule: 'limit-operation-parameters', places: [{ message: 'First.', startLine: 1, endLine: 1 }, { message: 'Second.', startLine: 2, endLine: 3 }] };

  it('should offer Fix this one on each place', () => {
    render(<SourceView source={longLine} violation={violation} rules={[]} activeRule="" fixes={{ one: vi.fn(), rule: vi.fn() }} />);
    expect(screen.getAllByTestId('violation-fix-one')).toHaveLength(2);
  });

  it('should hand Fix this one the place it was pressed on', async () => {
    const one = vi.fn().mockResolvedValue({ isSent: true, words: 'Sent to chat' });
    const user = userEvent.setup();
    render(<SourceView source={longLine} violation={violation} rules={[]} activeRule="" fixes={{ one, rule: vi.fn() }} />);
    await user.click(screen.getAllByTestId('violation-fix-one')[1]!);
    expect(one).toHaveBeenCalledWith(expect.objectContaining({ place: violation.places[1], startLine: 2, endLine: 3 }));
  });

  it('should hand Fix rule the rule', async () => {
    const rule = vi.fn().mockResolvedValue({ isSent: true, words: 'Sent to chat' });
    const user = userEvent.setup();
    render(<SourceView source={longLine} violation={violation} rules={[]} activeRule="" fixes={{ one: vi.fn(), rule }} />);
    await user.click(screen.getByTestId('violation-fix-rule'));
    expect(rule).toHaveBeenCalledWith('limit-operation-parameters');
  });
});

it('should show invokes, observes, and demonstrates on a step', async () => {
  const user = userEvent.setup();
  const step = {
    type: 'When',
    name: 'when the User enters valid account credentials',
    node_id: 'step-valid',
    children: [
      { type: 'Operation', name: 'register', node_id: 'op-register', children: [], edge: 'invokes' },
      {
        type: 'Example',
        name: 'unverifiedAccountCredentials',
        node_id: 'example-unverified',
        edge: 'observes',
        children: [{ type: 'OoadClass', name: 'AccountCredentials', node_id: 'class-account', children: [], edge: 'demonstrates' }],
      },
    ],
  };
  render(<PagelessGraphView trees={new ExplorerTrees([sent(step as Entry)] as ExplorerEntryData[])} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(entry) => entry.rules} onSelect={() => undefined} editing={NO_EDITING} />);
  await user.click(screen.getByRole('button', { name: 'Expand when the User enters valid account credentials' }));
  expect(document.querySelector('[data-relation="invokes"]')).toBeTruthy();
  expect(document.querySelector('[data-relation="observes"]')).toBeTruthy();
  await user.click(screen.getByRole('button', { name: 'Expand observes' }));
  await user.click(screen.getByRole('button', { name: 'Expand unverifiedAccountCredentials' }));
  expect(document.querySelector('[data-relation="demonstrates"]')).toBeTruthy();
  await user.click(screen.getByRole('button', { name: 'Expand demonstrates' }));
  expect(document.querySelector('[data-node-id="class-account"]')).toBeTruthy();
});

// A node's metrics are its own facts, sent with its entry: the tree shows them in one metrics row a person opens.
it("should show a node's metrics, each as the graph says it, under a metrics row", async () => {
  const user = userEvent.setup();
  const total = sent({ type: 'Operation', name: 'total', node_id: 'op-total', children: [] }) as ExplorerEntryData;
  const measured = { ...total, metrics: [{ name: 'lines', label: 'lines in a function', value: 62, limit: 50, least: false, is_past_limit: true, said: 'lines in a function: 62, limit 50, past the limit' }] };
  render(<PagelessGraphView trees={new ExplorerTrees([measured])} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(entry) => entry.rules} onSelect={() => undefined} editing={NO_EDITING} />);
  await user.click(screen.getByRole('button', { name: 'Expand total' }));
  await user.click(screen.getByRole('button', { name: 'Expand metrics' }));
  expect(screen.getByText('lines in a function: 62, limit 50, past the limit')).toBeTruthy();
});

it('should show each load step while the graph is loading', async () => {
  let polled = 0;
  let release: (value: unknown) => void = () => undefined;
  const gate = new Promise((resolve) => {
    release = resolve;
  });
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init?: RequestInit) => {
      const operation = operationOf(url, init);
      const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {};
      calls.push({ operation, body });
      if (operation === 'graph_trees') {
        await gate;
      }
      if (operation === 'progress') {
        const steps = ['Reading classes', 'Recording stories'];
        const payload = [{ tool: 'session.graph_trees', message: steps[Math.min(polled++, steps.length - 1)] }];
        const serialized = JSON.stringify(payload);
        return { ok: true, text: async () => serialized, json: async () => payload };
      }
      const payload = answer(operation, body);
      const serialized = JSON.stringify(payload);
      return { ok: true, text: async () => serialized, json: async () => payload };
    }),
  );
  render(<PanesOfPage />);
  const log = await screen.findByTestId('loading-log');
  expect(log.textContent).toContain('Reading classes');
  await waitFor(() => expect(log.textContent).toContain('Recording stories'));
  expect(screen.getByTestId('extraction-progress').textContent).toContain('Recording stories');
  release(undefined);
  await screen.findByRole('button', { name: 'Expand clean_engineering' });
});

// The person, 2026-12-16, on the log filling the top of the pane above the stories tree: "can we put the display log
// below the graph?"
// The pane's own actions sit in its header beside its title, as every pane's do (the person, 2026-12-16: "KG looks
// weird next to the other: force reload top"), and its body holds the tree alone.
describe("the Knowledge Graph's pane header", () => {
  async function drawnInPane(): Promise<{ head: HTMLElement; body: HTMLElement }> {
    render(
      <PaneView pane={{ kind: 'knowledge-graph', title: 'Knowledge Graph', is_in_app: true, is_on: true, is_parent: false, width: 1 }} onMakeParent={() => undefined} onTurnOff={() => undefined}>
        <PanesOfPage />
      </PaneView>,
    );
    const head = document.querySelector<HTMLElement>('.pane-head')!;
    await waitFor(() => within(head).getByRole('button', { name: /^Sync this window/ }));
    return { head, body: document.querySelector<HTMLElement>('.pane-ui')! };
  }

  it('should hold Force reload', async () => {
    expect(within((await drawnInPane()).head).queryByRole('button', { name: 'Force reload' })).not.toBeNull();
  });

  it('should hold no Force reload in its body', async () => {
    expect(within((await drawnInPane()).body).queryByRole('button', { name: 'Force reload' })).toBeNull();
  });

  it("should hold no sync toggle in its body", async () => {
    expect(within((await drawnInPane()).body).queryAllByRole('button', { name: /^Sync this window/ })).toEqual([]);
  });

  // Card cca7f15a0a3a: Tab reaches the header's buttons in the order a person sees them, the sync toggle last before ✕.
  it('should put the sync toggle after Force reload, just before the close button, in page order', async () => {
    const names = within((await drawnInPane()).head).getAllByRole('button').map((button) => button.getAttribute('aria-label') ?? button.textContent ?? '');
    expect(names.slice(-2).map((name) => name.replace(/^Sync this window: .*/, 'sync'))).toEqual(['sync', 'Turn off Knowledge Graph']);
  });
});

it('should show the load steps under the tree while the graph is read again, the tree staying at the top', async () => {
  let treesAsked = 0;
  let release: (value: unknown) => void = () => undefined;
  const gate = new Promise((resolve) => {
    release = resolve;
  });
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init?: RequestInit) => {
      const operation = operationOf(url, init);
      const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {};
      calls.push({ operation, body });
      if (operation === 'graph_trees' && treesAsked++ > 0) await gate;
      const payload = operation === 'progress' ? [{ tool: 'session.graph_trees', message: 'Refreshing 1 files' }] : answer(operation, body);
      const serialized = JSON.stringify(payload);
      return { ok: true, text: async () => serialized, json: async () => payload };
    }),
  );
  const user = userEvent.setup();
  await openPane(user);
  await user.click(screen.getByRole('button', { name: 'Force reload' }));
  const progress = await screen.findByTestId('extraction-progress');
  const tree = screen.getByRole('button', { name: 'Expand clean_engineering' });
  expect(tree.compareDocumentPosition(progress) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  release(undefined);
});

async function openPane(user: UserEvent) {
  render(<PanesOfPage />);
  await screen.findByRole('button', { name: 'Expand clean_engineering' });
}

// Opens an entry and waits for the branch the page reads for it.
async function expand(user: UserEvent, name: string) {
  const shut = screen.queryByRole('button', { name: `Expand ${name}` });
  if (shut) {
    await user.click(shut);
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

// The operation a request names: the graph's tool, or the progress of the running calls.
function operationOf(url: string, init?: RequestInit): string {
  const last = String(url).split('/').pop() ?? '';
  return last.replace(/-/g, '_');
}

// The project's windows, which the page joins and asks what to follow (harness/windows): alone here, so nothing. The
// page's window joins as the parent, the first to join; a spec sets its sync as the window sync toggle would.
const WINDOW_OPERATIONS = ['join', 'leave', 'choose_sync', 'publish'];
const hub = { sync: 'parent', joined: new Set<string>() };

function answer(operation: string, body: Record<string, unknown>, url = ''): unknown {
  // The session's comments, as file_comments.show answers them for a session with none.
  if (operation === 'show' && url.includes('/file-comments/')) return { session_file: '', comments: [], subject_comments: [], not_sent_count: 0, processed_count: 0 };
  // A file the session reads beside a node (session.file): none here, so the Content Viewer draws the node's own lines.
  if (operation === 'file') return null;
  if (operation === 'new_window_id') return `${String(body.kind)}-000001`;
  if (WINDOW_OPERATIONS.includes(operation)) {
    if (operation === 'join') hub.joined.add(body.window as string);
    return { version: 0, windows: [...hub.joined].map((window) => ({ window, kind: 'knowledge-graph', title: 'Knowledge Graph', sync: hub.sync, next_sync: ({ parent: 'child', child: 'off', off: 'parent' } as Record<string, string>)[hub.sync] })) };
  }
  if (operation === 'since_each') {
    return Object.fromEntries(Object.keys(body.versions as Record<string, number>).map((window) => [window, []]));
  }
  // Where the change log stands, then no edit: the call past it is held open, as the server holds it until an edit.
  if (operation === 'graph_changes_after') {
    return (body.position as number) < 0 ? { position: 0, changed: [] } : new Promise(() => undefined);
  }
  if (operation === 'filter_choices') {
    return { node_types: [], offered_node_types: [], relationships: ['contains', 'invokes'], rules: [] };
  }
  if (operation === 'graph_trees') {
    const trees = treesSent(treesFor((body.node_filter as { types?: string[] }).types ?? []).map(opened).map((tree) => sent(tree)));
    return body.page ? { ...trees, open_node_ids: [...openOn(String(body.page))] } : trees;
  }
  if (operation === 'graph_nodes_shown') {
    const kept = openOn(String(body.page));
    for (const nodeId of body.opened as string[]) kept.add(nodeId);
    for (const nodeId of body.closed as string[]) kept.delete(nodeId);
    return { open_nodes: [], open_node_ids: [...kept] };
  }
  if (operation === 'graph_branch') {
    if (body.opened_on) openOn(String(body.opened_on)).add(String(body.node_id));
    const trees = treesFor((body.node_filter as { types?: string[] }).types ?? []);
    const home = trees.flatMap((tree) => [...walked(tree)]).find((entry) => entry.node_id === body.node_id && entry.children.length > 0);
    return home ? sent(opened(home)) : null;
  }
  if (operation === 'graph_source') {
    const nodeId = String(body.node_id);
    // What the graph answers register's lines open (NodeSourceData.reaches), as its invokes and dependsOn edges keep them.
    const registerReaches: ReachedOnData[] = [{ edge: { kind: 'dependsOn', display: 'relationship', parent: '', child: 'class-token', facts: {} }, line: 2 }, { edge: { kind: 'invokes', display: 'relationship', parent: '', child: 'save', facts: {} }, line: 4 }, { edge: { kind: 'invokes', display: 'relationship', parent: '', child: 'notify', facts: {} }, line: 6 }];
    const storySource =
      nodeId === 'story-1'
        ? { name: 'Create Account', type: 'Story', file: 'authenticate_user.story.shared.ts', text: storyText }
        : nodeId === 'scenario-1'
          ? { name: 'Create account', type: 'Scenario', file: 'authenticate_user.story.shared.ts', text: scenarioText }
          : nodeId === 'step-1'
            ? { name: 'when the User creates their account', type: 'When', file: 'authenticate_user.story.shared.ts', text: stepText }
            : { name: 'register', type: 'Operation', file: 'register.ts', text: registerText };
    return {
      node: graphNode({ node_id: String(body.node_id), name: storySource.name, type: storySource.type, file: storySource.file, start_line: 1, end_line: storySource.text.split('\n').length }),
      owner: '',
      text: storySource.text,
      files: [storySource.file], heading_folds: [], reaches: nodeId === 'step-1' ? [{ edge: { kind: 'invokes', display: 'relationship', parent: '', child: 'op-1', facts: {} }, line: 2 }] : storySource.type === 'Operation' ? registerReaches : [], members: [
        { node: graphNode({ node_id: 'op-1', name: 'register', type: 'Operation', file: 'register.ts', start_line: 1, end_line: 4 }), owner: 'AccountCredentials', text: registerText, reaches: registerReaches },
        { node: graphNode({ node_id: 'save', name: 'save', type: 'Operation', file: 'credentials.ts', start_line: 1, end_line: 3 }), owner: 'Credentials', text: 'save() {\n  this.notify();\n}', reaches: [{ edge: { kind: 'invokes', display: 'relationship', parent: '', child: 'notify', facts: {} }, line: 2 }] },
        { node: graphNode({ node_id: 'notify', name: 'notify', type: 'Operation', file: 'credentials.ts', start_line: 5, end_line: 7 }), owner: 'Credentials', text: 'notify() {\n  sent();\n}' },
        { node: graphNode({ node_id: 'class-c', name: 'Credentials', type: 'OoadClass', file: 'credentials.ts', start_line: 1, end_line: 3 }), owner: '', text: 'class Credentials {\n  token: string;\n}' },
        { node: graphNode({ node_id: 'class-token', name: 'AccountToken', type: 'OoadClass', file: 'token.ts', start_line: 1, end_line: 3 }), owner: '', text: 'class AccountToken {\n  value: string;\n}' },
        {
          node: graphNode({ node_id: 'class-account', name: 'AccountCredentials', type: 'OoadClass', file: 'account.ts', start_line: 1, end_line: 4 }),
          owner: '',
          text: 'class AccountCredentials {\n  token: AccountToken;\n  only-in-class-body();\n}',
        },
      ],
    };
  }
  if (operation === 'progress') {
    return [];
  }
  if (operation === 'batch') {
    // Each edit made, placing nothing, as graph.batch answers an edit whose node the tree does not show.
    const edits = (body.edits as { tool: string }[]).map(({ tool }) => ({ tool, position: 1, failure: '', refusal: '', told: {}, made: [], changed: [] }));
    return { edits, answer: null, failed: false, files_written: [], files_waiting: [], formats_written: [], first_position: 1, last_position: 1 };
  }
  return 'ok';
}

// The trees as session.graph_trees answers them: every file listed read, and the graph not read whole again.
function treesSent(trees: unknown[], filesWaiting: string[] = []) {
  return { trees, files_waiting: filesWaiting, rebuilt_because: '' };
}

// A rule as the fixtures write it: its slug and status, and the violations it found.
type FixtureRule = { slug: string; status: string; violations?: { rule: string; message: string; location: string; line: number; end_line: number }[] };

// An explorer entry as the fixtures write it: the node, the entries below it, the rules its node runs, and the kind of
// the relationship edge that places it, when one does.
type Entry = { type: string; name: string; node_id: string; children: Entry[]; rules?: FixtureRule[]; edge?: string; children_left_out?: number; path?: string };

// An entry as Python's explorer answers send it: the entries below it, each closed, keeping its rules and counting the
// entries it left out, which graph_branch answers.
function opened(entry: Entry): Entry {
  return { ...entry, children: entry.children.map(closed), children_left_out: 0 };
}

// The label Python sends with a node whose type does not read as words, as its practice gives it.
const TYPE_LABELS: Record<string, string> = { OoadClass: 'Class' };

// An entry as the explorer sends it: the node, as every view is sent a node, with its label, the entries below it and
// the rules its node runs.
function sent(entry: Entry, parent = ''): unknown {
  const { type, name, node_id, children, rules, edge, children_left_out, path } = entry;
  const placedBy = edge ? { kind: edge, display: 'grouped', parent, child: node_id, facts: {} } : null;
  const sentRules = (rules ?? []).map((rule) => ({ violations: [], ...rule }));
  return { node: { node_id, name, type, type_label: TYPE_LABELS[type] ?? type, practice: '', source: null, ...(path === undefined ? {} : { path }) }, label: name, children: children.map((child) => sent(child, node_id)), rules: sentRules, rule_texts: {}, metrics: [], warnings: [], edge: placedBy, children_left_out: children_left_out ?? 0 };
}

// A node as the graph sends it, at its place in a file.
function graphNode({ file, start_line, end_line, ...named }: { node_id: string; name: string; type: string; file: string; start_line: number; end_line: number }) {
  return { ...named, practice: '', source: { file, start_line, end_line } };
}

function closed(entry: Entry): Entry {
  return { ...entry, children: [], children_left_out: entry.children.length };
}

function* walked(entry: Entry): Generator<Entry> {
  yield entry;
  for (const child of entry.children) yield* walked(child);
}

// The trees session.graph_trees answers: each practice's tree, keeping its root, the nodes of the types asked for with
// their rules, and the nodes on the way to them.
function treesFor(types: string[]): Entry[] {
  return Object.values(practiceTrees).map((tree) => keptBy(tree, (entry) => !types.length || types.includes(entry.type))).filter((tree): tree is Entry => tree !== null);
}

function keptBy(node: Entry, matches: (entry: Entry) => boolean): Entry | null {
  const entries = node.children.map((child) => keptBy(child, matches)).filter((child): child is Entry => child !== null);
  if (node.type === 'Practice' || matches(node)) return { ...node, children: entries };
  return entries.length > 0 ? { ...node, children: entries, rules: [] } : null;
}

// B10: a node whose source the graph cannot give, or a source read that fails, says so in the Content Viewer.
function answeringSource(answerFor: () => { ok: boolean; payload: unknown }) {
  const answered = vi.mocked(fetch);
  const every = answered.getMockImplementation()!;
  answered.mockImplementation(async (url, init) => {
    if (operationOf(String(url), init) !== 'graph_source') return every(url, init);
    const { ok, payload } = answerFor();
    const serialized = JSON.stringify(payload);
    return { ok, status: ok ? 200 : 500, text: async () => serialized, json: async () => payload } as Response;
  });
}

describe('a node chosen in the Knowledge Graph app', () => {
  const partNames = () => screen.getAllByRole('region').filter((part) => part.dataset.nodeId).map((part) => part.dataset.nodeId);

  async function choosing(): Promise<UserEvent> {
    const user = userEvent.setup();
    await openRegister(user);
    return user;
  }

  it('should show in the Content Viewer, with its file named and its rules above its lines', async () => {
    await choosing();
    const viewer = document.querySelector<HTMLElement>('.content-viewer')!;
    const order = [viewer.querySelector('.chosen-node-path')!, within(viewer).getByTestId('source-rules'), within(viewer).getByTestId('source-editor')];
    expect([order[0]!.textContent, order.every((part, index) => !index || Boolean(order[index - 1]!.compareDocumentPosition(part) & Node.DOCUMENT_POSITION_FOLLOWING))]).toEqual(['register.ts', true]);
  });

  // The person, 2026-12-15: "you have to set parent and synch on!".
  // The register operation pressed in the tree, the Content Viewer left to show it or not.
  async function pressingRegister(): Promise<void> {
    const user = userEvent.setup();
    await openPane(user);
    for (const name of ['clean_engineering', 'account', 'AccountCredentials']) await expand(user, name);
    await user.click(screen.getByText('register'));
    await act(async () => undefined);
  }

  it('should leave the Content Viewer as it was, the tree alone marking it, while its window is off', async () => {
    hub.sync = 'off';
    await pressingRegister();
    expect([screen.queryAllByRole('region').filter((part) => part.dataset.nodeId).length, [...document.querySelectorAll('.tree li.is-selected')].map((row) => row.getAttribute('data-node-id'))]).toEqual([0, ['op-1']]);
  });

  it('should leave the Content Viewer as it was while its window is a child of another', async () => {
    hub.sync = 'child';
    await pressingRegister();
    expect(screen.queryAllByRole('region').filter((part) => part.dataset.nodeId)).toEqual([]);
  });

  it('should draw no source in the Knowledge Graph app', async () => {
    await choosing();
    expect(document.querySelector('.explore-knowledge-graph [data-testid="source-editor"]')).toBeNull();
  });

  it('should show beside the node chosen before while Ctrl is held, both marked in the tree', async () => {
    const user = await choosing();
    await user.keyboard('{Control>}');
    await user.click(screen.getByText('failure'));
    await user.keyboard('{/Control}');
    await waitFor(() => expect(partNames()).toEqual(['op-1', 'op-failure']));
    expect([...document.querySelectorAll('.tree li.is-selected')].map((row) => row.getAttribute('data-node-id'))).toEqual(['op-1', 'op-failure']);
  });

  it('should collapse each of several nodes to its name, and all of them at once', async () => {
    const user = await choosing();
    await user.keyboard('{Control>}');
    await user.click(screen.getByText('failure'));
    await user.keyboard('{/Control}');
    await waitFor(() => expect(screen.getAllByTestId('source-editor')).toHaveLength(2));
    await user.click(screen.getByRole('button', { name: 'Collapse all' }));
    expect(screen.queryAllByTestId('source-editor')).toHaveLength(0);
  });
});

it('should say a node has no source the graph can show', async () => {
  const user = userEvent.setup();
  await openPane(user);
  answeringSource(() => ({ ok: true, payload: null }));
  await expand(user, 'clean_engineering');
  await expand(user, 'account');
  await user.click(screen.getByText('AccountCredentials'));
  expect(await screen.findByText('The graph holds no source for this node. Load the graph again if it should.')).toBeTruthy();
});

it('should say why reading a source failed', async () => {
  const user = userEvent.setup();
  await openPane(user);
  answeringSource(() => ({ ok: false, payload: { error: 'graph.source is still running after 10 seconds' } }));
  await expand(user, 'clean_engineering');
  await expand(user, 'account');
  await user.click(screen.getByText('AccountCredentials'));
  expect(await screen.findByText(/did not open: .*still running after 10 seconds/, { selector: '.files-note' })).toBeTruthy();
});

describe('the Knowledge Graph while the graph has not read everything', () => {
  // An entry as the explorer sends it, changed where a test needs it to be.
  function shownAs(entry: Entry, changed: Record<string, unknown>) {
    answeredInstead.set('graph_trees', () => treesSent([{ ...(sent(entry) as object), ...changed }]));
  }

  it('should say it opens an entry until the entries below it arrive', async () => {
    const user = userEvent.setup();
    await openPane(user);
    await expand(user, 'clean_engineering');
    let arrive: (branch: unknown) => void = () => undefined;
    answeredInstead.set('graph_branch', () => new Promise((resolve) => (arrive = resolve)));
    await user.click(screen.getByRole('button', { name: 'Expand account' }));
    expect((await screen.findByTestId('tree-opening')).textContent).toBe('Opening account…');
    act(() => arrive(sent(opened(engineeringTree.children[0] as Entry))));
    await waitFor(() => expect(screen.queryByTestId('tree-opening')).toBeNull());
  });

  it('should say the metrics and the warnings of an unread node are not known yet', async () => {
    const user = userEvent.setup();
    shownAs(engineeringTree as Entry, { is_unread: true });
    await openPane(user);
    await expand(user, 'clean_engineering');
    expect([...document.querySelectorAll('.tree-unread')].map((entry) => entry.textContent)).toEqual(['metrics: not known yet', 'warnings: not known yet']);
  });

  it('should say nothing of the metrics and the warnings a node that was read has none of', async () => {
    const user = userEvent.setup();
    shownAs(engineeringTree as Entry, { is_unread: false });
    await openPane(user);
    await expand(user, 'clean_engineering');
    expect(document.querySelectorAll('.tree-unread')).toHaveLength(0);
  });

  it('should show a rule nobody checked on the node as not checked yet', async () => {
    const user = userEvent.setup();
    shownAs({ ...(engineeringTree as Entry), rules: [{ slug: 'one-way-dependencies', status: 'unchecked' }] }, {});
    await openPane(user);
    await expand(user, 'clean_engineering');
    const rules = screen.queryByRole('button', { name: /Expand rules/i });
    if (rules) await user.click(rules);
    expect((await screen.findByText('one-way-dependencies')).closest('button')?.textContent).toContain('not checked yet');
  });

  it('should show what the load said of the files it has not read', async () => {
    const user = userEvent.setup();
    answeredInstead.set('graph_trees', (body) => ({ ...(answer('graph_trees', body) as object), files_waiting: Array.from({ length: 12 }, (_, at) => `src/file${at}.ts`) }));
    await openPane(user);
    expect((await screen.findByText('12 files are not read yet')).className).toBe('load-said');
  });

  it('should keep the place of what the load said when it said nothing, so the tree under it does not move', async () => {
    const user = userEvent.setup();
    await openPane(user);
    await screen.findByText('stories');
    const said = document.querySelector('.explore-knowledge-graph > .knowledge-graph-explorer > p.load-said[role="status"]');
    expect(said).not.toBeNull();
    expect(said?.textContent?.trim()).toBe('');
  });
});

it('should load the graph again when the practices on in the guidance panel change', async () => {
  const loads = () => calls.filter((call) => call.operation === 'graph_trees').length;
  const { rerender } = render(<PanesOfPage practicesOn="stories" />);
  await screen.findByRole('button', { name: 'Expand clean_engineering' });
  rerender(<PanesOfPage practicesOn="stories,ux" />);
  await waitFor(() => expect(loads()).toBe(2));
});

// Card ba34e08d0c61: a scenario a chat removed stayed in an open Knowledge Graph until the person read it again by hand.
describe('the Knowledge Graph while a chat edits the session\'s graph', () => {
  it('should take away a scenario a chat removed, and show the story above it open as the graph holds it now', async () => {
    const user = userEvent.setup();
    let notice: (answer: unknown) => void = () => undefined;
    const waits = () => calls.filter((call) => call.operation === 'graph_changes_after').length;
    answeredInstead.set('graph_changes_after', (body) => ((body.position as number) < 0 ? { position: 3, changed: [] } : waits() === 2 ? new Promise((resolve) => (notice = resolve)) : new Promise(() => undefined)));
    render(<PanesOfPage practicesOn="stories" />);
    await screen.findByRole('button', { name: 'Expand stories' });
    await expand(user, 'stories');
    await expand(user, 'Onboard');
    await expand(user, 'Create Account');
    await screen.findByText('Create account');
    await waitFor(() => expect(waits()).toBe(2));
    const story = storiesTree.children[0].children[0];
    // The story as the graph holds it once the chat removed Create account: Sign in alone, which another chat added.
    const kept = { type: 'Scenario', name: 'Sign in', node_id: 'scenario-2', children: [] };
    answeredInstead.set('graph_branch', (body) => (body.node_id === 'story-1' ? sent(opened({ ...story, children: [kept] })) : answer('graph_branch', body)));
    await act(async () => notice({ position: 4, changed: [{ practice: '', path: 'onboard/create-account/create-account', path_after: null }] }));
    await screen.findByText('Sign in');
    expect(screen.queryByText('Create account')).toBeNull();
  });
});

// Card 17d7688e8ff0, sixth judge's fault 3: when the Knowledge Graph reads is the base's (NodeTree.wantChecked), as the
// File Explorer's graph list's is.
describe('the Knowledge Graph reading when the base decides', () => {
  const treesRead = () => calls.filter((call) => call.operation === 'graph_trees').length;

  it('should read nothing until the guidance panel has answered its practices and patterns, then the trees once', async () => {
    const { rerender } = render(<PanesOfPage practicesOn={null} patternsOn={null} />);
    await new Promise((settled) => setTimeout(settled, 20));
    expect(treesRead()).toBe(0);
    rerender(<PanesOfPage practicesOn="clean_engineering" patternsOn="" />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    expect(treesRead()).toBe(1);
  });

  it('should read the trees again when the patterns laid over the graph change', async () => {
    const { rerender } = render(<PanesOfPage practicesOn="clean_engineering" patternsOn="" />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    rerender(<PanesOfPage practicesOn="clean_engineering" patternsOn="cdd_architecture" />);
    await waitFor(() => expect(treesRead()).toBe(2));
  });

  it('should read again only the counts when what the guidance panel counts changes, never the trees', async () => {
    const { rerender } = render(<PanesOfPage practicesOn="clean_engineering" rulesCounted="rules a" />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    calls.length = 0;
    rerender(<PanesOfPage practicesOn="clean_engineering" rulesCounted="rules b" />);
    await waitFor(() => expect(calls.some((call) => call.operation === 'graph_violation_totals')).toBe(true));
    expect(treesRead()).toBe(0);
  });

  it('should read nothing for an edit a chat makes once the pane is turned off', async () => {
    let notice: (answer: unknown) => void = () => undefined;
    const waits = () => calls.filter((call) => call.operation === 'graph_changes_after').length;
    answeredInstead.set('graph_changes_after', (body) => ((body.position as number) < 0 ? { position: 3, changed: [] } : waits() === 2 ? new Promise((resolve) => (notice = resolve)) : new Promise(() => undefined)));
    const { rerender } = render(<PanesOfPage practicesOn="stories" />);
    await screen.findByRole('button', { name: 'Expand stories' });
    await waitFor(() => expect(waits()).toBe(2));
    rerender(<PanesOfPage practicesOn="stories" isGraphOn={false} />);
    calls.length = 0;
    await act(async () => notice({ position: 4, changed: [{ practice: 'stories', path: 'onboard', path_after: 'onboarding' }] }));
    await new Promise((settled) => setTimeout(settled, 20));
    expect(calls.filter((call) => call.operation === 'graph_branch' || call.operation === 'graph_trees')).toEqual([]);
  });

  // Card 17d7688e8ff0, step 6 part (2): the tree is the page's, so the pane turned on again finds it as it left it.
  it('should read only the entry an edit a chat made while it was off changed once turned on again, never the trees whole', async () => {
    const user = userEvent.setup();
    let notice: (answer: unknown) => void = () => undefined;
    const waits = () => calls.filter((call) => call.operation === 'graph_changes_after').length;
    answeredInstead.set('graph_changes_after', (body) => ((body.position as number) < 0 ? { position: 3, changed: [] } : waits() === 2 ? new Promise((resolve) => (notice = resolve)) : new Promise(() => undefined)));
    const { rerender } = render(<PanesOfPage practicesOn="stories" isPageFollowing />);
    await screen.findByRole('button', { name: 'Expand stories' });
    await expand(user, 'stories');
    await expand(user, 'Onboard');
    await expand(user, 'Create Account');
    await screen.findByText('Create account');
    await waitFor(() => expect(waits()).toBe(2));
    rerender(<PanesOfPage practicesOn="stories" isGraphOn={false} isPageFollowing />);
    const story = storiesTree.children[0].children[0];
    const kept = { type: 'Scenario', name: 'Sign in', node_id: 'scenario-2', children: [] };
    answeredInstead.set('graph_branch', (body) => (body.node_id === 'story-1' ? sent(opened({ ...story, children: [kept] })) : answer('graph_branch', body)));
    await act(async () => notice({ position: 4, changed: [{ practice: '', path: 'onboard/create-account/create-account', path_after: null }] }));
    calls.length = 0;
    rerender(<PanesOfPage practicesOn="stories" isPageFollowing />);
    await waitFor(() => expect(calls.some((call) => call.operation === 'graph_branch')).toBe(true));
    // Which entries were open is the pane's own until the page side of open nodes is built (step 4), so they are opened again.
    await expand(user, 'stories');
    await expand(user, 'Onboard');
    await expand(user, 'Create Account');
    await screen.findByText('Sign in');
    await new Promise((settled) => setTimeout(settled, 20));
    expect([calls.filter((call) => call.operation === 'graph_branch' || call.operation === 'graph_trees').map((call) => `${call.operation} ${call.body.node_id ?? ''}`.trim()), screen.queryByText('Create account')]).toEqual([['graph_branch story-1'], null]);
  });
});

// Card 17d7688e8ff0, step 6 part (2b): the File Explorer's graph list shares the page's tree while one read serves both.
describe("the File Explorer's graph list beside the Knowledge Graph", () => {
  const treesRead = () => calls.filter((call) => call.operation === 'graph_trees').map((call) => call.body.node_filter);

  it('should read the trees once for both when they want the same files and filter but for node types', async () => {
    render(<PanesOfPage practicesOn="stories" nodeFilter='{"types":["Epic"]}' isListShown />);
    await screen.findByRole('button', { name: 'Expand stories' });
    await new Promise((settled) => setTimeout(settled, 20));
    expect(treesRead()).toEqual([{}]);
  });

  it('should read the trees once for both when the patterns laid over the graph change', async () => {
    const { rerender } = render(<PanesOfPage practicesOn="stories" nodeFilter='{"types":["Epic"]}' isListShown />);
    await screen.findByRole('button', { name: 'Expand stories' });
    await new Promise((settled) => setTimeout(settled, 20));
    rerender(<PanesOfPage practicesOn="stories" patternsOn="cdd_architecture" nodeFilter='{"types":["Epic"]}' isListShown />);
    await new Promise((settled) => setTimeout(settled, 20));
    expect(treesRead()).toEqual([{}, {}]);
  });

  it('should keep a read of its own when the Knowledge Graph wants formats the list does not', async () => {
    render(<PanesOfPage practicesOn="stories" nodeFilter='{"types":["Epic"],"formats":["markdown"]}' isListShown />);
    await screen.findByRole('button', { name: 'Expand stories' });
    await new Promise((settled) => setTimeout(settled, 20));
    expect(treesRead().map((filter) => JSON.stringify(filter)).sort()).toEqual([JSON.stringify({}), JSON.stringify({ types: ['Epic'], formats: ['markdown'] })].sort());
  });
});

describe('the Knowledge Graph of the page\'s own session', () => {
  it('should read the trees of the session open in the page, for the files the page lists', async () => {
    render(<PanesOfPage practicesOn="clean_engineering" paths={['src/account.ts', 'docs']} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    const read = calls.find((call) => call.operation === 'graph_trees');
    expect([decodeURIComponent(read?.url ?? ''), read?.body.paths]).toEqual(['/api/session/.sessions/checkout-flow/session.json/graph-trees', ['src/account.ts', 'docs']]);
  });

  it('should read the trees again when the page lists other files', async () => {
    const { rerender } = render(<PanesOfPage practicesOn="clean_engineering" paths={['src/account.ts']} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    rerender(<PanesOfPage practicesOn="clean_engineering" paths={['src/token.ts']} />);
    await waitFor(() => expect(calls.filter((call) => call.operation === 'graph_trees').at(-1)?.body.paths).toEqual(['src/token.ts']));
  });

  it('should open a branch in the session open in the page, for the files its tree was read for', async () => {
    const user = userEvent.setup();
    render(<PanesOfPage practicesOn="clean_engineering" paths={['src/account.ts']} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    await expand(user, 'clean_engineering');
    await expand(user, 'account');
    const opened = calls.find((call) => call.operation === 'graph_branch');
    expect([decodeURIComponent(opened?.url ?? ''), opened?.body.paths]).toEqual(['/api/session/.sessions/checkout-flow/session.json/graph-branch', ['src/account.ts']]);
  });
});

// The Knowledge Graph as the guidance page draws it (KnowledgeGraphOfPage, useSessionFiles): on the files the page lists and
// with the rules the guidance panel has on, both as the page's FilesPage holds them, the page started and handed each
// selection the panel reads, so a collection of rules turned on lists the files again and reads them with their rules.
function PaneOnPageFiles({ files, selection }: { files: FilesPage; selection: GuidanceSelectionData }) {
  useFilesState(files);
  useEffect(() => files.start(), [files]);
  useEffect(() => void files.guidance.accept(selection), [files, selection]);
  return <KnowledgeGraphPane practicesOn="clean_engineering" patternsOn="" nodeFilter="{}" rulesShownOf={(entry) => files.graph.rules.shownOn(entry)} nodes={files.nodes} tree={files.tree} session={files.session} paths={files.graph.paths} />;
}

// The session's guidance selection with Clean Engineering on, its code rules on or off.
function selectionWithRules(version: number, isOn: boolean): GuidanceSelectionData {
  return {
    version,
    is_stage_chosen: true,
    stages: [],
    covered_stages: [],
    practices: [{ key: 'clean_engineering', short_name: 'CE', colour: '#888', is_selected: true, violation_count: 0 }],
    formats: [],
    fidelities: [],
    files_shown: 'session',
    rules: [{ key: 'clean_engineering/code', is_on: isOn, violation_count: 0, rules: [{ slug: 'limit-operation-parameters', body: '', is_on: isOn }] }],
    is_cross_file: false,
    shows_scenarios: true,
    are_rules_counted: true,
    change_count: 0,
    changes_mark: '',
    changes_at: 0,
    node_filter: {},
    commands: {},
  } as GuidanceSelectionData;
}

describe('the Knowledge Graph with a branch open', () => {
  const openAccount = async () => {
    const user = userEvent.setup();
    const shown = render(<PanesOfPage practicesOn="clean_engineering" paths={['src']} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    await expand(user, 'clean_engineering');
    await expand(user, 'account');
    expect(screen.getByText('AccountCredentials')).toBeTruthy();
    return shown;
  };

  it('should keep the branch open once the page lists files again after All files is pressed', async () => {
    const { rerender } = await openAccount();
    rerender(<PanesOfPage practicesOn="clean_engineering" paths={[]} />);
    await waitFor(() => expect(screen.queryByText('AccountCredentials')).toBeNull());
    rerender(<PanesOfPage practicesOn="clean_engineering" paths={['src', 'docs']} />);
    expect(await screen.findByText('AccountCredentials')).toBeTruthy();
  });

  it('should keep the branch open when the guidance panel turns its rules on', async () => {
    const user = userEvent.setup();
    answeredInstead.set('files_under_workpath', () => [{ path: 'src', exists: true, is_changed: false, link: '', format: 'code', fidelities: [], is_listed: true, is_in_changes: true, hidden_by_formats: [] }]);
    answeredInstead.set('listed_files', () => ({ files: [{ path: 'src', exists: true, is_changed: false, link: '', format: 'code', fidelities: [], is_listed: true, is_in_changes: true, hidden_by_formats: [] }], hidden_by_formats: [] }));
    const files = new FilesPage(pageApi, linkTo('checkout-flow'), () => undefined, () => undefined);
    const { rerender } = render(<PaneOnPageFiles files={files} selection={selectionWithRules(1, false)} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    await expand(user, 'clean_engineering');
    await expand(user, 'account');
    const listings = calls.filter((call) => call.operation === 'files_under_workpath').length;
    rerender(<PaneOnPageFiles files={files} selection={selectionWithRules(2, true)} />);
    await waitFor(() => expect(calls.filter((call) => call.operation === 'files_under_workpath').length).toBeGreaterThan(listings));
    expect(await screen.findByText('AccountCredentials')).toBeTruthy();
  });

  it("should keep an entry's metrics, warnings and rules open once the page lists files again after All files is pressed", async () => {
    const user = userEvent.setup();
    const total = sent({ type: 'Operation', name: 'total', node_id: 'op-total', children: [], rules: [{ slug: 'limit-operation-parameters', status: 'passing' }] }) as ExplorerEntryData;
    const measured = {
      ...total,
      metrics: [{ name: 'lines', label: 'lines in a function', value: 62, limit: 50, least: false, is_past_limit: true, said: 'lines in a function: 62, limit 50, past the limit' }],
      warnings: [{ fidelity: 'code', kept_in: 'src/old', message: 'code still keeps total in src/old' }],
    } as ExplorerEntryData;
    const shown = (trees: ExplorerTrees) => <PagelessGraphView trees={trees} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(entry) => entry.rules} onSelect={() => undefined} editing={NO_EDITING} />;
    const { rerender } = render(shown(new ExplorerTrees([measured])));
    await user.click(screen.getByRole('button', { name: 'Expand total' }));
    for (const row of ['metrics', 'warnings', 'rules']) await user.click(screen.getByRole('button', { name: `Expand ${row}` }));
    rerender(shown(ExplorerTrees.NONE));
    rerender(shown(new ExplorerTrees([measured])));
    expect([screen.queryByText('lines in a function: 62, limit 50, past the limit'), screen.queryByText('code still keeps total in src/old'), screen.queryByText('limit-operation-parameters')].map(Boolean)).toEqual([true, true, true]);
  });

  // From the review of card bb0bf9742c04: a branch read is dropped when the trees were read with another filter
  // since it started, as well as when it started before the trees shown now.
  it('should leave out the children of a branch read with the filter the trees had before, answering after the trees were read with another', async () => {
    const user = userEvent.setup();
    const code = { formats: ['code'] };
    const isCode = (body: Record<string, unknown>) => JSON.stringify(body.node_filter) === JSON.stringify(code);
    const { rerender } = render(<PanesOfPage practicesOn="clean_engineering" paths={['src']} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    await expand(user, 'clean_engineering');
    let treesRead = () => undefined as void;
    answeredInstead.set('graph_trees', (body) => (isCode(body) ? new Promise((done) => (treesRead = () => done(answer('graph_trees', body)))) : answer('graph_trees', body)));
    rerender(<PanesOfPage practicesOn="clean_engineering" paths={['src']} nodeFilter={JSON.stringify(code)} />);
    await waitFor(() => expect(calls.filter((call) => call.operation === 'graph_trees').at(-1)?.body.node_filter).toEqual(code));
    let staleRead = () => undefined as void;
    const stale = sent({ type: 'Module', name: 'account', node_id: 'module-1', children: [{ type: 'OoadClass', name: 'OldFilterOnly', node_id: 'class-old', children: [] }], children_left_out: 0 });
    // The branch the tree asks again with the new filter is still being read when the old one answers.
    answeredInstead.set('graph_branch', (body) => new Promise((done) => (isCode(body) ? undefined : (staleRead = () => done(stale)))));
    await user.click(screen.getByRole('button', { name: 'Expand account' }));
    await act(async () => treesRead());
    await act(async () => staleRead());
    await act(async () => new Promise((settled) => setTimeout(settled, 0)));
    expect(screen.queryByText('OldFilterOnly')).toBeNull();
  });

  it('should draw both branches opened together, each answering after the other was asked', async () => {
    const user = userEvent.setup();
    render(<PanesOfPage practicesOn="clean_engineering" paths={['src']} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    await expand(user, 'clean_engineering');
    await expand(user, 'ddd');
    const answers: (() => void)[] = [];
    answeredInstead.set('graph_branch', (body) => new Promise((done) => answers.push(() => done(answer('graph_branch', body)))));
    await user.click(screen.getByRole('button', { name: 'Expand account' }));
    await user.click(screen.getByRole('button', { name: 'Expand bounded context' }));
    await act(async () => answers.forEach((each) => each()));
    await act(async () => new Promise((settled) => setTimeout(settled, 0)));
    expect([screen.queryByText('AccountCredentials') !== null, screen.queryByText('customer') !== null]).toEqual([true, true]);
  });

  it('should keep the branch open when the guidance panel changes the formats shown', async () => {
    const { rerender } = await openAccount();
    rerender(<PanesOfPage practicesOn="clean_engineering" paths={['src']} nodeFilter={JSON.stringify({ formats: ['code'] })} />);
    await waitFor(() => expect(calls.filter((call) => call.operation === 'graph_trees').at(-1)?.body.node_filter).toEqual({ formats: ['code'] }));
    expect(await screen.findByText('AccountCredentials')).toBeTruthy();
  });
});

// The person, 2026-12-17: "when filtering is it necessary to redraw the tree from scratch on KG we dont do it in Story
// UI.. we just add or remove what we need", and of Rules: "it should not redraw the tree just the violation counts"
// (card 23e0d20ab2a5). Show Only Chosen Stages And Fidelities In Every Open UI: 'A stage turned off hides its nodes and
// leaves the tree open as it was', 'A stage turned on again shows the nodes the tree already holds'; Count Violations:
// 'Rules turned on or off reads only the counts of the Knowledge Graph'.
describe('the Knowledge Graph keeping its tree while the guidance panel changes what it shows', () => {
  const STORY_TYPES = ['Epic', 'Story'];
  const WITH_SCENARIOS = { types: [...STORY_TYPES, 'Scenario', 'When'] };
  const treeReads = () => calls.filter((call) => call.operation === 'graph_trees' || call.operation === 'graph_branch').length;

  const openCreateAccount = async (user: UserEvent) => {
    const shown = render(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify(WITH_SCENARIOS)} />);
    await screen.findByRole('button', { name: 'Expand stories' });
    for (const name of ['stories', 'Onboard', 'Create Account']) await expand(user, name);
    expect(screen.getByText('Create account')).toBeTruthy();
    return shown;
  };

  it('should hide the scenarios of a stage turned off, reading no tree', async () => {
    const { rerender } = await openCreateAccount(userEvent.setup());
    const before = treeReads();
    rerender(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify({ types: STORY_TYPES })} />);
    await waitFor(() => expect(screen.queryByText('Create account')).toBeNull());
    expect(treeReads()).toBe(before);
  });

  it('should keep the epic and the story open where they were once a stage is turned off', async () => {
    const { rerender } = await openCreateAccount(userEvent.setup());
    rerender(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify({ types: STORY_TYPES })} />);
    await waitFor(() => expect(screen.queryByText('Create account')).toBeNull());
    expect([screen.queryByRole('button', { name: 'Collapse Onboard' }) !== null, screen.queryByText('Create Account') !== null, screen.queryByTestId('tree-opening')]).toEqual([true, true, null]);
  });

  it('should show the scenarios again once the stage is turned on again, reading no tree', async () => {
    const { rerender } = await openCreateAccount(userEvent.setup());
    const before = treeReads();
    rerender(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify({ types: STORY_TYPES })} />);
    await waitFor(() => expect(screen.queryByText('Create account')).toBeNull());
    rerender(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify(WITH_SCENARIOS)} />);
    expect(await screen.findByText('Create account')).toBeTruthy();
    expect(treeReads()).toBe(before);
  });

  it('should read only the counts, and no tree, when Rules is turned on', async () => {
    answeredInstead.set('graph_violation_totals', (body) => Object.fromEntries((body.node_ids as string[]).map((nodeId) => [nodeId, nodeId === 'epic-1' ? 3 : 0])));
    const { rerender } = await openCreateAccount(userEvent.setup());
    const before = treeReads();
    rerender(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify(WITH_SCENARIOS)} rulesCounted="stories/story_map:3" />);
    await waitFor(() => expect(within(screen.getByRole('button', { name: 'Collapse Onboard' }).closest('.tree-row') as HTMLElement).queryByTestId('tree-violation-total')).not.toBeNull());
    expect([treeReads() - before, screen.queryByText('Create account') !== null]).toEqual([0, true]);
  });

  // Card 5c5f30da9cce: the counts read while trees are out, and a change of what is counted while the graph loads, were
  // dropped with no count after, so the tree kept the counts the trees were read with before Rules changed.
  const EPIC_COUNTED = (body: Record<string, unknown>) => Object.fromEntries((body.node_ids as string[]).map((nodeId) => [nodeId, nodeId === 'epic-1' ? 3 : 0]));
  const heldReads = (): (() => void)[] => {
    const held: (() => void)[] = [];
    for (const operation of ['graph_trees', 'graph_branch']) answeredInstead.set(operation, (body) => new Promise((done) => held.push(() => done(answer(operation, body)))));
    return held;
  };
  const answeredAll = async (held: (() => void)[]) => {
    for (let round = 0; round < 10; round += 1) await act(async () => { held.splice(0).forEach((each) => each()); await new Promise((settled) => setTimeout(settled, 0)); });
  };
  const epicTotal = () => within(screen.getByRole('button', { name: /^(Collapse|Expand) Onboard$/ }).closest('.tree-row') as HTMLElement).queryByTestId('tree-violation-total');

  it('should count again once the trees land, when Rules is turned on while they are read for another filter', async () => {
    answeredInstead.set('graph_violation_totals', EPIC_COUNTED);
    const { rerender } = await openCreateAccount(userEvent.setup());
    const held = heldReads();
    const MARKDOWN = JSON.stringify({ ...WITH_SCENARIOS, formats: ['markdown'] });
    rerender(<PanesOfPage practicesOn="stories" nodeFilter={MARKDOWN} />);
    await waitFor(() => expect(held.length).toBeGreaterThan(0));
    rerender(<PanesOfPage practicesOn="stories" nodeFilter={MARKDOWN} rulesCounted="stories/story_map:3" />);
    await act(async () => new Promise((settled) => setTimeout(settled, 0)));
    await answeredAll(held);
    await waitFor(() => expect(epicTotal()).not.toBeNull());
  });

  it('should count once the graph has loaded, when Rules is turned on while it loads', async () => {
    answeredInstead.set('graph_violation_totals', (body) => Object.fromEntries((body.node_ids as string[]).map((nodeId) => [nodeId, 3])));
    const held = heldReads();
    const { rerender } = render(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify(WITH_SCENARIOS)} />);
    await waitFor(() => expect(held.length).toBeGreaterThan(0));
    rerender(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify(WITH_SCENARIOS)} rulesCounted="stories/story_map:3" />);
    await act(async () => new Promise((settled) => setTimeout(settled, 0)));
    await answeredAll(held);
    const root = () => within(screen.getByRole('button', { name: 'Expand stories' }).closest('.tree-row') as HTMLElement).queryByTestId('tree-violation-total');
    await waitFor(() => expect(root()).not.toBeNull());
  });

  // Card 5c5f30da9cce: the cases the review of 23e0d20ab2a5 found with no test.
  it('should hide the tree of a practice turned off and show it again once it is turned on, reading no tree', async () => {
    const ddd = () => screen.queryByRole('button', { name: /^(Expand|Collapse) ddd$/ });
    // Each practice's root names its practice, as the server sends it, which the pane keeps to the practices on.
    answeredInstead.set('graph_trees', (body) => {
      const answered = answer('graph_trees', body) as { trees: { node: { name: string } }[] };
      return { ...answered, trees: answered.trees.map((root) => ({ ...root, node: { ...root.node, practice: root.node.name } })) };
    });
    const { rerender } = render(<PanesOfPage practicesOn="stories,ddd" />);
    await waitFor(() => expect(ddd()).not.toBeNull());
    const before = treeReads();
    rerender(<PanesOfPage practicesOn="stories" />);
    await waitFor(() => expect(ddd()).toBeNull());
    rerender(<PanesOfPage practicesOn="stories,ddd" />);
    await waitFor(() => expect(ddd()).not.toBeNull());
    expect(treeReads()).toBe(before);
  });

  it('should show the tree kept to a stage turned off while the trees were read for another filter', async () => {
    const { rerender } = await openCreateAccount(userEvent.setup());
    const held = heldReads();
    rerender(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify({ ...WITH_SCENARIOS, formats: ['markdown'] })} />);
    await waitFor(() => expect(held.length).toBeGreaterThan(0));
    rerender(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify({ types: STORY_TYPES, formats: ['markdown'] })} />);
    await act(async () => new Promise((settled) => setTimeout(settled, 0)));
    await answeredAll(held);
    await waitFor(() => expect(screen.queryByText('Create account')).toBeNull());
    expect([screen.queryByText('Create Account') !== null, screen.queryByTestId('tree-opening')]).toEqual([true, null]);
  });

  it('should show the scenarios of a branch opened while their stage was hidden once the stage is shown again, reading no tree', async () => {
    const user = userEvent.setup();
    const { rerender } = render(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify(WITH_SCENARIOS)} />);
    await screen.findByRole('button', { name: 'Expand stories' });
    rerender(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify({ types: STORY_TYPES })} />);
    for (const name of ['stories', 'Onboard', 'Create Account']) await expand(user, name);
    expect(screen.queryByText('Create account')).toBeNull();
    const before = treeReads();
    rerender(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify(WITH_SCENARIOS)} />);
    expect(await screen.findByText('Create account')).toBeTruthy();
    expect(treeReads()).toBe(before);
  });

  it('should keep the tree drawn, its open entries open, until the branches it holds are read with the new formats', async () => {
    const user = userEvent.setup();
    const { rerender } = render(<PanesOfPage practicesOn="clean_engineering" paths={['src']} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    await expand(user, 'clean_engineering');
    await expand(user, 'account');
    const held: (() => void)[] = [];
    answeredInstead.set('graph_branch', (body) => new Promise((done) => held.push(() => done(answer('graph_branch', body)))));
    rerender(<PanesOfPage practicesOn="clean_engineering" paths={['src']} nodeFilter={JSON.stringify({ formats: ['code'] })} />);
    await waitFor(() => expect(calls.filter((call) => call.operation === 'graph_trees').at(-1)?.body.node_filter).toEqual({ formats: ['code'] }));
    await act(async () => new Promise((settled) => setTimeout(settled, 0)));
    expect([screen.queryByText('AccountCredentials') !== null, screen.queryByTestId('tree-opening')]).toEqual([true, null]);
    await act(async () => held.forEach((each) => each()));
  });
});

// Card 17d7688e8ff0, B3: the session keeps the nodes the Knowledge Graph's page shows open, and answers them with the
// page's one whole read of the trees, each with the entries below it.
describe('the Knowledge Graph opened again on a session that keeps its open nodes', () => {
  it('should draw the nodes open as the person left them from its one read of the trees, reading no branch', async () => {
    const [epic] = storiesTree.children as Entry[];
    const [story] = epic!.children;
    const openedTree = { ...storiesTree, children: [{ ...epic!, children: [opened(story!)], children_left_out: 0 }] } as Entry;
    answeredInstead.set('graph_trees', (body) => ({ ...treesSent([sent(openedTree)]), open_node_ids: body.page === 'knowledge-graph' ? ['stories', 'epic-1', 'story-1'] : [] }));
    render(<PanesOfPage />);
    expect(await screen.findByText('Create account')).toBeTruthy();
    expect([calls.filter((call) => call.operation === 'graph_trees').map((call) => call.body.page), calls.filter((call) => call.operation === 'graph_branch')]).toEqual([['knowledge-graph'], []]);
  });
});

describe('the Knowledge Graph narrowed by the guidance panel', () => {
  const filters = () => calls.filter((call) => call.operation === 'graph_trees').map((call) => call.body.node_filter);
  const MODULES = { types: ['Package', 'Module'] };

  it('should ask for the nodes the panel shows alone, as it opens', async () => {
    render(<PanesOfPage practicesOn="clean_engineering" nodeFilter={JSON.stringify(MODULES)} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    expect(filters()).toEqual([MODULES]);
  });

  it('should read the trees again when what the panel shows changes', async () => {
    const { rerender } = render(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify(MODULES)} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    rerender(<PanesOfPage practicesOn="stories" nodeFilter={JSON.stringify({ formats: ['markdown'] })} />);
    await waitFor(() => expect(filters().at(-1)).toEqual({ formats: ['markdown'] }));
  });

  it('should open a branch with the filter its tree was read with', async () => {
    const user = userEvent.setup();
    render(<PanesOfPage practicesOn="clean_engineering" nodeFilter={JSON.stringify({ formats: ['python'] })} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    await expand(user, 'clean_engineering');
    await expand(user, 'account');
    await waitFor(() => expect(calls.filter((call) => call.operation === 'graph_branch').at(-1)?.body.node_filter).toEqual({ formats: ['python'] }));
  });

  it('should show an opened entry again with the new filter once what the panel shows changes', async () => {
    const user = userEvent.setup();
    const { rerender } = render(<PanesOfPage practicesOn="clean_engineering" nodeFilter={JSON.stringify({ types: ['Module', 'OoadClass'] })} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    await expand(user, 'clean_engineering');
    await expand(user, 'account');
    expect(screen.getByText('AccountCredentials')).toBeTruthy();
    rerender(<PanesOfPage practicesOn="clean_engineering" nodeFilter={JSON.stringify({ types: ['Module'] })} />);
    await waitFor(() => expect(screen.queryByText('AccountCredentials')).toBeNull());
    expect(screen.getByText('account')).toBeTruthy();
  });

  it('should leave out the entries of the filter before when they arrive after it changed', async () => {
    const user = userEvent.setup();
    const held: (() => void)[] = [];
    answeredInstead.set('graph_branch', async (body) => {
      if (!held.length) await new Promise<void>((resolve) => held.push(resolve));
      return answer('graph_branch', body);
    });
    const { rerender } = render(<PanesOfPage practicesOn="clean_engineering" nodeFilter={JSON.stringify({ types: ['Module', 'OoadClass'] })} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    await expand(user, 'clean_engineering');
    await expand(user, 'account');
    rerender(<PanesOfPage practicesOn="clean_engineering" nodeFilter={JSON.stringify({ types: ['Module', 'OoadClass', 'Operation'] })} />);
    await waitFor(() => expect(filters()).toHaveLength(2));
    await act(async () => held[0]!());
    await waitFor(() => expect(calls.filter((call) => call.operation === 'graph_branch' && call.body.node_id === 'module-1').at(-1)?.body.node_filter).toEqual({ types: ['Module', 'OoadClass', 'Operation'] }));
    expect(screen.getByText('AccountCredentials')).toBeTruthy();
  });

  it('should read an entry opened as the filter changes with the new filter, its first answer arriving with the new trees', async () => {
    const user = userEvent.setup();
    const held: Record<string, () => void> = {};
    const hold = (name: string) => new Promise<void>((resolve) => (held[name] = resolve));
    answeredInstead.set('graph_branch', async (body) => {
      if (body.node_id === 'module-1' && !held.branch) await hold('branch');
      return answer('graph_branch', body);
    });
    answeredInstead.set('graph_trees', async (body) => {
      if (filters().length === 2) await hold('trees');
      return answer('graph_trees', body);
    });
    const CLASSES = { types: ['Module', 'OoadClass'] };
    const WITH_OPERATIONS = { types: ['Module', 'OoadClass', 'Operation'] };
    const { rerender } = render(<PanesOfPage practicesOn="clean_engineering" nodeFilter={JSON.stringify(CLASSES)} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    await expand(user, 'clean_engineering');
    rerender(<PanesOfPage practicesOn="clean_engineering" nodeFilter={JSON.stringify(WITH_OPERATIONS)} />);
    await waitFor(() => expect(held.trees).toBeTruthy());
    await expand(user, 'account');
    await act(async () => {
      held.branch!();
      held.trees!();
    });
    expect(await screen.findByText('AccountCredentials')).toBeTruthy();
    expect(calls.filter((call) => call.operation === 'graph_branch').at(-1)?.body.node_filter).toEqual(WITH_OPERATIONS);
    expect(screen.queryByTestId('tree-opening')).toBeNull();
  });

  it('should show no tree, say why, and ask for none while nothing is in what the panel has chosen', async () => {
    render(<PanesOfPage practicesOn="stories" nodeFilter="null" />);
    expect(await screen.findByText('Nothing is in the chosen stages, practices and formats.')).toBeTruthy();
    expect([filters(), screen.queryByRole('button', { name: /^Expand/ })]).toEqual([[], null]);
  });

  it('should read the trees once the panel says what it narrows the graph to, after the graph has loaded', async () => {
    const { rerender } = render(<PanesOfPage practicesOn="clean_engineering" nodeFilter={null} />);
    await waitFor(() => expect(screen.queryByText(/Loading the graph/)).toBeNull());
    rerender(<PanesOfPage practicesOn="clean_engineering" nodeFilter={JSON.stringify(MODULES)} />);
    expect(await screen.findByRole('button', { name: 'Expand clean_engineering' })).toBeTruthy();
  });

  it("should read the trees with the panel's filter alone", async () => {
    render(<PanesOfPage nodeFilter={JSON.stringify(MODULES)} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    expect(filters().at(-1)).toEqual(MODULES);
  });

  // The person, 2026-12-17, of the tree read again on every return to the window (card e7d15976627e): it is read again
  // only when the change log's position or the guidance version moves, each of which the page follows on its own.
  it('should read no tree again when the person comes back to the window', async () => {
    render(<PanesOfPage nodeFilter={JSON.stringify(MODULES)} />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    const before = calls.filter((call) => call.operation === 'graph_trees' || call.operation === 'graph_branch').length;
    act(() => void window.dispatchEvent(new Event('focus')));
    await act(async () => new Promise((settled) => setTimeout(settled, 50)));
    expect(calls.filter((call) => call.operation === 'graph_trees' || call.operation === 'graph_branch').length).toBe(before);
  });

  // The person, 2026-12-15: "you can kill this we dont need connectors any more".
  it('should have no Filters button, no list of connectors, practices, patterns, nodes or rules, and no Violations switch', async () => {
    const user = userEvent.setup();
    await openPane(user);
    expect([screen.queryByRole('button', { name: 'Filters' }), screen.queryAllByRole('listbox').length, screen.queryByRole('button', { name: 'Violations' }), screen.queryByText(/overlay/i)]).toEqual([null, 0, null, null]);
  });

  it('should load the graph again when another pattern is laid over it', async () => {
    const { rerender } = render(<PanesOfPage />);
    await screen.findByRole('button', { name: 'Expand clean_engineering' });
    rerender(<PanesOfPage patternsOn="lern_domain_driven" />);
    await waitFor(() => expect(calls.filter((call) => call.operation === 'graph_trees')).toHaveLength(2));
  });

  it('should load nothing until the panel has read what is on', async () => {
    render(<PanesOfPage practicesOn={null} nodeFilter={null} />);
    await act(async () => undefined);
    expect(calls.filter((call) => call.operation !== 'progress' && call.operation !== 'graph_changes_after' && call.operation !== 'since_each' && !WINDOW_OPERATIONS.includes(call.operation))).toEqual([]);
  });
});

// The Stories tree with every node at its place in the story map, where its edits find it.
function answerStoriesToEdit() {
  const branches = new Map<string, ExplorerEntryData>();
  const placed = (shown: ExplorerEntryData, above: string): ExplorerEntryData => {
    const path = [above, shown.node.name.toLowerCase().replace(/ /g, '-')].filter(Boolean).join('/');
    const node = { ...shown.node, path, source: { file: '.context/story-map.md', start_line: 1, end_line: 1 }, file_named_by_tools: '.context/story-map.md' };
    const entry = { ...shown, node, children: shown.children.map((child) => placed(child, path)) };
    branches.set(node.node_id, entry);
    return entry;
  };
  const epic = placed(sent(storiesTree.children[0] as Entry) as ExplorerEntryData, '');
  answeredInstead.set('graph_trees', () => treesSent([{ ...(sent(storiesTree as Entry) as ExplorerEntryData), children: [epic] }]));
  answeredInstead.set('graph_branch', (body) => branches.get(String(body.node_id)));
  answeredInstead.set('show', (_body, url) => shownAt(url ?? '', branches));
}

// What a node's show tool answers (PersistentNode.show): the node at the path its route names, with its description and
// the nodes under it in the list its kind keeps them in.
const DESCRIBED = 'Where a new User starts.';
function shownAt(url: string, branches: Map<string, ExplorerEntryData>) {
  const path = shownPath(url);
  return shownOf([...branches.values()].find((each) => each.node.path === path)!, path);
}

// The path a show route names: /<kind>/<file>/<path>/show.
function shownPath(url: string): string {
  return decodeURIComponent(url.split('/').at(-2) ?? '');
}

function shownOf(entry: ExplorerEntryData, path: string) {
  const under = entry.children.map((child) => child.node);
  return { ...entry.node, file: entry.node.file_named_by_tools, read_path: path, description_text: DESCRIBED, epics: under, stories: under, scenarios: under, steps: [], examples: [], ands: [], increments: [], text: entry.node.name, keyword: 'When', story_type: 'user', actor: 'User', acceptance_tests: [], scenarios_files: [] };
}

// Types name in the Node Editor's Rename field and presses Enter.
async function renameInEditor(user: UserEvent, name: string) {
  const field = within(await screen.findByTestId('node-editor')).getByRole('textbox', { name: 'Rename' });
  await user.clear(field);
  await user.type(field, `${name}{Enter}`);
}

// graph.batch answering each rename as the graph does: the node it changed where the tree shows it now, under its new
// name, id and path (EditAnswered.changed), closed, with leftOut children left out; and its show tool answering it at
// that path, as the Node Editor reads it once renamed (card 33a1e73010e0: the show of a renamed epic found no node, and
// its failure was left unhandled in the run).
function answerRenamesAsChanged(leftOut = 0) {
  const renamed = new Map<string, ExplorerEntryData>();
  const shown = answeredInstead.get('show');
  answeredInstead.set('show', (body, url) => {
    const entry = renamed.get(shownPath(url ?? ''));
    return entry ? shownOf(entry, entry.node.path) : shown?.(body, url);
  });
  answeredInstead.set('batch', (body) => {
    const edits = (body.edits as { tool: string; arguments: Record<string, string> }[]).map(({ tool, arguments: { file, read_path, name } }) => {
      const path = [...read_path.split('/').slice(0, -1), name.toLowerCase().replace(/ /g, '-')].join('/');
      const node = { node_id: `epic:${path}`, name, type: 'Epic', type_label: 'Epic', practice: 'stories', source: { file, start_line: 1, end_line: 1 }, path, file_named_by_tools: file };
      const entry = { node, label: name, children: [], rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], edge: null, children_left_out: leftOut, creations: [] };
      renamed.set(path, entry as unknown as ExplorerEntryData);
      return { tool, position: 1, failure: '', refusal: '', told: {}, made: [], changed: [{ entry, under: 'stories', after: '' }] };
    });
    return { edits, answer: null, failed: false, files_written: [], files_waiting: [], formats_written: [], first_position: 1, last_position: 1 };
  });
}

// The renames sent through graph.batch, in order.
function renamesSent(): { tool: string; arguments: Record<string, string> }[] {
  return calls.filter((call) => call.operation === 'batch').flatMap((call) => call.body.edits as { tool: string; arguments: Record<string, string> }[]).filter((edit) => edit.tool.endsWith('.rename'));
}

describe('a Stories node in the Knowledge Graph', () => {
  it('should show in the Node Editor once it is chosen, as the node chosen last', async () => {
    const user = userEvent.setup();
    answerStoriesToEdit();
    await openStories(user);
    await user.click(screen.getByText('Onboard'));
    expect(within(await screen.findByTestId('node-editor')).getByRole('heading').textContent).toBe('Edit Onboard');
  });

  it('should turn the Node Editor on and show the node from Edit on its entry', async () => {
    const user = userEvent.setup();
    const showEditor = vi.fn();
    answerStoriesToEdit();
    render(<PanesOfPage showEditor={showEditor} />);
    await screen.findByRole('button', { name: 'Expand stories' });
    await expand(user, 'stories');
    await user.click(screen.getByRole('button', { name: 'Edit Onboard' }));
    expect([showEditor.mock.calls.length, within(screen.getByTestId('node-editor')).getByRole('heading').textContent]).toEqual([1, 'Edit Onboard']);
  });

  // The person, 2026-12-16: "why is the word edit at the end of every title? we have an edit image".
  it('should draw one ✎ on an entry, titled Edit and its name, and no word Edit', async () => {
    const user = userEvent.setup();
    answerStoriesToEdit();
    await openStories(user);
    const row = screen.getByText('Onboard').closest('.tree-row') as HTMLElement;
    const buttons = [...row.querySelectorAll('button')];
    expect([buttons.filter((button) => button.textContent === '✎').map((button) => button.getAttribute('aria-label')), buttons.some((button) => button.textContent === 'Edit')]).toEqual([['Edit Onboard'], false]);
  });

  // Card dd2a52877138: the trees were read whole again after every edit, 10-18 s on this repository's graph; the answer
  // says where the node stands now.
  it("should rename the node through graph.batch with its own rename tool, never reading the trees again", async () => {
    const user = userEvent.setup();
    answerStoriesToEdit();
    answerRenamesAsChanged();
    await openStories(user);
    await user.click(screen.getByText('Onboard'));
    const treesRead = calls.filter((call) => call.operation === 'graph_trees').length;
    await renameInEditor(user, 'Join');
    await waitFor(() => expect(renamesSent()).toEqual([{ tool: 'epic.rename', arguments: { file: '.context/story-map.md', read_path: 'onboard', name: 'Join' } }]));
    await waitFor(() => expect(within(screen.getByTestId('node-editor')).getByRole('heading').textContent).toBe('Edit Join'));
    expect(calls.filter((call) => call.operation === 'graph_trees').length).toBe(treesRead);
  });

  // GitHub #271: the Node Editor kept the node as it was before its rename, so a second rename named the old path.
  it('should name the new path when the node is renamed a second time from the Node Editor', async () => {
    const user = userEvent.setup();
    answerStoriesToEdit();
    answerRenamesAsChanged();
    await openStories(user);
    await user.click(screen.getByText('Onboard'));
    await renameInEditor(user, 'Join');
    await waitFor(() => expect(within(screen.getByTestId('node-editor')).getByRole('heading').textContent).toBe('Edit Join'));
    await renameInEditor(user, 'Enroll');
    await waitFor(() => expect(renamesSent().map((edit) => edit.arguments.read_path)).toEqual(['onboard', 'join']));
  });

  // From Answers on 7cb1cce2f532: a renamed story's own story test moves to the new name's folder under a new id, which
  // the answer does not name, so the branch the person had open is read again under the new path.
  it('should read the branch of a renamed node again under its new id when it was open', async () => {
    const user = userEvent.setup();
    answerStoriesToEdit();
    answerRenamesAsChanged(1);
    const batch = answeredInstead.get('batch')!;
    const readBefore = answeredInstead.get('graph_trees')!;
    let renamed: ExplorerEntryData | null = null;
    answeredInstead.set('batch', async (body) => {
      const answered = await batch(body);
      renamed = (answered as BatchAnsweredData).edits[0].changed[0].entry;
      return answered;
    });
    answeredInstead.set('graph_trees', (body) => (renamed ? treesSent([{ ...(sent(storiesTree as Entry) as ExplorerEntryData), children: [renamed] }]) : readBefore(body)));
    await openStories(user);
    await expand(user, 'Onboard');
    await user.click(screen.getByText('Onboard'));
    await renameInEditor(user, 'Join');
    await waitFor(() => expect(calls.filter((call) => call.operation === 'graph_branch').map((call) => call.body.node_id)).toContain('epic:join'));
  });

  it('should draw the new name on the tree at once, before the graph answers', async () => {
    const user = userEvent.setup();
    answerStoriesToEdit();
    answeredInstead.set('batch', () => new Promise(() => undefined));
    await openStories(user);
    await user.click(screen.getByText('Onboard'));
    await renameInEditor(user, 'Join');
    const tree = screen.getByTestId('node-editor').closest('body')!.querySelector('.explore-knowledge-graph') as HTMLElement;
    await waitFor(() => expect([within(tree).queryByText('Join') !== null, screen.getByTestId('edit-saving').textContent]).toEqual([true, 'Saving…']));
  });

  it('should say Saved once the rename answers', async () => {
    const user = userEvent.setup();
    answerStoriesToEdit();
    answerRenamesAsChanged();
    await openStories(user);
    await user.click(screen.getByText('Onboard'));
    await renameInEditor(user, 'Join');
    await waitFor(() => expect(screen.getByTestId('edit-saving').textContent).toBe('Saved'));
  });

  // Card 087f5bcfa356: a remove whose answer says why the node stays, a story test in a language the session did not
  // choose still holding the scenario, said only Saved, so the node stayed with no word why.
  it('should say only Saved in the pane, and what a remove left in the code on the panel', async () => {
    const user = userEvent.setup();
    answerStoriesToEdit();
    const left = 'story_tests/onboard/create_account_story.test.ts still holds the scenario: typescript is not chosen';
    answeredInstead.set('batch', () => ({ edits: [{ tool: 'scenario.remove', position: 1, failure: '', refusal: '', told: { code_left: [left] }, made: [], changed: [] }], answer: null, failed: false, files_written: [], files_waiting: [], formats_written: [], first_position: 1, last_position: 1 }));
    await openStories(user);
    await expand(user, 'Onboard');
    await expand(user, 'Create Account');
    const row = screen.getByText('Create account').closest('.tree-row') as HTMLElement;
    const confirmed = vi.spyOn(window, 'confirm').mockReturnValue(false);
    await user.click(within(row).getByTestId('node-remove'));
    await user.click(screen.getByTestId('node-remove-yes'));
    confirmed.mockRestore();
    await waitFor(() => expect([screen.getByTestId('edit-saving').textContent, screen.queryByTestId('edit-saving-note'), failures.shown.map((shown) => shown.failure).at(-1)]).toEqual(['Saved', null, `Saved in the Knowledge Graph, with this to look at: Code left:\n${left}`]));
  });

  it('should leave the Node Editor saying to choose a node until one is chosen', async () => {
    const user = userEvent.setup();
    answerStoriesToEdit();
    await openStories(user);
    expect([screen.getByTestId('node-editor').querySelector('.node-editor-note')?.textContent, screen.getByTestId('node-editor').querySelectorAll('input, textarea, select').length]).toEqual(['Choose a node in any pane, or press Edit on one, to edit it here.', 0]);
  });

  it('should draw no editor above the tree of the Knowledge Graph', async () => {
    const user = userEvent.setup();
    answerStoriesToEdit();
    await openStories(user);
    await user.click(screen.getByText('Onboard'));
    expect(screen.getByTestId('node-editor').closest('.explore-knowledge-graph')).toBeNull();
  });

  it.each([['Onboard', []], ['Create Account', ['Onboard']], ['Create account', ['Onboard', 'Create Account']], ['when the User creates their account', ['Onboard', 'Create Account', 'Create account']]])('should show what the graph holds of %s, read from the node, and leave nothing out', async (name, above) => {
    const user = userEvent.setup();
    answerStoriesToEdit();
    await openStories(user);
    for (const entry of above) await expand(user, entry);
    await user.click(screen.getByText(name));
    const editor = await screen.findByTestId('node-editor');
    await waitFor(() => expect(editor.textContent?.includes(DESCRIBED) || [...editor.querySelectorAll('input')].some((input) => input.value === DESCRIBED)).toBe(true));
    expect(editor.querySelector('.node-editor-note')).toBeNull();
  });

  it.each([['Onboard', []], ['Create Account', ['Onboard']], ['Create account', ['Onboard', 'Create Account']], ['when the User creates their account', ['Onboard', 'Create Account', 'Create account']]])('should offer no Remove for %s, which its tree entry asks about first', async (name, above) => {
    const user = userEvent.setup();
    answerStoriesToEdit();
    await openStories(user);
    for (const entry of above) await expand(user, entry);
    await user.click(screen.getByText(name));
    const editor = await screen.findByTestId('node-editor');
    expect([...editor.querySelectorAll('button')].map((button) => button.textContent)).not.toContain('Remove');
  });

  it('should add a child with Add Child To in the Node Editor, never reading the trees again', async () => {
    const user = userEvent.setup();
    answerStoriesToEdit();
    await openStories(user);
    await user.click(screen.getByText('Onboard'));
    const editor = await screen.findByTestId('node-editor');
    const treesRead = calls.filter((call) => call.operation === 'graph_trees').length;
    await user.click(within(editor).getByRole('button', { name: 'Add to Onboard' }));
    await user.click(within(editor).getByRole('button', { name: 'Add Story to Onboard' }));
    await user.type(within(editor).getByRole('textbox', { name: 'New Story' }), 'Reset Password{Enter}');
    await waitFor(() => expect(storyAdded()?.arguments.name).toBe('Reset Password'));
    await new Promise((settled) => setTimeout(settled, 0));
    expect(calls.filter((call) => call.operation === 'graph_trees').length).toBe(treesRead);
  });

  it('should keep what the page knows of the node, its name and the link to its file', async () => {
    const user = userEvent.setup();
    answerStoriesToEdit();
    await openStories(user);
    await user.click(screen.getByText('Onboard'));
    const fields = (await screen.findByTestId('node-editor')).querySelector('.cdd-fields');
    expect([fields?.textContent?.includes('NameOnboard'), fields?.textContent?.includes('.context/story-map.md')]).toEqual([true, true]);
  });
});

describe('the + on an entry of the tree', () => {
  async function openOnPlus() {
    const user = userEvent.setup();
    answerStoriesToEdit();
    await openStories(user);
    return { user, plus: screen.getByRole('button', { name: 'Add to Onboard' }) };
  }
  const offered = () => screen.queryAllByRole('button', { name: /^Add .+ to Onboard$/ }).map((choice) => choice.textContent);

  it('should offer nothing until it is clicked', async () => {
    await openOnPlus();
    expect(offered()).toEqual([]);
  });

  it('should offer what can be added to the node, each as a button, once it is clicked', async () => {
    const { user, plus } = await openOnPlus();
    await user.click(plus);
    expect([offered(), plus.getAttribute('aria-expanded')]).toEqual([['Sub-epic', 'Story'], 'true']);
  });

  // A background's add needs its givens, which the + does not ask for, so only the scenario is offered (card 3671468d4620).
  it('should offer on a story what its Python class declares a name alone adds, a scenario', async () => {
    const { user } = await openOnPlus();
    await expand(user, 'Onboard');
    await user.click(screen.getByRole('button', { name: 'Add to Create Account' }));
    expect(screen.getAllByRole('button', { name: /^Add .+ to Create Account$/ }).map((choice) => choice.textContent)).toEqual(['Scenario']);
  });

  it('should close when the mouse leaves it', async () => {
    const { user, plus } = await openOnPlus();
    await user.click(plus);
    await user.hover(screen.getByText('Onboard'));
    expect(offered()).toEqual([]);
  });

  it('should open from the keyboard, with its choices next', async () => {
    const { user, plus } = await openOnPlus();
    plus.focus();
    await user.keyboard('{Enter}');
    await user.tab();
    expect(document.activeElement?.getAttribute('aria-label')).toBe('Add Sub-epic to Onboard');
  });

  it('should close on Escape, with the focus on the + again', async () => {
    const { user, plus } = await openOnPlus();
    plus.focus();
    await user.keyboard(' ');
    await user.tab();
    await user.keyboard('{Escape}');
    expect([offered(), document.activeElement]).toEqual([[], plus]);
  });

  it('should close when the focus leaves it', async () => {
    const { user, plus } = await openOnPlus();
    plus.focus();
    await user.keyboard('{Enter}');
    act(() => screen.getByRole('button', { name: /Collapse stories/ }).focus());
    expect(offered()).toEqual([]);
  });

  it('should keep the field for the name, and what was typed, when the mouse leaves', async () => {
    const { user, plus } = await openOnPlus();
    await user.click(plus);
    await user.click(screen.getByRole('button', { name: 'Add Story to Onboard' }));
    await user.type(screen.getByRole('textbox', { name: 'New Story' }), 'Reset Pass');
    await user.hover(screen.getByText('Onboard'));
    expect(screen.getByRole<HTMLInputElement>('textbox', { name: 'New Story' }).value).toBe('Reset Pass');
  });

  it("should add the child through the node's own node tool, sent through graph.batch", async () => {
    const { user, plus } = await openOnPlus();
    await user.click(plus);
    await user.click(screen.getByRole('button', { name: 'Add Story to Onboard' }));
    await user.type(screen.getByRole('textbox', { name: 'New Story' }), 'Reset Password{Enter}');
    await waitFor(() => expect(storyAdded()).toMatchObject({ tool: 'epic.new_story', arguments: { name: 'Reset Password' } }));
  });
});

// The edit graph.batch was sent to add a story, as every + of the tree and the Node Editor sends one.
function storyAdded(): { tool: string; arguments: Record<string, string> } | undefined {
  const edits = calls.filter((call) => call.operation === 'batch').flatMap((call) => call.body.edits as { tool: string; arguments: Record<string, string> }[]);
  return edits.find((edit) => edit.tool === 'epic.new_story');
}

// Opens the pane on its Stories tree alone.
async function openStories(user: UserEvent) {
  render(<PanesOfPage />);
  await screen.findByRole('button', { name: 'Expand stories' });
  await expand(user, 'stories');
}
