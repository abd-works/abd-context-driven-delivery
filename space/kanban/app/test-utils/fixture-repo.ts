import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, readdirSync, readFileSync, realpathSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { basename, dirname, join, parse } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'

// A throwaway git repository with no remote, so nothing a spec presses can reach real work.
// On Windows it is `cbs` at the drive's root: the deepest story file under the temp folder's long name is 291 characters,
// past the 259 Windows lets the cdd server's Python open, and under `cdd-board-surface-fixture` at the drive's root it is 260.
export const fixtureRoot = process.env.BOARD_FIXTURE_ROOT ?? (process.platform === 'win32' ? join(parse(tmpdir()).root, 'cbs') : join(tmpdir(), 'cdd-board-surface-fixture'))

// The server can still be reading a file when a spec resets, and Windows will not remove one that is open.
const REMOVE_RETRIES = 20
const REMOVE_RETRY_MILLISECONDS = 100
// Where the project keeps the violations a person accepted (space/session/validation/accepted_violations.py).
const ACCEPTED_VIOLATIONS_FILE = 'violations-accepted.json'
export const STAMP = '2026-11-01T10:00:00Z'
const STORY_MAP_FILE = '.context/story-map.md'
const SOURCE_FILE = 'app/checkout/order.py'
const STORY_MAP_TEXT = ['# Check Out Order', '', '## Payment', '', '- Enter Card Details', '- Handle Payment', '- Confirm Order', ''].join('\n')

// The module that writes and reads every saved graph, in the checkout these specs belong to.
const SAVED_GRAPH_MODULE = join(fileURLToPath(new URL('.', import.meta.url)), '..', '..', '..', '..', 'harness', 'graph', 'saved_graph.py')

// The shape harness/graph/saved_graph.py writes a graph in, read from its SAVED_SHAPE_VERSION each run: the server
// reads a saved graph of any other shape as out of date and lists no rule from it, so a literal here goes stale with
// the next shape, as version 8 did when the graph moved to shape 9.
function savedShapeVersion(): number {
  const found = /^SAVED_SHAPE_VERSION = (\d+)$/m.exec(readFileSync(SAVED_GRAPH_MODULE, 'utf-8'))
  if (!found) throw new Error(`${SAVED_GRAPH_MODULE} names no SAVED_SHAPE_VERSION, so the fixture cannot write a saved graph the server reads`)
  return Number(found[1])
}

// A graph validate saved beside a report, with these practices, in the shape the server reads.
export function savedGraph(practices: Record<string, unknown>): { version: number; overlays: string[]; practices: Record<string, unknown> } {
  return { version: savedShapeVersion(), overlays: [], practices }
}

// The graph validate saved beside the story map's report.
const STORY_MAP_NODE = { node_id: 'node-1', name: '', type: 'Story', practice: 'stories', file: STORY_MAP_FILE, line: 6, end_line: 6, stage: '', facts: {} }
const STORY_MAP_HIT = { rule: 'verb-noun-format', message: 'Name the story with a verb', practice: 'stories', node_id: 'node-1', location: STORY_MAP_FILE, line: 6, end_line: 6 }
const STORY_MAP_GRAPH = savedGraph({ stories: { source_root: '', root_facts: {}, nodes: [STORY_MAP_NODE], edges: [], violations: [STORY_MAP_HIT] } })

const generated = (practice: string, fidelity: string) => `${STAMP} generate /work ${practice} ${fidelity} markdown ${practice} no-chat`
const validated = (practiceClass: string, fidelity: string) => `${STAMP} validate ${practiceClass} ${fidelity} no-chat`

export function writeInto(path: string, text: string): void {
  mkdirSync(dirname(path), { recursive: true })
  writeFileSync(path, text, 'utf-8')
}

// A session as its session.json keeps it: a child names its parent, and one pulled out of its parent says so.
export type Session = { name: string; title: string; log?: string[]; folder?: string; parent?: string; pulledOut?: boolean; tags?: string[] }

export function writeSession(root: string, { name, title, log = [], folder = name, parent = '', pulledOut = false, tags = [] }: Session): void {
  const session = join(root, '.sessions', folder)
  writeInto(join(session, 'session.json'), JSON.stringify({ name, title, scope: parent ? 'story' : 'feature', parent, pulled_out: pulledOut, tags, workpath: root, repo_path: root }))
  writeInto(join(session, 'session.log'), log.map(line => `${line}\n`).join(''))
}

function writeReport(root: string, ticket: string): void {
  const reports = join(root, '.sessions', ticket, 'validation-reports')
  writeInto(join(reports, 'stories-story-map-20261101T100000.md'), '# Graph rule validation\n')
  writeInto(join(reports, 'stories-story-map-20261101T100000.json'), JSON.stringify(STORY_MAP_GRAPH))
}

