/**
 * The guidance page as the stories of Arrange Panes see it: the guidance panel's pane switches and error icon above the
 * row of panes, drawn by the same views and wired the same way as guidance-page.tsx and guidance-panel-view.tsx, over a
 * CDD server that answers what the guidance panel asks of the pane layout (PaneLayout.show, Pane.turn_on). Each pane's
 * UI is a stand-in, since these stories are about the row and the switches, not what a pane draws. Shared by the page
 * story tests of Show Panes Left To Right and Toggle Pane On Or Off.
 */
import { useEffect, useReducer, type ReactNode } from 'react'
import { render } from '@testing-library/react'

import type { CddApi } from '@cdd/cdd-shared'
import type { PaneData } from '@cdd/harness/panes/pane'
import type { SessionData } from '@cdd/space/session/session'
import { PanesView } from '@panes-app/panes-view'
import { PaneTogglesView } from '@panes-app/pane-toggles-view'

import { FailureIconView } from '../../../space/guidance_panel/app/failure-icon-view'
import { GuidancePanel } from '../../../space/guidance_panel/app/guidance-panel'
import { GraphFailures } from '../../../space/guidance_panel/app/knowledge-graph/graph/graph-failures'
import type { PageApi } from '../../../space/guidance_panel/app/page-api'
import { PageLink } from '../../../space/guidance_panel/app/page-link'

export const REPO = 'C:/dev/abd-cdd'
export const WORKTREE = 'C:/dev/abd-c-graph-fixes'

// The session graph-fixes of the repo abd-cdd, at the Specification stage with Stories and Clean Engineering on, as the
// scenarios' example graph-fixes gives it, working in a worktree of its own.
export const GRAPH_FIXES = { name: 'graph-fixes', session_file: '.sessions/graph-fixes/session.json', title: 'graph-fixes', repo_name: 'abd-cdd', branch: 'graph-fixes', is_repository: false, root: WORKTREE, scope: '', parent: '', workpath: '', practices: {}, handoff: '' } as unknown as SessionData

// Every pane of the page in the layout's one order, as PaneLayout._PANES lists them, each off; a test turns on those its
// Given names. A pane's kept width is the share of the row the scenarios say the layout keeps for it, none until panes
// are resized.
export type LaidPane = Omit<PaneData, 'width'> & { kept?: number }
export const pane = (kind: string, title: string, is_on: boolean, is_in_app = true, kept?: number): LaidPane => ({ kind, title, is_in_app, is_on, is_parent: false, ...(kept === undefined ? {} : { kept }) })

// The panes as PaneLayout.width_of answers them: a pane off has no share of the row; each pane on has its kept width, or
// an equal share of the panes on when it has none, shared out so the panes on add up to the whole row.
function laidOut(panes: LaidPane[]): PaneData[] {
  const on = panes.filter(({ is_on }) => is_on)
  const weight = (each: LaidPane): number => (each.is_on ? (each.kept ?? 1 / on.length) : 0)
  const whole = on.reduce((sum, each) => sum + weight(each), 0)
  return panes.map(({ kept: _kept, ...each }) => ({ ...each, width: whole ? weight({ ...each, kept: _kept }) / whole : 0 }) as PaneData)
}
export const BOARD = 'kanban'
export const STORY_UI = 'story-ui'
export const KNOWLEDGE_GRAPH = 'knowledge-graph'
export const FILE_EXPLORER = 'file-explorer'

// A CDD server holding the repo's pane layout: it answers the layout, keeps a pane turned on or off, and fails a route
// told to fail as the server's error answer does. The session's stages are never answered, so the panel waits on them
// as it does while the cdd server reads a graph, and the page shows only what these stories are about.
export class PanesServer implements CddApi {
  readonly calls: { path: string; body: Record<string, unknown> }[] = []
  readonly failing = new Set<string>()
  // The checkout every call names: the repo's, until the page opens a session that works in a checkout of its own.
  project = REPO
  // The session open in the repo's checkout, which a page opened there shows.
  readonly sessionOpen = GRAPH_FIXES
  // How each pane's app stands, by its pane's kind: starting, running, or did not start. The guidance panel asks for
  // none of it today, so a scenario that needs it fails at its Then.
  readonly apps = new Map<string, string>()

