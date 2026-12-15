// @vitest-environment node
// Which project a request to the Files server is about, as the story Open Files In Files App asks of a page opened on
// another project (review_files_in_files_app_story.test.md): the folder its header names, refused when it is not there.
// And what the server takes in one post: a read of a file sends the paths of every file the page lists, which for a
// session working on a whole repository runs past Express's default 100 KB.
import { createServer, type Server } from 'node:http'
import type { AddressInfo } from 'node:net'
import { afterAll, beforeAll, describe, expect, it } from 'vitest'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { CddConnection, ProjectConnections } from '@cdd/cdd-connection'
import { PROJECT_HEADER } from '@cdd/cdd-shared'

import { DrawioViewer } from '../../../space/guidance_panel/app/server/drawio-viewer'
import { API_ROOT, FILES_HEADER, PAGE_FILES } from '../../../space/guidance_panel/app/shared/files/files-paths'
import { ProjectFolderMissingError, connectionOf } from '../../../space/guidance_panel/app/server/files-routes'
import { createFilesApp } from './files-server'

// Seed: a folder that is there, and one that is not, such as a ticket's worktree removed while its Files tab stays open.
const THERE = tmpdir()
const GONE = join(tmpdir(), 'cdd-files-project-removed')

const started = new CddConnection(THERE)
const naming = (project: string) => ({ get: (name: string) => (name === PROJECT_HEADER ? project : undefined) })

// Seed: the paths of a whole repository's files, as the page lists them for a session whose workpath is the repository
// root: 20,000 of them, over a megabyte of JSON, well past Express's default 100 KB body.
const REPOSITORY_FILE_COUNT = 20_000
const repositoryPaths = Array.from({ length: REPOSITORY_FILE_COUNT }, (_, file) => `story_tests/some-epic/some-sub-epic/story-${file}.story.shared.py`)

describe('a request to the Files server', () => {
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

describe('a post to the Files server', () => {
  let server: Server
  let origin = ''

  beforeAll(async () => {
    server = createServer()
    server.listen(0, '127.0.0.1')
    await new Promise(resolve => server.once('listening', resolve))
    const port = (server.address() as AddressInfo).port
    server.on('request', createFilesApp(new ProjectConnections(started), port, THERE, new DrawioViewer(THERE)))
    origin = `http://127.0.0.1:${port}`
  })

  afterAll(() => {
    server.close()
  })

  describe("whose body carries the paths of a whole repository's files", () => {
    const body = JSON.stringify({ paths: repositoryPaths })

    it('should be answered, not refused as too large', async () => {
      const response = await fetch(`${origin}${API_ROOT}${PAGE_FILES}`, { method: 'POST', headers: { 'content-type': 'application/json', [FILES_HEADER]: '1' }, body })
      expect(response.status).toBe(200)
    })
  })
})
