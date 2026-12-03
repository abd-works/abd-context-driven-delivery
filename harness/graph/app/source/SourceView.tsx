import Editor, { type Monaco, type OnMount } from '@monaco-editor/react';
import type { editor as monaco } from 'monaco-editor';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { CallCatalog } from './call-expansion';
import { LINE_HEIGHT, useCallouts, type CalloutsWithin, type GoToFile, type SourceCallout } from './source-callouts';
import { foldMarkdownHeadings, keepHeadingFolds, useOpenAround, type SourceLines } from './source-folding';
import type { NodeSourceData } from '@cdd/harness/graph/graph';
import { FixButton } from './FixButton';
import type { ViolationFixes } from './violation-prompt';
import type { ViolationFocus, ViolationPlace } from '../graph/graph-selection';
import './source.css';

// The room the editor keeps above and below its lines.
const SOURCE_PADDING = 16;

type Decoration = monaco.IModelDeltaDecoration;

export type SourceRule = {
  name: string;
  status?: string;
  messages: string[];
};

export type SourceEditorInstance = Parameters<OnMount>[0];

// What a page showing a whole file adds to the view: the lines to open, such as the nodes selected in the graph, around
// which every other fold closes; the language the file is in; whether calls and classes the code names open in place,
// which a story test's page turns off, since its callouts are its steps' own; the callouts it opens in place itself;
// whether long lines wrap, or scroll sideways (shift+wheel or a sideways swipe, since the page, not the editor, scrolls
// up and down); and the editor and its Monaco once made, so the page can add its own gutter marks (each with the class
// SOURCE_MARK) and menu actions, such as the Files app's comments, and bind its shortcuts. The file folds as Monaco folds
// its language, by its classes, functions and blocks, and markdown by the heading folds the session read for its source. The callouts on the lines expandLines
// names open as the page asks, such as a node selected in the graph through a connector.
type SourceHostProps = {
  openAround?: SourceLines[];
  language?: string;
  keepGlyphMargin?: boolean;
  wordWrap?: boolean;
  callouts?: SourceCallout[];
  expandLines?: number[];
  onGoToFile?: GoToFile;
  opensCalls?: boolean;
  onEditor?: (editor: SourceEditorInstance, monacoApi: Monaco) => void;
};

export const SOURCE_MARK = 'source-mark';

const NO_LINES: SourceLines[] = [];
const NO_CALLOUTS: SourceCallout[] = [];
const NO_LINE_NUMBERS: number[] = [];
const NO_MEMBERS: NodeSourceData[] = [];
// A text in no language Monaco reads as code holds no calls.
const PROSE_LANGUAGES = new Set(['markdown', 'plaintext']);

type SourceViewProps = SourceHostProps & {
  source: NodeSourceData | null;
  // Why there is no source to show for a selected node; empty while no node is selected.
  note?: string;
  violation: ViolationFocus | null;
  rules: SourceRule[];
  activeRule: string;
  onSelectRule?: (name: string) => void;
  // What Fix this one and Fix rule on the broken rule's banner do; with none, the banner offers no fix.
  fixes?: ViolationFixes;
};

export function SourceView({ source, note = '', violation, rules = [], activeRule = '', onSelectRule = () => undefined, fixes, ...host }: SourceViewProps) {
  return (
    <div className="panel" data-testid="source-file">
      {source ? (
        <SourceEditor source={source} violation={violation} rules={rules} activeRule={activeRule} onSelectRule={onSelectRule} fixes={fixes} {...host} />
      ) : (
        <p className="empty-state">{note || 'Select a node'}</p>
      )}
    </div>
  );
}

type SourceEditorProps = SourceHostProps & {
  source: NodeSourceData;
  violation: ViolationFocus | null;
  rules: SourceRule[];
  activeRule: string;
  onSelectRule?: (name: string) => void;
  fixes?: ViolationFixes;
};