  constructor(public panes: LaidPane[]) {}

  openOn(root: string): void {
    this.project = root
  }

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    this.calls.push({ path, body })
    if (this.failing.has(path)) throw new Error('CDD did not answer')
    if (path === '/sessions/show') return { names: [this.sessionOpen.name], open_session: this.sessionOpen } as Result
    if (/^\/session\/[^/]+\/guidance-selection/.test(path)) return new Promise<Result | null>(() => undefined)
    if (path === '/pane-layout/show') return { panes: laidOut(this.panes) } as Result
    const turned = /^\/pane\/(.+)\/turn-on$/.exec(path)
    if (turned) {
      this.panes = this.panes.map((each) => (each.kind === turned[1] ? { ...each, is_on: Boolean(body.is_on) } : each))
      return laidOut(this.panes).find(({ kind }) => kind === turned[1]) as Result
    }
    return null
  }

  // Whether the guidance panel asked the pane layout to turn the pane of kind on or off.
  turnedOn(kind: string): boolean[] {
    return this.calls.filter(({ path }) => path === `/pane/${kind}/turn-on`).map(({ body }) => Boolean(body.is_on))
  }
}

// The page's guidance panel and error icon over server, as page.ts makes them.
export function openPage(server: PanesServer): { panel: GuidancePanel; failures: GraphFailures } {
  const failures = new GraphFailures(server, '')
  const panel = new GuidancePanel(server as unknown as PageApi, new PageLink(''), (failure, context) => failures.fail(failure, context))
  render(<GuidancePage panel={panel} failures={failures} />)
  return { panel, failures }
}

// What the page draws of the panel and the panes: the error icon and the pane switches of GuidancePanelView, and the row
// of panes guidance-page.tsx draws once a session is open, each pane's UI a stand-in naming it.
function GuidancePage({ panel, failures }: { panel: GuidancePanel; failures: GraphFailures }) {
  const [, redraw] = useReducer((drawn: number) => drawn + 1, 0)
  useEffect(() => panel.onChanged(redraw), [panel])
  const uis: Record<string, ReactNode> | null = panel.session ? Object.fromEntries((panel.panes ?? []).map(({ kind, title }) => [kind, <p key={kind}>{`${title} UI`}</p>])) : null
  return (
    <>
      <header className="guidance-panel" aria-label="Guidance panel">
        <PaneTogglesView panes={panel.panes ?? []} onTurn={(kind, isOn) => void panel.turnPaneOn(kind, isOn)} />
        <FailureIconView failures={failures} />
      </header>
      <PanesView panes={panel.panes} uis={uis} onMakeParent={(kind, isParent) => void panel.makePaneParent(kind, isParent)} onTurnOff={(kind) => void panel.turnPaneOn(kind, false)} />
    </>
  )
}

// The panes shown in the row below the panel, by title, from left to right.
export const rowShown = (): HTMLElement[] => Array.from(document.querySelectorAll<HTMLElement>('main.panes > section.pane'))
export const titlesShown = (): string[] => rowShown().map((section) => section.getAttribute('aria-label') ?? '')

// Each pane's share of the row, as the page draws it: its flex grow, out of the row's whole. A pane that sets no grow of
// its own would take guidance-page.css's .pane { flex: 1 1 0 }, a grow of 1, which the test's page does not load.
const CSS_PANE_GROW = 1
export function sharesShown(): number[] {
  const grows = rowShown().map((section) => (section.style.flexGrow ? Number.parseFloat(section.style.flexGrow) : CSS_PANE_GROW))
  const whole = grows.reduce((sum, grow) => sum + grow, 0)
  return grows.map((grow) => Math.round((grow / whole) * 1000) / 1000)
}
