/**
 * States each behavior of Open Validation Report once, and of List Ticket Files and View Fidelity Files as the cdd server
 * answers them. Reaches the tier only through its driver. The sentences match kanban_tools_spec.py. The board's page
 * shows no file itself, so its tier runs the report behavior alone; the guidance page shows the files.
 */
import { shareBehavior } from 'test-utils/behavior-test/behavior-test'

export type FilesDriver = {
  generatedFilesOf: (ticket: string, fidelity: string) => Promise<string[]>
  textOfFile: (ticket: string, fidelity: string, path: string) => Promise<string>
}

export type ReportsDriver = {
  reportPathOf: (ticket: string, fidelity: string) => Promise<string>
  ruleNamesOf: (ticket: string, fidelity: string) => Promise<string[]>
  failingLineOf: (ticket: string, fidelity: string) => Promise<number>
}

const TICKET = 'checkout-flow'
const FIDELITY = 'stories-story-map'
const STORY_MAP = '.context/story-map.md'

export const filesBehavior = shareBehavior<FilesDriver>(({ describe, it, expect, driver }) => {
  describe('a ticket', () => {
    describe("with a fidelity's markdown generated", () => {
      it('should list the file with whether it exists', async () => {
        expect(await driver().generatedFilesOf(TICKET, FIDELITY)).toContain(STORY_MAP)
      })

      it("should return the file's text", async () => {
        expect(await driver().textOfFile(TICKET, FIDELITY, STORY_MAP)).toContain('Check Out Order')
      })
    })
  })
})

export const reportsBehavior = shareBehavior<ReportsDriver>(({ describe, it, expect, driver }) => {
  describe('a ticket', () => {
    describe('with validation reports saved for a fidelity', () => {
      it("should show that fidelity's latest report", async () => {
        expect(await driver().reportPathOf(TICKET, FIDELITY)).toContain('stories-story-map-20261101T100000')
      })

      it('should list each rule the report names with its violations', async () => {
        expect(await driver().ruleNamesOf(TICKET, FIDELITY)).toEqual(['verb-noun-format'])
      })

      it('should give a violation the line it failed on', async () => {
        expect(await driver().failingLineOf(TICKET, FIDELITY)).toEqual(6)
      })
    })
  })
})