// Every behavior starts with this ticket open, as a chat that opened it leaves the sessions.
const FIRST_OPEN = 'checkout-flow'
// Where the cdd server keeps every chat's open session in its home (space/work_state.py, WorkState).
const OPEN_SESSIONS_FILE = 'open-sessions.json'

// Which session is open is kept by the cdd server in its home, never in the project, as WorkState writes it: an entry for
// the chat by its id, or for the project's folder when no chat is named, as for the board's calls. An empty name opens
// main, the default session. Written here rather than through WorkState, so a reset starts no Python. A run of specs
// sets CDD_HOME to a throwaway home; without one this would write the person's own ~/.cdd, so it refuses.
export function openSession(root: string, ticket: string, chat = ''): void {
  const home = process.env.CDD_HOME
  if (!home) throw new Error("openSession needs the run's throwaway CDD_HOME; it never writes the person's own ~/.cdd")
  const file = join(home, OPEN_SESSIONS_FILE)
  const folder = realpathSync.native(root)
  const kept = existsSync(file) ? (JSON.parse(readFileSync(file, 'utf-8')) as Record<string, Record<string, string>>) : {}
  const key = chat ? `chat:${chat}` : `folder:${folder}`
  const { session: _was, ...entry } = kept[key] ?? {}
  kept[key] = { ...entry, ...(ticket ? { session: ticket } : {}), folder }
  writeInto(file, JSON.stringify(kept, null, 2))
}

function writeSessions(root: string): void {
  writeSession(root, { name: 'checkout-flow', title: 'Checkout flow', log: [generated('stories', 'story_map'), `${STAMP} validate Stories story_map graph-rule verb-noun-format ${STORY_MAP_FILE}:6 no-chat`] })
  writeReport(root, 'checkout-flow')
  writeSession(root, { name: 'billing-report', title: 'Billing report' })
  writeSession(root, { name: 'move-me', title: 'Move me' })
  writeSession(root, { name: 'back-to-backlog', title: 'Back to backlog', log: [generated('stories', 'story_map')] })
  writeSession(root, { name: 'pricing-rules', title: 'Pricing rules', log: [`${STAMP} move Specification no-chat`, generated('stories', 'scenarios'), validated('Stories', 'scenarios')] })
  writeSession(root, { name: 'ready-to-move', title: 'Ready to move', log: [`${STAMP} done Discovery no-chat`] })
  writeSession(root, { name: 'second-spec', title: 'Second spec', log: [`${STAMP} move Specification no-chat`] })
  writeSession(root, { name: 'almost-shipped', title: 'Almost shipped', log: [`${STAMP} move Hardening no-chat`, `${STAMP} done Hardening no-chat`] })
  writeSession(root, { name: 'shipped-work', title: 'Shipped work', folder: join('_complete', 'shipped-work') })
  writeInto(join(root, '.sessions', '_backlog', 'search-the-catalog.md'), '# Search the catalog\n\nAn idea.\n')
  openSession(root, FIRST_OPEN)
}

function commitAll(root: string): void {
  const git = (...args: string[]) => execFileSync('git', args, { cwd: root, stdio: 'ignore' })
  git('init', '-b', 'main')
  git('config', 'user.name', 'Surface Spec')
  git('config', 'user.email', 'surface-spec@example.invalid')
  git('add', '-A')
  git('commit', '-m', 'Fixture')
}

// The sessions a run of specs changes go back to how they started, with no worktree or branch a click opened for a
// ticket, and no violation a spec accepted on a report. The .git folder and the committed files stay. The story tests a
// scenario copied in with this repository's real story map go too: the fixture holds none, and left there they make
// the next scenario's first show read hundreds of files into the graph.
export function resetSessions(root: string): void {
  removeWorktrees(root)
  removeTicketBranches(root)
  rmSync(join(root, '.context', ACCEPTED_VIOLATIONS_FILE), { force: true })
  rmSync(join(root, 'story_tests'), { recursive: true, force: true, maxRetries: REMOVE_RETRIES, retryDelay: REMOVE_RETRY_MILLISECONDS })
  rmSync(join(root, '.sessions'), { recursive: true, force: true, maxRetries: REMOVE_RETRIES, retryDelay: REMOVE_RETRY_MILLISECONDS })
  writeSessions(root)
}

// Worktrees a spec opened beside the repository outlive it, and a new one of the same name would collide with them.
function removeWorktrees(root: string): void {
  if (!existsSync(join(root, '.git'))) return
  const listed = execFileSync('git', ['worktree', 'list', '--porcelain'], { cwd: root, encoding: 'utf-8' }).split(/\r?\n/)
  const folders = listed.filter(line => line.startsWith('worktree ')).map(line => line.slice('worktree '.length))
  for (const folder of [...folders.slice(1), ...leftoverWorktreeFolders(root)]) rmSync(folder, { recursive: true, force: true, maxRetries: REMOVE_RETRIES, retryDelay: REMOVE_RETRY_MILLISECONDS })
  // Git keeps a removed folder registered, and will not delete a branch it still counts as checked out there.
  execFileSync('git', ['worktree', 'prune'], { cwd: root, stdio: 'ignore' })
}

