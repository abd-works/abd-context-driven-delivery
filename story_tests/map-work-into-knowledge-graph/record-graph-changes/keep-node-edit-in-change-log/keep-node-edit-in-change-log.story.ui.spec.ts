/**
 * A single node edit answers the person before its drawings are drawn, at the browser tier: a story renamed and
 * a step's text edited in the Story editor, on the throwaway fixture project (space/kanban/app/test-utils/fixture-repo.ts)
 * holding this repository's story map and every scenarios file beside the bookshop's, with the story map's
 * markdown, drawio and whiteboard, the scenarios' markdown and the story tests' python chosen. The second is timed from
 * the Enter that saves the edit to the Story editor showing it as the cdd server answered it; the drawings are
 * drawn after that answer, each format's chip in the guidance panel showing a count until its format holds the edit,
 * read as the guidance panel reads it (session.guidance_selection). Nothing here intercepts a request.
 *
 * Story: Keep Node Edit In Change Log (.context/story-map.md, Record Graph Changes).
 */
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import {
  BOOKSHOP_STORY_MAP, BROWSE_CATALOGUE_SCENARIOS, BROWSE_CATALOGUE_SCENARIOS_FILE, STORY_MAP_FILE, expect, fieldHolding, fixtureRoot, fixtureText, openStoryScenarios,
  openStoryUi, resetSessions, seedActive, step, storyCard, test, writeInto,
} from '../../../../space/kanban/app/tests/story-ui'
import type { Response } from '@playwright/test'

import type { Page } from '../../../../space/kanban/app/tests/story-ui'

const REPOSITORY = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..', '..', '..')
const SESSION = 'checkout-flow'
// What the person waits for after the Enter: the Story editor shows the edit as the server answered it within this.
const ANSWER_BUDGET_MILLISECONDS = 1_000
// The longest the page may take to open: the first show reads this repository's story map into the session's graph.
const OPENED_MILLISECONDS = 180_000
// The longest the drawings take to be drawn after the answer.
const CAUGHT_UP_MILLISECONDS = 20_000
const SCENARIO_MILLISECONDS = 300_000
// Every format the Stories fidelities offer here, chosen in the session.
const CHOSEN = { stories: { fidelities: { story_map: { formats: ['markdown', 'drawio', 'whiteboard'] }, scenarios: { formats: ['markdown'] }, acceptance_tests: { formats: ['python'] } } } }

// Seed: this repository's story map with the bookshop's epic after it, every scenarios file of this repository, and the
// bookshop's Browse Catalogue scenarios; nothing when a worker of this file seeded it already. The cdd server keeps the
// session's graph while Playwright starts a worker again after a failure, and a file written again after the graph kept
// its text reads as changed by hand, so the next edit of it would be refused.
function seedRepositorySizedProject(): void {
  if (seededAlready()) return
  resetSessions(fixtureRoot)
  seeded(STORY_MAP_FILE, `${readFileSync(join(REPOSITORY, STORY_MAP_FILE), 'utf-8').trimEnd()}\n\n${BOOKSHOP_STORY_MAP}`)
  for (const scenarios of scenariosFiles(join(REPOSITORY, 'story_tests'))) {
    seeded(scenarios.slice(REPOSITORY.length + 1), readFileSync(scenarios, 'utf-8'))
  }
  seeded(BROWSE_CATALOGUE_SCENARIOS_FILE, BROWSE_CATALOGUE_SCENARIOS)
  seedActive(SESSION)
  const sessionFile = join(fixtureRoot, '.sessions', SESSION, 'session.json')
  writeInto(sessionFile, JSON.stringify({ ...JSON.parse(readFileSync(sessionFile, 'utf-8')), practices: CHOSEN }))
}

// Whether the fixture project holds this file's seed: this repository's story map and the session's chosen formats.
function seededAlready(): boolean {
  const sessionFile = join(fixtureRoot, '.sessions', SESSION, 'session.json')
  const mapHeld = readFileSync(join(fixtureRoot, STORY_MAP_FILE), 'utf-8').startsWith(readFileSync(join(REPOSITORY, STORY_MAP_FILE), 'utf-8').slice(0, 200))
  return mapHeld && existsSync(sessionFile) && 'practices' in JSON.parse(readFileSync(sessionFile, 'utf-8'))
}

function seeded(file: string, text: string): void {
  writeInto(join(fixtureRoot, file), text)
}

function scenariosFiles(folder: string): string[] {
  return readdirSync(folder).flatMap(name => {
    const path = join(folder, name)
    if (statSync(path).isDirectory()) return scenariosFiles(path)
    return name.endsWith('_story.test.md') ? [path] : []
  })
}

