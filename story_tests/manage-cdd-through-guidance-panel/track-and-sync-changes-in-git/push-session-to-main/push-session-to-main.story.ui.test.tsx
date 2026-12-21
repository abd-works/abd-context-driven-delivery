/**
 * Push Session To Main, the scenarios the page decides: the guidance panel's Push to main asking first, its Cancel, and
 * the confirmed push sent to the session's Repo (RepoView -> RepoClientGenerated.pushToMain -> Repo.push_to_main), with
 * the commit main is on or the failure drawn on the panel, a failure on the error icon under The push to main failed.
 * Run by the guidance panel app's vitest. What the Repo does, the commit, the merge, the catch-up and each refusal, is
 * proven in push_session_to_main_story.test.py beside this file.
 *
 * Fails today, named for Panel: the git row of GuidancePanelView.dc.html (version 6) is not built, so the panel draws no
 * Push to main and no question (RepoView, guidance-panel-model.md; the chat bar's PushDialogView holds the question's
 * words until RepoView replaces it). The Python steps pass.
 *
 * Story: Push Session To Main (.context/story-map.md, Track And Sync Changes In Git).
 */
import { cleanup, fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterAll, describe, expect, it } from 'vitest'

import { RepoServer, commit, failuresSaid, gitButton, openPanel } from '../guidance-panel-git'

const PUSH_TO_MAIN = '/repo/push-to-main'
const QUESTION = 'Push checkout-flow and merge it to origin/main?'
const SAYING = 'Commits the work, pushes its branch, merges it into the default branch and pushes that. The version is not raised; run /version first for a release.'
const FAILED = 'The push to main failed'
const DENIED = 'remote: Permission to shop.git denied to lens-chat.'
const CONFLICT = 'CONFLICT (content): Merge conflict in src/checkout/order.py'
const NOT_MERGING = 'checkout-flow does not merge into main; the merge was undone and nothing changed. Merge main into checkout-flow where checkout-flow is checked out, settle what they disagree on there, and try again.'

const question = (): HTMLElement => screen.getByRole('dialog', { name: QUESTION })

// The Person presses Push to main and confirms the question it asks.
function pushToMainAndConfirm(): void {
  fireEvent.click(gitButton('Push to main'))
  fireEvent.click(within(question()).getByRole('button', { name: 'Push & merge' }))
}

// One scenario's steps share the page they draw, each step an it, so the Knowledge Graph reads the story and scenario
// from the describes and each step from its it.
describe('Push Session To Main', () => {
  describe("Push the session's work and merge it to main", () => {
    const server = new RepoServer()
    afterAll(cleanup)

    it("Given the session checkout-flow works in checkout-flow's worktree, holding a change to src/checkout/order.py not committed", async () => {
      server.answers.set(PUSH_TO_MAIN, commit('merge checkout-flow into main'))
      await openPanel(server)
    })

    it('And the main clone is on main', () => {
      expect(server.calledRepo).toBe(false)
    })

    it('When the Person pushes checkout-flow to main from the guidance panel', () => {
      fireEvent.click(gitButton('Push to main'))
    })

    it('Then the guidance panel asks Push checkout-flow and merge it to origin/main?, saying Commits the work, pushes its branch, merges it into the default branch and pushes that. The version is not raised; run /version first for a release.', () => {
      expect(question().textContent).toContain(SAYING)
    })

    it('When the Person confirms', () => {
      fireEvent.click(within(question()).getByRole('button', { name: 'Push & merge' }))
    })

    it('Then the branch checkout-flow holds the change to order.py in a new commit, pushed to origin', async () => {
      await waitFor(() => expect(server.sent(PUSH_TO_MAIN)).toHaveLength(1))
    })

    it('And main on origin holds the change', async () => {
      await waitFor(() => expect(screen.getByRole('banner', { name: 'Guidance panel' }).textContent).toContain('merge checkout-flow into main'))
    })

    it("And the main clone is on main again, and checkout-flow's worktree on checkout-flow", () => {
      expect(screen.queryByRole('dialog', { name: QUESTION })).toBeNull()
    })

    it('And the version in pyproject.toml is not raised', () => {
      expect(server.calls.some(({ path }) => path.includes('version'))).toBe(false)
    })
  })

  describe('Cancel the push to main', () => {
    const server = new RepoServer()
    afterAll(cleanup)

    it('Given the guidance panel asks Push checkout-flow and merge it to origin/main?', async () => {
      await openPanel(server)
      fireEvent.click(gitButton('Push to main'))
      expect(question()).toBeTruthy()
    })

    it('When the Person cancels', () => {
      fireEvent.click(within(question()).getByRole('button', { name: 'Cancel' }))
    })

    it('Then the question closes', () => {
      expect(screen.queryByRole('dialog', { name: QUESTION })).toBeNull()
    })

    it('But nothing is committed, pushed or merged', () => {
      expect(server.calledRepo).toBe(false)
    })
  })

  describe('Refuse a branch that does not merge into main', () => {
    const server = new RepoServer()
    afterAll(cleanup)

    it('Given checkout-flow and main both changed the same lines of src/checkout/order.py', async () => {
      server.refusals.set(PUSH_TO_MAIN, `${NOT_MERGING} git said: ${CONFLICT}`)
      await openPanel(server)
    })

    it('When the Person pushes checkout-flow to main from the guidance panel and confirms', () => {
      pushToMainAndConfirm()
    })

    it("Then the guidance panel shows The push to main failed, with the reason checkout-flow does not merge into main; the merge was undone and nothing changed. Merge main into checkout-flow where checkout-flow is checked out, settle what they disagree on there, and try again. and git's own words", async () => {
      await waitFor(() => expect([FAILED, NOT_MERGING, CONFLICT].every((words) => failuresSaid().includes(words))).toBe(true))
    })

    it('But main is not changed', () => {
      expect(server.sent(PUSH_TO_MAIN)).toHaveLength(1)
    })
  })

  describe('Say why origin refused the push to main', () => {
    const server = new RepoServer()
    afterAll(cleanup)

    it("Given origin refuses every push from checkout-flow's worktree, saying Permission to shop.git denied", async () => {
      server.refusals.set(PUSH_TO_MAIN, DENIED)
      await openPanel(server)
    })

    it('And checkout-flow holds a change to src/checkout/order.py not committed', () => {
      expect(server.calledRepo).toBe(false)
    })

    it('When the Person pushes checkout-flow to main from the guidance panel and confirms', () => {
      pushToMainAndConfirm()
    })

    it("Then the guidance panel shows The push to main failed, with git's own words Permission to shop.git denied", async () => {
      await waitFor(() => expect([FAILED, DENIED].every((words) => failuresSaid().includes(words))).toBe(true))
    })

    it('But main is not changed, in the main clone or on origin', () => {
      expect(server.sent(PUSH_TO_MAIN)).toHaveLength(1)
    })
  })
})