function SourceEditor({ source, violation, rules, activeRule, onSelectRule, fixes, openAround = NO_LINES, language = '', keepGlyphMargin = false, wordWrap = false, callouts = NO_CALLOUTS, expandLines = NO_LINE_NUMBERS, onGoToFile, opensCalls = true, onEditor }: SourceEditorProps) {
  const file = source.node.source?.file ?? '';
  const text = source.text ?? '';
  const origin = source.node.source?.start_line || 1;
  const shownLanguage = language || languageFor(file);
  const [editor, setEditor] = useState<SourceEditorInstance | null>(null);
  const [contentHeight, setContentHeight] = useState(0);
  const { shown, within } = useSourceCallouts(source, shownLanguage, callouts, opensCalls);
  const editorLineOf = useCallback((fileLine: number) => fileLine - origin + 1, [origin]);
  useCallouts(editor, shown, within, editorLineOf, expandLines, onGoToFile);
  useOpenAround(editor, openAround, text);
  useLineMarks(editor, origin, text, violation, openAround);
  useEffect(() => {
    if (editor) keepHeadingFolds(editor.getModel(), source.heading_folds, origin);
  }, [editor, source.heading_folds, origin]);
  const onMount: OnMount = (made, monacoApi) => {
    keepHeadingFolds(made.getModel(), source.heading_folds, origin);
    foldMarkdownHeadings(monacoApi);
    made.onDidContentSizeChange((size) => setContentHeight(size.contentHeight));
    made.getDomNode()?.addEventListener('wheel', (event) => scrollSideways(made, event), { passive: false });
    setEditor(made);
    onEditor?.(made, monacoApi);
  };
  return (
    <section className="knowledge-graph-panel source-snippet" data-open="true" data-file={file}>
      <SourceRulesView rules={rules} activeRule={activeRule} onSelectRule={onSelectRule} />
      {violation ? <ViolationBannerView key={violationKeyOf(violation)} violation={violation} source={source} fixes={fixes} /> : null}
      <p className="source-path">{file || source.node.name}</p>
      <div className="panel-source" data-testid="source-excerpt">
        <Editor
          height={contentHeight ? contentHeight + SOURCE_PADDING : sourceHeight(text)}
          language={shownLanguage}
          theme={document.documentElement.dataset.theme === 'engineering' ? 'vs-dark' : 'vs'}
          value={text}
          onMount={onMount}
          options={{
            readOnly: true,
            domReadOnly: true,
            folding: true,
            foldingStrategy: 'auto',
            showFoldingControls: 'mouseover',
            minimap: { enabled: false },
            scrollBeyondLastLine: false,
            wordWrap: wordWrap ? 'on' : 'off',
            fontFamily: "'JetBrains Mono', ui-monospace, monospace",
            fontSize: 13,
            lineHeight: LINE_HEIGHT,
            glyphMargin: keepGlyphMargin || shown.length > 0,
            lineNumbers: (line: number) => String(origin + line - 1),
            scrollbar: { handleMouseWheel: false, alwaysConsumeMouseWheel: false, horizontal: 'auto', horizontalScrollbarSize: 10 },
          }}
        />
      </div>
    </section>
  );
}

// The callouts the source shows: the page's own, then, while the code may open calls, each call and class the graph's
// edges reach from its lines, its own and its members'; and the callouts inside an open one, those its own lines reach.
function useSourceCallouts(source: NodeSourceData, language: string, callouts: SourceCallout[], opensCalls: boolean): { shown: SourceCallout[]; within: CalloutsWithin } {
  const members = source.members ?? NO_MEMBERS;
  const catalog = useMemo(() => new CallCatalog([source, ...members]), [source, members]);
  const isCode = !PROSE_LANGUAGES.has(language);
  const shown = useMemo(() => {
    const own = opensCalls && isCode ? catalog.calloutsIn({ file: source.node.source?.file ?? '', startLine: source.node.source?.start_line || 1, text: source.text ?? '' }, [source.node.node_id]) : [];
    return [...callouts, ...own];
  }, [catalog, callouts, opensCalls, isCode, source]);
  const within = useMemo(() => calloutsWithin(catalog), [catalog]);
  return { shown, within };
}

// The lines of every place the broken rule chosen names and of the nodes the page asked to show, marked whole.
function useLineMarks(editor: SourceEditorInstance | null, origin: number, text: string, violation: ViolationFocus | null, openAround: SourceLines[]): void {
  useEffect(() => {
    if (!editor) return;
    const lastLine = origin + text.split('\n').length - 1;
    const violationLines = (violation?.places ?? []).map((place) => ({ start: place.startLine ?? origin, end: place.endLine ?? place.startLine ?? lastLine }));
    const selected = openAround.filter((lines) => lines.start > origin || lines.end < lastLine);
    const marks = editor.createDecorationsCollection([...linesMarked(violationLines, origin, 'violation-highlight'), ...linesMarked(selected, origin, 'selected-lines')]);
    return () => marks.clear();
  }, [editor, origin, text, violation, openAround]);
}

// Each editor line of each span, marked whole.
function linesMarked(spans: SourceLines[], origin: number, className: string): Decoration[] {
  const lines = spans.filter((span) => span.start >= 1).flatMap((span) => Array.from({ length: Math.max(span.start, span.end) - span.start + 1 }, (_, index) => span.start + index - origin + 1));
  return lines.map((line) => ({ range: { startLineNumber: line, startColumn: 1, endLineNumber: line, endColumn: 1 }, options: { isWholeLine: true, className } }));
}

