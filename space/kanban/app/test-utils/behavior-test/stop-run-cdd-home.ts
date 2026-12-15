import { rmSync } from 'node:fs'

import { fixtureRoot, removeFixtureRepo } from '../fixture-repo'
import { ThrowawayCddHome } from './throwaway-cdd-home'

// Playwright's global teardown: stop the cdd server the run started and remove its home, the fixture repository with its
// worktrees, and the file of the chats the server opened.
export default function stopRunCddHome(): void {
  ThrowawayCddHome.ofRun()?.close()
  removeFixtureRepo(fixtureRoot)
  if (process.env.CDD_OPENED_CHATS) rmSync(process.env.CDD_OPENED_CHATS, { force: true })
}
