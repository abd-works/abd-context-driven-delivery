import { PROJECT_HEADER, projectOfPage, type CddApi } from '@cdd/cdd-shared'

import { API_ROOT, FILES_HEADER } from '../../../../space/guidance_panel/app/shared/files/files-paths'

export class FilesCallFailure extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'FilesCallFailure'
  }
}

type Failure = { error?: string }

// How long the page waits before calling a read again that no server answered.
export const CALL_AGAIN_MS = 5_000
// How long a restart of the cdd server takes at most; a read no server answered after it fails with what fetch said.
export const RESTART_MS = 120_000
// The routes the page calls that only read, named by the last part of their path. A read changes nothing, so one no
// server answered, as while the cdd server restarts, is called again; a write is not, since it may have reached the
// server before it stopped, and making it twice could change the file twice.
const READS = [
  '/file', '/read-file', '/folder-files', '/all-files', '/workpath-files', '/guidance-selection', '/guidance-selection-after', '/show',
  '/graph-trees', '/graph-branch', '/graph-members', '/graph-node-ranges', '/graph-filter-choices',
  '/fidelity-files', '/files-under-workpath', '/violations-of', '/cdd/progress', '/page-files', '/areas', '/file-nodes',
]
const isRead = (path: string): boolean => READS.some(read => path.endsWith(read))
const waitToCallAgain = (): Promise<void> => new Promise(resolve => setTimeout(resolve, CALL_AGAIN_MS))

// Every call the page makes to its own server, naming the project the page was opened on, so each works in the session
// open there. A failed call throws what failed, so the page shows it where the person acted.
export class FilesApi implements CddApi {
  constructor(readonly project: string = projectOfPage()) {}

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    const response = await this.answered(path, body)
    const raw = await response.text()
    const answer = raw.trim() ? this.parsed(path, response.status, raw) : null
    if (!response.ok) throw new FilesCallFailure((answer as Failure | null)?.error || `${path} failed (HTTP ${response.status})`)
    return answer as Result | null
  }

  // fetch throws only when no server answered at all, as while the cdd server restarts: a read is called again until a
  // server answers or a restart's time has passed.
  private async answered(path: string, body: Record<string, unknown>): Promise<Response> {
    for (let waitedMs = 0; ; waitedMs += CALL_AGAIN_MS) {
      try {
        return await this.sent(path, body)
      } catch (unanswered) {
        if (!isRead(path) || waitedMs >= RESTART_MS) throw unanswered
      }
      await waitToCallAgain()
    }
  }

  private sent(path: string, body: Record<string, unknown>): Promise<Response> {
    return fetch(`${API_ROOT}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', [FILES_HEADER]: '1', ...(this.project ? { [PROJECT_HEADER]: this.project } : {}) },
      body: JSON.stringify(body),
    })
  }

  private parsed(path: string, status: number, raw: string): unknown {
    try {
      return JSON.parse(raw)
    } catch (cause) {
      throw new FilesCallFailure(`Invalid JSON from ${path} (HTTP ${status}): ${cause instanceof Error ? cause.message : String(cause)}`)
    }
  }
}
