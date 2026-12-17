import { rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { defineConfig } from '@playwright/test'

import { ThrowawayCddHome } from './test-utils/behavior-test/throwaway-cdd-home'
import { fixtureRoot } from './test-utils/fixture-repo'

// A run beside another, such as the scheduled e2e run, names a port and a temporary folder of its own (with
// BOARD_FIXTURE_ROOT for its fixture), so neither run removes the other's chats or answers on the other's board.
const PORT = Number(process.env.BOARD_SURFACE_PORT ?? 8779)
const RUN_FOLDER = process.env.BOARD_SURFACE_TMP ?? tmpdir()
// The specs' chats live apart from the person's real ones, which the cdd-board mod in each chat keeps under ~/.claude.
const CHATS_FOLDER = join(RUN_FOLDER, 'cdd-board-surface-chats')
// The chats' transcripts are read from <CLAUDE_CONFIG_DIR>/projects, so the specs' Claude folder is a folder of their own.
const CLAUDE_CONFIG = join(RUN_FOLDER, 'cdd-board-surface-claude')
// The chats open in Claude Code are read from <CLAUDE_CONFIG_DIR>/sessions, where a spec's fake chat records itself as
// open (FakeChat), so the cdd server the run installs and the specs' workers name the same folder.
process.env.CLAUDE_CONFIG_DIR = CLAUDE_CONFIG
// A command left waiting by an earlier run would reach this run's chat, so each run starts with no chats.
rmSync(CHATS_FOLDER, { recursive: true, force: true })
// The run's cdd server keeps each new chat's link in this file instead of opening the Claude app, which would start a real
// chat and hold its folder open. Set before the cdd home is installed, so the server it starts inherits it.
process.env.CDD_OPENED_CHATS ??= join(RUN_FOLDER, 'cdd-board-surface-opened-chats.txt')
// The board talks to a cdd server of the run's own, serving this checkout, so a spec that restarts cdd or connects a chat
// never reaches the server every real chat uses. Workers load this file again and keep the one the run installed.
const cddHome = ThrowawayCddHome.forRun()

// The port and the throwaway repository keep these specs away from the board a person has open on the real repository.
export default defineConfig({
  testDir: 'tests',
  // In this order: layout runs before any spec connects a chat, and the e2e tier puts the fixture back for the story actions.
  projects: [
    { name: 'layout', testMatch: 'board-surface.spec.ts' },
    { name: 'e2e-tier', testMatch: '**/*.behavior.e2e.ts' },
    { name: 'story-actions', testMatch: 'story-actions.spec.ts' },
    { name: 'story-ui', testDir: '../../../story_tests', testMatch: /\.story\.ui\.spec\.ts$/ },
  ],
  workers: 1,
  timeout: 30_000,
  expect: { timeout: 8_000 },
  reporter: 'list',
  globalTeardown: './test-utils/behavior-test/stop-run-cdd-home.ts',
  use: { baseURL: `http://127.0.0.1:${PORT}`, viewport: { width: 1600, height: 900 } },
  webServer: {
    // The board serves the Story UI from the stories app's own build, so it is built too: else every story-ui run tests
    // whichever Story UI was last built by hand.
    command: 'npx tsx test-utils/fixture-repo.ts && npm run build && npm --prefix ../../../cdd_guidance/practices/stories/client/story_editor run build && npx tsx packages/session-board/serve.ts',
    url: `http://127.0.0.1:${PORT}/`,
    reuseExistingServer: false,
    timeout: 120_000,
    env: { BOARD_PORT: String(PORT), BOARD_PROJECT: fixtureRoot, BOARD_FIXTURE_ROOT: fixtureRoot, CDD_CHATS_FOLDER: CHATS_FOLDER, CLAUDE_CONFIG_DIR: CLAUDE_CONFIG, CDD_HOME: cddHome.folder, CDD_SERVER_PORT: String(cddHome.port) },
  },
})