// A ticket's session can still write its log into its worktree just after a reset removed it, which leaves a folder
// git no longer lists, and the next start of that ticket fails because its folder already exists. A ticket's worktree
// is the folder beside the repository named after the repository's abbreviated name, as space/repo/worktree.py names it.
function leftoverWorktreeFolders(root: string): string[] {
  const parent = dirname(root)
  const prefix = `${abbreviatedClone(basename(root))}-`
  return readdirSync(parent, { withFileTypes: true })
    .filter(entry => entry.isDirectory() && entry.name.startsWith(prefix))
    .map(entry => join(parent, entry.name))
}

// `cdd-board-surface-fixture` is `cdd-bsf`, as Worktrees._abbreviated in space/repo/worktree.py shortens it.
function abbreviatedClone(folder: string): string {
  const [first, ...rest] = folder.split(/[-_]+/).filter(Boolean)
  return rest.length ? `${first}-${rest.map(token => token[0]).join('')}` : first
}

// The board saves to git in the background after a change, so a reset right after can meet its index lock for a moment.
function gitRetried(root: string, args: string[]): void {
  for (let attempt = 1; ; attempt++) {
    try {
      execFileSync('git', args, { cwd: root, stdio: 'ignore' })
      return
    } catch (failure) {
      if (attempt >= REMOVE_RETRIES) throw failure
      Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, REMOVE_RETRY_MILLISECONDS)
    }
  }
}

// Branches a click or an activation opened for a ticket; main is the fixture's own, and git deletes no branch the
// fixture has checked out, so it goes back to main first.
function removeTicketBranches(root: string): void {
  gitRetried(root, ['checkout', '-f', 'main'])
  const branches = execFileSync('git', ['branch', '--format=%(refname:short)'], { cwd: root, encoding: 'utf-8' }).split(/\s+/)
  for (const branch of branches.filter(name => name && name !== 'main')) execFileSync('git', ['branch', '-D', branch], { cwd: root, stdio: 'ignore' })
}

// What a repository CDD makes ignores: CDD_WRITTEN_PATTERNS in space/repo/new_repository.py, whose files CDD writes as it
// works are the list (CddWrittenFiles in space/repo/cdd_written.py) closing a ticket never warns it loses.
export const CDD_REPOSITORY_IGNORES = [
  '.claude/', '.cursor/', '.kilo/', '.mcp.json', '**/.install-state.json', '**/.install-lock', '.hook-server/',
  '.context/prompt-log.txt', '.sessions/session.json', '.sessions/main/session.json', '.sessions/main/session.log',
  '.sessions/main/validation-reports/', '**/.context/graph.json', '**/.context/graph.json*.tmp', '**/.context/graph.json*.lock',
  '.sessions/**/*.tmp', '.sessions/**/*.lock', '.sessions/**/graph.json', '.sessions/**/edited-graph.json',
  '.sessions/**/change-log.jsonl', '.sessions/**/progress-cache.json', '.sessions/**/session.err',
  '.sessions/**/last-chat-injected-rules.md', '.sessions/**/injected-rules.txt', '.sessions/**/checked-graphs/',
  '.sessions/**/chat-injections/', '.sessions/**/logs/', '.sessions/**/e2e-test-results/', '.sessions/**/_removing-*/',
  '.sessions/**/validation-reports/*.json', '.sessions/**/violation-history.jsonl', '.sessions/**/render-stamps.jsonl',
  '.sessions/**/drawn-places/', '.sessions/**/last-drawn/',
]

export function createFixtureRepo(root: string): void {
  removeWorktrees(root)
  rmSync(root, { recursive: true, force: true })
  mkdirSync(root, { recursive: true })
  writeInto(join(root, STORY_MAP_FILE), STORY_MAP_TEXT)
  // A folder of code, so a person choosing a root has a folder to pick: the story map's .context is hidden from that list.
  writeInto(join(root, SOURCE_FILE), '')
  // Session folders are the board's record, committed on main; the files CDD writes as it works stay out of git, as in
  // a repository CDD makes.
  writeInto(join(root, '.gitignore'), CDD_REPOSITORY_IGNORES.map(pattern => `${pattern}\n`).join(''))
  writeSessions(root)
  commitAll(root)
}

// A run's end: the fixture repository goes, with the worktrees opened beside it. Only a folder that is a git repository is
// removed, so a BOARD_FIXTURE_ROOT set to some other folder is never emptied.
export function removeFixtureRepo(root: string): void {
  if (!existsSync(join(root, '.git'))) return
  removeWorktrees(root)
  rmSync(root, { recursive: true, force: true, maxRetries: REMOVE_RETRIES, retryDelay: REMOVE_RETRY_MILLISECONDS })
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) createFixtureRepo(fixtureRoot)
