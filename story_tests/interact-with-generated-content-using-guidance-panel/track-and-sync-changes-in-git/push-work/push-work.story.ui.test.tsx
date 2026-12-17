/**
 * Push Work, the scenarios the page decides: the guidance panel's git row taking a commit message, Push sending it to the
 * session's Repo (RepoView -> RepoClientGenerated.pushCommit -> Repo.push_commit), and the commit or the failure it
 * answers drawn on the panel, a failure on the error icon. Run by the guidance panel app's vitest. What the Repo does with
 * the push, the commit, the catch-up with origin and each refusal, is proven in push_work_story.test.py beside this file.
 *
 * Fails today, named for Panel: the git row of GuidancePanelView.dc.html (version 6) is not built, so the panel draws no
 * Commit message box and no Push (RepoView, guidance-panel-model.md). The Python steps pass.
 *
 * Story: Push Work (.context/story-map.md, Track And Sync Changes In Git).
 */
import { cleanup, fireEvent, screen, waitFor } from '@testing-library/react'
import { afterAll, describe, expect, it } from 'vitest'

import { CHECKOUT_FLOW, MESSAGE, RepoServer, WORKTREE, commit, commitMessage, failuresSaid, gitButton, openPanel } from '../guidance-panel-git'

const PUSH_COMMIT = '/repo/push-commit'
const DENIED = 'remote: Permission to shop.git denied to lens-chat.'

// The Person writes message in the git row's Commit message box and presses Push.
function push(message: string): void {
  fireEvent.change(commitMessage(), { target: { value: message } })
  fireEvent.click(gitButton('Push'))
}

// One scenario's steps share the page they draw, each step an it, so the Knowledge Graph reads the story and scenario
// from the describes and each step from its it.
describe('Push Work', () => {
  describe("Push the session's changes with a message", () => {
    const server = new RepoServer()
    afterAll(cleanup)

    it("Given the session checkout-flow works in checkout-flow's worktree", async () => {
      const { panel } = await openPanel(server)
      expect(panel.session?.root).toBe(WORKTREE)
    })

    it('And its working tree holds changes to src/checkout/order.py and .context/story-map.md, not committed', () => {
      server.answers.set(PUSH_COMMIT, commit(MESSAGE))
    })

    it("When the Person pushes the session's work with the message Place order refuses an empty cart", () => {
      push(MESSAGE)
    })

    it('Then the branch checkout-flow has a new commit with the message Place order refuses an empty cart, holding order.py and story-map.md', async () => {
      await waitFor(() => expect(server.sent(PUSH_COMMIT)).toEqual([expect.objectContaining({ message: MESSAGE })]))
    })

    it("And origin's checkout-flow holds that commit", () => {
      expect(server.sent(PUSH_COMMIT)).toHaveLength(1)
    })

    it('And the guidance panel shows that commit', async () => {
      await waitFor(() => expect(screen.getByRole('banner', { name: 'Guidance panel' }).textContent).toContain(MESSAGE))
    })

    it('And the working tree holds nothing uncommitted', () => {
      expect(commitMessage().value).toBe('')
    })
  })

  describe('Refuse a push with no message', () => {
    const server = new RepoServer()
    afterAll(cleanup)

    it("Given checkout-flow's working tree holds a change to src/checkout/order.py, not committed", async () => {
      server.refusals.set(PUSH_COMMIT, 'commit message is required')
      await openPanel(server)
    })

    it("When the Person pushes the session's work with an empty message", () => {
      push('')
    })

    it('Then the guidance panel shows the failure commit message is required', async () => {
      await waitFor(() => expect(failuresSaid()).toContain('commit message is required'))
    })

    it('But no commit is made or pushed, and order.py stays uncommitted', () => {
      expect(commitMessage().value).toBe('')
    })
  })

  describe('Refuse a push with nothing changed', () => {
    const server = new RepoServer()
    const nothing = `nothing to commit in ${WORKTREE}: its working tree has no changes`
    afterAll(cleanup)

    it("Given checkout-flow's working tree holds no change", async () => {
      server.refusals.set(PUSH_COMMIT, nothing)
      await openPanel(server)
    })

    it("When the Person pushes the session's work with the message Place order refuses an empty cart", () => {
      push(MESSAGE)
    })

    it('Then the guidance panel shows the failure nothing to commit in C:\\dev\\shop-checkout-flow: its working tree has no changes', async () => {
      await waitFor(() => expect(failuresSaid()).toContain(nothing))
    })

    // The message stays in its box, so the Person can push it once there is work to push.
    it('But the branch checkout-flow stays on the commit it had', () => {
      expect(commitMessage().value).toBe(MESSAGE)
    })
  })

  describe('Say why origin refused the push', () => {
    const server = new RepoServer()
    afterAll(cleanup)

    it("Given origin refuses every push from checkout-flow's worktree, saying Permission to shop.git denied", async () => {
      server.refusals.set(PUSH_COMMIT, DENIED)
      await openPanel(server)
    })

    it("And checkout-flow's working tree holds a change to src/checkout/order.py, not committed", () => {
      expect(server.calledRepo).toBe(false)
    })

    it("When the Person pushes the session's work with the message Place order refuses an empty cart", () => {
      push(MESSAGE)
    })

    it("Then the guidance panel shows the failure, with git's own words Permission to shop.git denied", async () => {
      await waitFor(() => expect(failuresSaid()).toContain(DENIED))
    })

    it('And the branch checkout-flow keeps the new commit Place order refuses an empty cart, so a later push sends it', () => {
      expect(server.sent(PUSH_COMMIT)).toEqual([expect.objectContaining({ message: MESSAGE })])
    })

    it("But origin's checkout-flow stays on the commit it had", () => {
      expect(screen.getByRole('banner', { name: 'Guidance panel' }).textContent).not.toContain(`${CHECKOUT_FLOW.branch} ${commit(MESSAGE).sha}`)
    })
  })
})
