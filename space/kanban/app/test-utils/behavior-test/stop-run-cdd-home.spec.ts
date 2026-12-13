import { execFileSync } from 'node:child_process'
import { existsSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

// The run's cdd home is the vitest run's own while this spec runs, so the teardown is asked to stop none.
describe('A Playwright run that has finished', () => {
  let scratch = ''
  let fixture = ''
  let worktree = ''
  let openedChats = ''

  beforeEach(async () => {
    scratch = mkdtempSync(join(tmpdir(), 'stop-run-'))
    fixture = join(scratch, 'fx')
    worktree = join(scratch, 'fx-ticket')
    openedChats = join(scratch, 'opened-chats.txt')
    vi.stubEnv('BOARD_FIXTURE_ROOT', fixture)
    vi.stubEnv('CDD_OPENED_CHATS', openedChats)
    vi.stubEnv('CDD_SPEC_RUN_HOME', '')
    vi.resetModules()
    const { createFixtureRepo } = await import('../fixture-repo')
    createFixtureRepo(fixture)
    execFileSync('git', ['worktree', 'add', '-b', 'ticket', worktree], { cwd: fixture, stdio: 'ignore' })
    writeFileSync(openedChats, 'chat-1\n')
  })

  afterEach(() => {
    vi.unstubAllEnvs()
    rmSync(scratch, { recursive: true, force: true })
  })

  async function tearDown(): Promise<void> {
    const { default: stopRunCddHome } = await import('./stop-run-cdd-home')
    stopRunCddHome()
  }

  it('should leave no fixture repository', async () => {
    await tearDown()
    expect(existsSync(fixture)).toBe(false)
  })

  it('should leave no worktree a ticket opened beside it', async () => {
    await tearDown()
    expect(existsSync(worktree)).toBe(false)
  })

  it('should leave no file of opened chats', async () => {
    await tearDown()
    expect(existsSync(openedChats)).toBe(false)
  })
})
