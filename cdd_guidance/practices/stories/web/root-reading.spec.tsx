// The base's reading of the root a page shows whole (@cdd/harness/graph/root-reading, written from
// harness/installation/templates/typescript/harness/graph/root-reading.ts), as the Story UI reads its story map. Kept here,
// where the Story UI's vitest runs it (cdd_guidance/practices/stories/client/story_editor: npx vitest run ../../web), since
// the template folder holds no examples; the page's own reads, the following and the waits are driven through the page in
// story-map-client.spec.tsx.
import { renderHook, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { ChangesMadeHere } from '@cdd/harness/graph/graph-changes-followed'
import { useRootReading, type RootRead, type RootReadCalls, type RootReadFailures, type RootShown } from '@cdd/harness/graph/root-reading'

class Root implements RootShown<Root> {
  readonly madeHere = new ChangesMadeHere()
  readonly isSavingAny = false
  readonly session = 'session'
  readonly practice = 'stories'
  constructor(readonly file: string, readonly position = 0) {}
  readStarting(): number { return 0 }
  takeOn(): void {}
}

const failuresSaid = () => {
  const said: string[] = []
  const failures: RootReadFailures = {
    shown: null,
    dismiss: () => {},
    fail: (reason, context) => void said.push(`${context}: ${reason}`),
    failWith: (thrown, context) => void said.push(`${context}: ${(thrown as Error).message}`),
  }
  return { said, failures }
}

const callsWith = (failures: RootReadFailures): RootReadCalls<{ catchingUp: string | null }> => ({
  api: { catchingUp: null },
  failures,
  editing: { current: false },
  refusal: { current: null },
  serverAnswered: { current: () => {} },
})

describe('a page reading the root it shows whole', () => {
  it('should read the root of the file its link names once as it opens, and hand it to the page', async () => {
    const asked: (string | null)[] = []
    const reading: RootRead<unknown, Root> = { read: async (_api, file) => { asked.push(file); return new Root(file ?? '') }, what: 'the story map', page: 'the Story UI' }
    const { failures } = failuresSaid()
    const calls = callsWith(failures)
    const { result } = renderHook(() => useRootReading('map.md', calls, reading, null))
    await waitFor(() => expect(result.current.root?.file).toBe('map.md'))
    expect(asked).toEqual(['map.md'])
  })

  it('should say the page was opening the root when its first read fails', async () => {
    const reading: RootRead<unknown, Root> = { read: async () => { throw new Error('fetch failed') }, what: 'the story map', page: 'the Story UI' }
    const { said, failures } = failuresSaid()
    const calls = callsWith(failures)
    renderHook(() => useRootReading(null, calls, reading, null))
    await waitFor(() => expect(said).toEqual(['Opening the story map in the Story UI: fetch failed']))
  })
})