function SourceRulesView({ rules, activeRule, onSelectRule }: { rules: SourceRule[]; activeRule: string; onSelectRule?: (name: string) => void }) {
  if (!rules.length) return null;
  return (
    <div className="source-rules" data-testid="source-rules">
      {rules.map((rule) => (
        <button
          key={rule.name}
          type="button"
          className={['source-rule', rule.status ?? '', rule.name === activeRule ? 'is-active' : ''].filter(Boolean).join(' ')}
          title={rule.messages.join('\n') || undefined}
          onClick={() => onSelectRule?.(rule.name)}
        >
          {rule.name}
        </button>
      ))}
    </div>
  );
}

// A banner shows one broken rule at its places; another rule, or the same rule at other places, starts a fresh banner.
const violationKeyOf = (violation: ViolationFocus): string => `${violation.rule}:${violation.places.map((place) => `${place.startLine ?? ''}-${place.endLine ?? ''}`).join(',')}`;

// The broken rule chosen, with Fix rule where the page fixes a whole rule at once, then each place it is broken: what it
// says is wrong there, its lines, and Fix this one, which hands the page that place to fix.
function ViolationBannerView({ violation, source, fixes }: { violation: ViolationFocus; source: NodeSourceData; fixes?: ViolationFixes }) {
  const fixRule = fixes?.rule;
  return (
    <div className={violation.isCandidate ? 'violation-banner is-candidate' : 'violation-banner'} data-testid="violation-banner">
      <div className="violation-banner-head">
        <p className="violation-rule">{violation.isCandidate ? `${violation.rule} · candidate for a judge to read, not an error` : violation.rule}</p>
        {fixRule ? <FixButton label="Fix rule" title="Send the fix of every place this rule is broken to the chat that opened the page" testId="violation-fix-rule" fix={() => fixRule(violation.rule)} /> : null}
      </div>
      {violation.places.map((place) => (
        <ViolationPlaceView key={`${place.startLine ?? ''}-${place.endLine ?? ''}`} rule={violation.rule} place={place} source={source} fixes={fixes} />
      ))}
    </div>
  );
}

function ViolationPlaceView({ rule, place, source, fixes }: { rule: string; place: ViolationPlace; source: NodeSourceData; fixes?: ViolationFixes }) {
  const startLine = place.startLine ?? source.node.source?.start_line ?? 1;
  const endLine = place.endLine ?? source.node.source?.end_line ?? startLine;
  const fixOne = fixes?.one;
  return (
    <div className="violation-place" data-testid="violation-place">
      <p className="violation-message">
        {place.startLine ? <span className="violation-lines">{startLine === endLine ? `Line ${startLine}` : `Lines ${startLine}-${endLine}`} </span> : null}
        {place.message}
      </p>
      {fixOne ? <FixButton label="Fix this one" title="Send the fix of this place to the chat that opened the page" testId="violation-fix-one" fix={() => fixOne({ rule, place, nodeId: source.node.node_id, startLine, endLine })} /> : null}
    </div>
  );
}

// The callouts inside an open callout, among catalog's members: the calls and classes the graph's edges reach from its
// lines; none for a section a link opens, whose own file holds its callouts, or for a missing one.
export function calloutsWithin(catalog: CallCatalog): CalloutsWithin {
  return (callout, stack) => (callout.kind === 'section' || callout.kind === 'missing' ? [] : catalog.calloutsIn({ file: callout.path, startLine: callout.startLine, text: callout.text }, stack));
}

function languageFor(file: string): string {
  if (file.endsWith('.py')) return 'python';
  if (file.endsWith('.md')) return 'markdown';
  return 'typescript';
}

// The editor leaves the wheel to the page, so the page scrolls up and down through a file as tall as it is; a sideways
// swipe, or the wheel with shift held, scrolls the editor's long lines instead, and only while they have further to go.
function scrollSideways(editor: SourceEditorInstance, event: WheelEvent): void {
  const sideways = event.shiftKey ? event.deltaY || event.deltaX : Math.abs(event.deltaX) > Math.abs(event.deltaY) ? event.deltaX : 0;
  if (!sideways) return;
  const before = editor.getScrollLeft();
  editor.setScrollLeft(before + sideways);
  if (editor.getScrollLeft() !== before) event.preventDefault();
}

function sourceHeight(text: string): number {
  return Math.max(1, text.split('\n').length) * LINE_HEIGHT + SOURCE_PADDING;
}

