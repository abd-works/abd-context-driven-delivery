/**
 * The guidance panel as the stories of Sync Session Branch With Git see it: the whole GuidancePanelView, wired as
 * guidance-page.tsx wires it, over a CDD server that answers the session checkout-flow, open in its own worktree, and
 * what the panel's git row asks of the session's Repo (repo.push_commit, repo.push_to_main). Shared by the page story
 * tests of Push Work and Push Session To Main.
 *
 * The git row is drawn in GuidancePanelView.dc.html (version 6): the branch, its changes, the commit message, Push, Push to
 * main and Pull, and the push choice. guidance-panel-model.md gives it to RepoView, which composes RepoClientGenerated;
 * it is not built yet, so the panel draws no git row and these tests fail at the first step that looks for it. RepoView
 * is the Panel robot's to build (panel/apps/guidance_panel); the chat bar's PushButtonsView and PushDialogView, which it
 * replaces, stay until then.
 */
import { useEffect, useReducer } from 'react'
import { render, screen, within } from '@testing-library/react'

import type { CddApi } from '@cdd/cdd-shared'
import type { SessionData } from '../../../space/session/web/generated/session'

import { GuidancePanel } from '../../../panel/apps/guidance_panel/guidance-panel'
import { GuidancePanelView } from '../../../panel/apps/guidance_panel/guidance-panel-view'
import type { PageFailureList } from '@cdd/cdd-page-failures'
import { guidanceFailures } from '../../../panel/apps/guidance_panel/shared/page-failures'
import type { PageApi } from '@cdd/cdd-page-api'
import { PageLink } from '../../../panel/apps/guidance_panel/page-link'
import { PageLook } from '../../../panel/apps/guidance_panel/shared/page-look'

export const WORKTREE = 'C:/dev/shop-checkout-flow'
export const MESSAGE = 'Place order refuses an empty cart'

// The session checkout-flow of the repository shop, working in checkout-flow's worktree on its own branch, as the
// scenarios' examples give it.
export const CHECKOUT_FLOW = { name: 'checkout-flow', session_file: '.sessions/checkout-flow/session.json', title: 'checkout-flow', repo_name: 'shop', branch: 'checkout-flow', is_repository: true, root: WORKTREE, scope: '', parent: '', workpath: '', practices: { every: [] }, handoff: '' } as unknown as SessionData

// A commit as the Repo answers it (CommitData).
export const commit = (message: string) => ({ sha: '4f2a9c1', message, subject: message, checkout: WORKTREE, trailers: {} })

// A CDD server holding checkout-flow: it answers the session, never answers the guidance selection, so the panel shows
// only what these stories are about, and answers each Repo call by its route as told: a commit, or git's or Python's
// words for a refusal, raised as the server's error answer raises them.
export class RepoServer implements CddApi {
  readonly calls: { path: string; body: Record<string, unknown> }[] = []
  readonly answers = new Map<string, unknown>()
  readonly refusals = new Map<string, string>()

  openOn(): void {}

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    this.calls.push({ path, body })
    if (path === '/sessions/show') return { names: [CHECKOUT_FLOW.name], open_session: CHECKOUT_FLOW } as Result
    if (path.startsWith('/session/')) return new Promise<Result | null>(() => undefined)
    const refusal = this.refusals.get(path)
    if (refusal !== undefined) throw new Error(refusal)
    return (this.answers.get(path) ?? null) as Result | null
  }

  // The bodies of the calls the panel made to path.
  sent(path: string): Record<string, unknown>[] {
    return this.calls.filter((call) => call.path === path).map(({ body }) => body)
  }

  // Whether the panel called any of the Repo's operations.
  get calledRepo(): boolean {
    return this.calls.some(({ path }) => path.startsWith('/repo/'))
  }
}

// The page's guidance panel over server, as page.ts makes it, opened on checkout-flow.
export async function openPanel(server: RepoServer): Promise<{ panel: GuidancePanel; failures: PageFailureList }> {
  const failures = guidanceFailures(server, '')
  const panel = new GuidancePanel(server as unknown as PageApi, new PageLink(''), (failure, context) => failures.fail(failure, context))
  const look = new PageLook('push-story-look', 'light', (failure) => failures.fail(failure, 'look'))
  render(<Panel panel={panel} failures={failures} look={look} />)
  await panel.open()
  return { panel, failures }
}

function Panel({ panel, failures, look }: { panel: GuidancePanel; failures: PageFailureList; look: PageLook }) {
  const [, redraw] = useReducer((drawn: number) => drawn + 1, 0)
  useEffect(() => panel.onChanged(redraw), [panel])
  return <GuidancePanelView panel={panel} rightPanel={null} comments={null} look={look} failures={failures} files={null} />
}

// The guidance panel's header and the parts of its git row a Person uses.
const guidancePanel = (): HTMLElement => screen.getByRole('banner', { name: 'Guidance panel' })
export const gitButton = (name: string): HTMLElement => within(guidancePanel()).getByRole('button', { name })
export const commitMessage = (): HTMLInputElement => within(guidancePanel()).getByRole('textbox', { name: 'Commit message' }) as HTMLInputElement

// What the error icon says of every failure the page was told.
export const failuresSaid = (): string => screen.getByRole('button', { name: /^Failures:/ }).getAttribute('aria-label') ?? ''
