/**
 * The failure icon and the failure dashboard as the page draws them today, shared by the page-tier story tests of Show
 * Failure Icon In Status Row and Open Failure From Its Icon. The UX map puts every interaction of both stories on the
 * Guidance page (harness/.context/ux/ux.json, the Guidance page's interactions on the failure icon and the failure
 * dashboard), and there the guidance panel's error icon (FailureIconView) and its failure list (FailuresPaneView) draw
 * them, over the page's one list of failures (GraphFailures). The chat bar's own icon (harness/chat-ui) is deferred until
 * it stands alone, and is left as it is.
 *
 * Mockups: GuidancePanelView.dc.html (the ▲ in the colour of its fix stage, pulsing on a new failure) and
 * FailureDashboardView.dc.html (one row a failure, the newest on top, with its context, its status and Send).
 */
import { FIX_READ_MS } from '@cdd/cdd-page-failures'
import { act, cleanup, render, screen, within } from '@testing-library/react'
import { afterAll, beforeAll, expect, vi } from 'vitest'

import { FailureIconView } from '../../../../../space/guidance_panel/app/failure-icon-view'
import { FailuresPaneView } from '../../../../../space/guidance_panel/app/failures-pane-view'
import { failures } from '../../../../../space/guidance_panel/app/knowledge-graph/graph/graph-page'

export { failures }

// What the page does not draw yet, each said once for every step it holds back.
export const NO_ROW_CONTEXT = 'The failure list draws each failure\'s words alone: the context it failed in, which the dashboard shows beneath them, is dropped (FailureLineView).'
export const NO_ROW_STATUS = 'The failure list draws no status on a row and no Send: the page tells the chosen chat of each failure on its own as it is met (ChatToldFailures.tellChat).'
export const NO_FIX_SAID = 'The failure list draws the colour and glyph of a fix stage, but not what the chat said of it: no "The chat is fixing this." and no root cause (FixStageView is drawn only for the files\' failures).'
export const NO_PULSE = 'The error icon does not pulse on a new failure: it takes the colour of the newest failure at once (GuidancePanelView.dc.html draws the pulse).'
export const NO_PANE_OF_FAILURE = 'The page keeps no pane for a failure (ShownPageFailure holds its words, count, when it was met and its fix stage), so no dot in the pane bar can take its colour.'

// Checks a step the page does not draw yet: the step's own assertion must fail today, for the reason named. Once the
// page draws it the check fails, saying to make the step a plain check.
export async function notYetDrawn(reason: string, assertion: () => unknown | Promise<unknown>): Promise<void> {
  let drawn = true
  try {
    await assertion()
  } catch {
    drawn = false
  }
  if (drawn) throw new Error(`Now drawn, so check it plainly: ${reason}`)
}

// The chat as the page tells it of a failure, through fix-sending.tell_failure, and the stage it reports of its fix
// through failure-fix.of, for each failure given one: the chat takes a failure given a stage and reports that stage,
// and does not take any other.
export class ChatFixing {
  readonly stages = new Map<string, { state: string; rootCause: string }>()
  readonly told: { failure: string; context: string }[] = []

  fixing(failure: string, state: string, rootCause = ''): this {
    this.stages.set(failure, { state, rootCause })
    return this
  }

  async fetch(url: string, init?: RequestInit): Promise<Response> {
    const operation = String(url).split('/').pop()?.replace(/-/g, '_') ?? ''
    const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, string>) : {}
    const payload = this.answer(operation, body)
    const text = JSON.stringify(payload)
    return { ok: true, status: 200, text: async () => text, json: async () => payload } as Response
  }

  private answer(operation: string, body: Record<string, string>): unknown {
    if (operation === 'tell_failure') {
      this.told.push({ failure: body.failure, context: body.context })
      return this.stages.has(body.failure) ? { kind: 'message', text: '' } : null
    }
    if (operation === 'of') {
      const stage = this.stages.get(body.failure)
      return { failure: body.failure, state: stage?.state ?? '', root_cause: stage?.rootCause ?? '', note: '' }
    }
    if (['join', 'leave', 'choose_sync', 'publish'].includes(operation)) return { version: 0, windows: [] }
    if (operation === 'progress') return []
    if (operation === 'since_each') return {}
    return null
  }
}

// The status row's failure icon and the failure dashboard, as the guidance page draws them.
function StatusRowWithDashboard() {
  return (
    <>
      <header data-testid="status-row">
        <FailureIconView failures={failures} />
      </header>
      <FailuresPaneView failures={failures} files={null} />
    </>
  )
}

// Takes every failure off the page, as the person's ✕ does, so each scenario starts with none.
const noFailures = () => act(() => failures.shown.forEach((shown) => failures.dismiss(shown.failure)))

// One scenario's page: the chat answers as chat does, and the page starts with no failure.
export function drawnFor(chat: ChatFixing): void {
  beforeAll(async () => {
    vi.stubGlobal('fetch', vi.fn((url: string, init?: RequestInit) => chat.fetch(url, init)))
    await noFailures()
    await act(() => failures.closeList())
    render(<StatusRowWithDashboard />)
  })
  afterAll(async () => {
    cleanup()
    await noFailures()
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })
}

// A window met failure in context: the page's failures meet it, as each window hands its failures to them.
export const raised = (failure: string, context = '') => act(() => failures.fail(failure, context))

// The page reads how far the chat has come fixing each failure it was told, as it does every FIX_READ_MS. Call
// readingFixes before the failure is raised, so its read waits on the test's clock.
export const readingFixes = () => vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
export const fixesRead = async () => {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(FIX_READ_MS + 10)
  })
  vi.useRealTimers()
}

export const failureIcon = () => within(screen.getByTestId('status-row')).getByRole('button', { name: /^Failures/ })
export const noFailureIcon = () => within(screen.getByTestId('status-row')).queryByRole('button', { name: /^Failures/ })
export const statusRowSays = () => screen.getByTestId('status-row').textContent
export const dashboard = () => screen.queryByRole('complementary', { name: 'Failures' })
export const rows = () => within(dashboard() as HTMLElement).getAllByRole('alert')
export const rowOf = (failure: string) => within(dashboard() as HTMLElement).getByText(failure).closest('li') as HTMLElement

// A row's glyph as a screen reader reads it, such as "▲ raised, red", and its colour.
export const lookOf = (row: HTMLElement) => [row.dataset.tone, within(row).getByRole('img').getAttribute('aria-label')]

export const expectRowWith = (row: HTMLElement, colour: string, icon: string, failure: string) =>
  expect([...lookOf(row), within(row).getByText(failure).textContent]).toEqual([colour, `${icon}, ${colour}`, failure])