const changeLogText = (): string => {
  const file = join(fixtureRoot, '.sessions', SESSION, 'change-log.jsonl')
  try { return readFileSync(file, 'utf-8') } catch { return '' }
}
// Each format chip of the guidance panel that is not caught up: one that counts changes its formats have not written,
// or one whose formats failed to write the edit, read from the session's formats as the panel draws them: each
// fidelity's format of the chip's name.
type FidelityFormat = { name: string; behind: number; failure: string }
async function chipsBehind(page: Page): Promise<string[]> {
  const answered = await page.request.post(`/api/session/${encodeURIComponent(`.sessions/${SESSION}/session.json`)}/guidance-selection`, {
    headers: { 'x-cdd-project': fixtureRoot }, data: {},
  })
  const formats = ((await answered.json()) as { formats: { every: FidelityFormat[] } }).formats.every
  return [...new Set(formats.filter(format => format.behind > 0 || format.failure !== '').map(format => format.name))]
}

// Press Enter in the field the page focuses, and answer how long the edit's call took to come back, and the call.
async function savedWithin(page: Page, tool: RegExp): Promise<{ milliseconds: number; answered: Response }> {
  const answering = page.waitForResponse(response => tool.test(new URL(response.url()).pathname))
  const started = Date.now()
  await page.keyboard.press('Enter')
  const answered = await answering
  return { milliseconds: Date.now() - started, answered }
}

test.use({ viewport: { width: 2400, height: 1400 } })

// Seeded once for the file, and not reset after it: each worker's afterAll would delete what the next worker's tests
// edit, as a failed test starts a new worker. Every other story-ui spec resets the sessions before its own tests. The
// tests edit different stories.
test.beforeAll(() => seedRepositorySizedProject())

test.describe('Keep Node Edit In Change Log', () => {
  test.setTimeout(SCENARIO_MILLISECONDS)

  test('A single node edit answers the person before its drawings are drawn: a story renamed from the Story editor', async ({ page }) => {
    let saved: { milliseconds: number; answered: Response } | undefined
    let logged = ''
    let markdown = ''
    await step(page, 'Given the Stories practice holds the story View Book in a project the size of this repository\'s story map, with markdown, drawio, whiteboard and code active', () => openStoryUi(page, 'View Book', OPENED_MILLISECONDS))
    await step(page, 'When the Person renames the story View Book to Look At Book from the Story editor', async () => {
      const name = storyCard(page, 'View Book').locator('.story-name-input')
      await name.dblclick({ force: true })
      await page.keyboard.press('Control+A')
      await page.keyboard.type('Look At Book')
      saved = await savedWithin(page, /\/story\/.+\/rename$/)
      logged = changeLogText()
      markdown = fixtureText(STORY_MAP_FILE)
    })
    await step(page, 'Then the Story editor shows the renamed story Look At Book within one second of the Enter', async () => {
      expect(saved?.answered.ok(), `${saved?.answered.status()} ${await saved?.answered.text()}`).toBe(true)
      expect(saved?.milliseconds).toBeLessThan(ANSWER_BUDGET_MILLISECONDS)
      await expect(storyCard(page, 'Look At Book')).toBeVisible()
    })
    await step(page, 'And the change log holds the rename within that second', () => expect(logged).toContain('"name": "Look At Book"'))
    await step(page, 'And each markdown and code file holds the edit before the Story editor answers, and the drawings are drawn after it, each format's chip in the guidance panel showing a count until its format holds the rename', async () => {
      expect(markdown).toContain('Look At Book')
      await expect.poll(() => chipsBehind(page), { timeout: CAUGHT_UP_MILLISECONDS }).toEqual([])
    })
  })

  test('A single node edit answers the person before its drawings are drawn: a step\'s text edited from the Story editor', async ({ page }) => {
    let saved: { milliseconds: number; answered: Response } | undefined
    let logged = ''
    let markdown = ''
    await step(page, 'Given the Stories practice holds the step the shopper searches for Dune in a project the size of this repository\'s story map, with markdown, drawio, whiteboard and code active', async () => {
      await openStoryUi(page, 'Search Books', OPENED_MILLISECONDS)
      await openStoryScenarios(page, 'Search Books')
    })
    await step(page, 'When the Person edits the step to the shopper searches for the title Dune from the Story editor', async () => {
      await (await fieldHolding(page, '.step-text-input', 'the shopper searches for Dune')).fill('the shopper searches for the title Dune')
      saved = await savedWithin(page, /\/step\/.+\/rename$/)
      logged = changeLogText()
      markdown = fixtureText(BROWSE_CATALOGUE_SCENARIOS_FILE)
    })
    await step(page, 'Then the Story editor shows the edited step within one second of the Enter', async () => {
      expect(saved?.answered.ok(), `${saved?.answered.status()} ${await saved?.answered.text()}`).toBe(true)
      expect(saved?.milliseconds).toBeLessThan(ANSWER_BUDGET_MILLISECONDS)
      await expect(fieldHolding(page, '.step-text-input', 'the shopper searches for the title Dune')).resolves.toBeDefined()
    })
    await step(page, 'And the change log holds the edit within that second', () => expect(logged).toContain('the shopper searches for the title Dune'))
    await step(page, 'And each markdown and code file holds the edit before the Story editor answers, and the drawings are drawn after it, each format's chip in the guidance panel showing a count until its format holds the edit', async () => {
      expect(markdown).toContain('the shopper searches for the title Dune')
      await expect.poll(() => chipsBehind(page), { timeout: CAUGHT_UP_MILLISECONDS }).toEqual([])
    })
  })
})
