// @vitest-environment node
// Which project a request is about, as the story Open Files In Files App asks of a page opened on another project: the
// folder its header names, refused when it is not there.
import { describe, expect, it } from 'vitest'
import { readFileSync, readdirSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { CddConnection, ProjectConnections } from '@cdd/cdd-connection'
import { PROJECT_HEADER } from '@cdd/cdd-shared'

import { ProjectFolderMissingError, connectionOf, filesRoutes, tellChat } from './files-routes'

// Seed: a folder that is there, and one that is not, such as a ticket's worktree removed while its page stays open.
const THERE = tmpdir()
const GONE = join(tmpdir(), 'cdd-files-project-removed')

const started = new CddConnection(THERE)
const naming = (project: string) => ({ get: (name: string) => (name === PROJECT_HEADER ? project : undefined) })

describe("a request to the page's server", () => {
  describe('that names a project folder that is there', () => {
    it("should be answered through that project's own connection", () => {
      expect(connectionOf(new ProjectConnections(started), naming(THERE))).not.toBe(started)
    })
  })

  describe('that names no project', () => {
    it('should be answered through the connection the server started with', () => {
      expect(connectionOf(new ProjectConnections(started), naming(''))).toBe(started)
    })
  })

  describe('that names a project folder that is not there', () => {
    it('should be refused, naming the folder as not there', () => {
      expect(() => connectionOf(new ProjectConnections(started), naming(GONE))).toThrow(new ProjectFolderMissingError(GONE))
    })

    it('should say so in words a person reads', () => {
      expect(new ProjectFolderMissingError(GONE).message).toBe(`The project folder ${GONE} is not there: it was moved or removed, such as a ticket's worktree closed since this page opened.`)
    })
  })
})

// The page calls a ticket and the board through their generated clients, whose every operation has an address; this server
// answers only those it names.
const APP = join(dirname(fileURLToPath(import.meta.url)), '..')
const sources = readdirSync(APP, { recursive: true, encoding: 'utf-8' }).filter(file => /\.tsx?$/.test(file) && !/node_modules|\.(test|spec)\./.test(file))
const addressed = (subject: string, prefix: string): string[] => {
  const called = sources.flatMap(file => [...readFileSync(join(APP, file), 'utf-8').matchAll(new RegExp(`\\.${subject}\\.([a-zA-Z]+)\\(`, 'g'))].map(match => match[1]!))
  return [...new Set(called)].map(operation => `${prefix}/${operation.replace(/[A-Z]/g, letter => `-${letter.toLowerCase()}`)}`)
}

describe("the addresses the page's server answers", () => {
  it('should hold every address the page calls of a ticket', () => {
    const called = addressed('ticket', '/ticket/:ticket')
    expect(called).toContain('/ticket/:ticket/fidelity-files')
    expect(called.filter(path => !filesRoutes.some(route => route.path === path))).toEqual([])
  })

  it('should hold every address the page calls of where messages go', () => {
    const called = addressed('fixSending', '/fix-sending')
    expect(called).toContain('/fix-sending/send')
    expect(called.filter(path => !filesRoutes.some(route => route.path === path))).toEqual([])
  })
})

// Card 327a0824dc2a: a failure the server met serving a page, such as a draw.io link that leads nowhere, went to the chat
// in the page's ?chat= link, not the one chosen for messages.
describe("a failure the page's server meets", () => {
  const FAILURE = { failure: 'docs/missing.md is not there', context: 'Pressing the link docs/missing.md in the diagram model.drawio, in the draw.io viewer' }
  const told = async (chat: string): Promise<{ tool: string; args: Record<string, unknown> }[]> => {
    const calls: { tool: string; args: Record<string, unknown> }[] = []
    const cdd = { call: async (tool: string, args: Record<string, unknown>) => { calls.push({ tool, args }); return {} } } as unknown as CddConnection
    await tellChat(cdd, { query: { chat } }, FAILURE)
    return calls
  }

  it('should tell the chat chosen for messages, naming the chat whose link opened the page', async () => {
    expect(await told('chat-1')).toEqual([{ tool: 'fix-sending.tell_failure', args: { ...FAILURE, opened_from: 'chat-1' } }])
  })

  it('should tell the chat chosen for messages on a page no chat opened', async () => {
    expect(await told('')).toEqual([{ tool: 'fix-sending.tell_failure', args: { ...FAILURE, opened_from: '' } }])
  })
})
