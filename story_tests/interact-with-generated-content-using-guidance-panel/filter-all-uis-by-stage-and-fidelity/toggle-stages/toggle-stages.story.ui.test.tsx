/**
 * Toggle Stages, the scenario the page decides: the stages the guidance panel draws, each with its mark, the chosen ones
 * pressed and filled, and a press drawn as the stage answers it (SelectionFollowed.toggle -> SessionStage.enable).
 * Run by the guidance panel app's vitest. What the session decides, which stages are chosen and
 * what they turn on, is proven in toggle_stages_story.test.py beside this file.
 *
 * Story: Toggle Stages (.context/story-map.md, Filter All UIs By Stage And Fidelity).
 */
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { useEffect, useReducer } from 'react'
import { afterAll, describe, expect, it } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'
import type { GuidanceSelectionData, SessionData } from '../../../../space/session/web/generated/session'
import { GuidanceSelectionView } from '@session-practices-web/guidance-selection-view'

import { GuidancePanel } from '../../../../panel/apps/guidance_panel/guidance-panel'
import type { PageApi } from '@cdd/cdd-page-api'
import { PageLink } from '../../../../panel/apps/guidance_panel/page-link'

const REPO = 'C:/dev/abd-cdd'
const STAGES = ['Discovery', 'Specification', 'Implementation', 'Hardening']

// The session checkout-flow, which works in the repo's own checkout, with Stories and DDD on.
const CHECKOUT_FLOW = { name: 'checkout-flow', session_file: '.sessions/checkout-flow/session.json', title: 'Checkout flow', repo_name: 'abd-cdd', branch: 'main', is_repository: true, root: REPO, scope: '', parent: '', workpath: '', practices: { every: [] }, handoff: '' } as unknown as SessionData

// checkout-flow's guidance selection with chosen the stages chosen, as session.guidance_selection answers it.
const selection = (version: number, chosen: string[]): GuidanceSelectionData =>
  ({
    version,
    is_stage_chosen: true,
    stages: STAGES.map((title) => ({ session_file: CHECKOUT_FLOW.session_file, name: title.toLowerCase(), title, enabled: chosen.includes(title) })),
    covered_stages: chosen,
    practices: [],
    violation_counts: {},
    formats: { session_file: CHECKOUT_FLOW.session_file, every: [], names: [], enabled: [], master: '', leading: [] },
    fidelities: [],
    files_shown: 'session',
    rules: [],
    is_cross_file: false,
    shows_scenarios: true,
    change_count: 0,
    changes_mark: '',
  }) as unknown as GuidanceSelectionData

// A CDD server holding checkout-flow's guidance selection: it answers the selection, and a stage pressed is enabled
// beside those chosen, or no longer, as SessionStage.enable does, answering the stage as it left it. The waiting read of
// the next change never answers, so only a press changes what the panel draws.
class StagesServer implements CddApi {
  readonly calls: { path: string; body: Record<string, unknown> }[] = []
  chosen = ['Specification']
  version = 1

  openOn(): void {}

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    this.calls.push({ path, body })
    if (path === '/sessions/show') return { names: [CHECKOUT_FLOW.name], open_session: CHECKOUT_FLOW } as Result
    if (path.endsWith('/guidance-selection-after')) return new Promise<Result | null>(() => undefined)
    if (path.endsWith('/guidance-selection')) return selection(this.version, this.chosen) as Result
    const stage = /^\/session-stage\/[^/]+\/([^/]+)\/enable$/.exec(path)
    if (stage) {
      const title = STAGES.find((each) => each.toLowerCase() === stage[1]) ?? ''
      this.chosen = body.is_enabled ? STAGES.filter((each) => [...this.chosen, title].includes(each)) : this.chosen.filter((each) => each !== title)
      this.version += 1
      return selection(this.version, this.chosen).stages.find((each) => each.title === title) as Result
    }
    return null
  }
}

// The guidance panel's stages as guidance-panel-view.tsx draws them, over panel.
function StagesOfPanel({ panel }: { panel: GuidancePanel }) {
  const [, redraw] = useReducer((drawn: number) => drawn + 1, 0)
  useEffect(() => panel.onChanged(redraw), [panel])
  return (
    <header className="guidance-panel" aria-label="Guidance panel">
      <GuidanceSelectionView selection={panel.selection.guidance} onToggle={(part, name) => void panel.selection.toggle(part, name)} onOpenViolations={() => undefined} />
    </header>
  )
}

const stageButtons = (): HTMLButtonElement[] => within(screen.getByRole('group', { name: 'Stages' })).getAllByRole('button')
const pressed = (): string[] => stageButtons().filter((button) => button.getAttribute('aria-pressed') === 'true').map((button) => button.querySelector('.stage-name')?.textContent ?? '')

// One scenario's steps share the page they draw, each step an it.
describe('Toggle Stages', () => {
  describe('Show every stage in the guidance panel, the chosen ones pressed', () => {
    const server = new StagesServer()
    let panel: GuidancePanel
    afterAll(cleanup)

    it("Given checkout-flow's guidance selection has the stage Specification chosen", () => {
      expect(server.chosen).toEqual(['Specification'])
    })

    it('When the Person opens the guidance page on checkout-flow', async () => {
      panel = new GuidancePanel(server as unknown as PageApi, new PageLink(''), () => undefined)
      render(<StagesOfPanel panel={panel} />)
      await panel.open()
      await screen.findByRole('group', { name: 'Stages' })
    })

    it('Then the guidance panel draws the stages Discovery, Specification, Implementation and Hardening in that order, each with its mark', () => {
      expect(stageButtons().map((button) => button.textContent)).toEqual(['⌕Discovery', '▤Specification', '⚙Implementation', '⛨Hardening'])
    })

    // The stylesheet fills a stage drawn is-shown with the accent (guidance-page.css, .stage-toggle.is-shown), as the
    // mockup fills the chosen stage (GuidancePanelView.dc.html).
    it('And only Specification is drawn pressed, filled orange', () => {
      expect([pressed(), stageButtons().filter((button) => button.classList.contains('is-shown')).length]).toEqual([['Specification'], 1])
    })

    it('When the Person chooses the stage Implementation too in the guidance panel', () => {
      fireEvent.click(stageButtons()[2])
    })

    it('Then Specification and Implementation are drawn pressed, as the session answers the press', async () => {
      await waitFor(() => expect(pressed()).toEqual(['Specification', 'Implementation']))
      expect(server.calls.filter(({ path }) => path.startsWith('/session-stage/')).map(({ path, body }) => [path, body])).toEqual([[`/session-stage/${encodeURIComponent(CHECKOUT_FLOW.session_file)}/implementation/enable`, { is_enabled: true }]])
    })
  })
})
