// What a long load or save of the story map is doing, shown in the message area at the top of the Story UI: the step
// the cdd server last reported for its running call (report_progress, which the board's server answers at
// /cdd/progress) and how long the page has waited, so a person can tell slow work from a load stuck at one step.
import { useEffect, useMemo, useState } from 'react'

import type { CddApi, CddProgress } from '@cdd/cdd-shared'

import { StoryMapApi } from './story-map-api'

// How often the page asks the server what its running calls are doing.
const ASKED_EVERY_MS = 1_000
// A load or save that answers within this shows nothing, so an ordinary edit does not flash a message.
const SHOWN_AFTER_MS = 1_000
const MS_PER_SECOND = 1_000

// What the page shows of a wait: the step last reported, empty before any, and the whole seconds it has run.
export type WaitShown = { step: string; tool: string; seconds: number }

// While waiting, what the server's running calls last reported and how long the wait has run, asked every second from
// the first second on; null when the page is not waiting, and for the first second of a wait, which asks nothing. A
// question the server does not answer shows no step: the load or save itself shows its own failure.
export function useWaitShown(waiting: boolean): WaitShown | null {
  // Its own api, which shows no failure: a question about progress that fails is not the person's problem.
  const api: CddApi = useMemo(() => new StoryMapApi(() => {}), [])
  const [shown, setShown] = useState<WaitShown | null>(null)
  useEffect(() => {
    if (!waiting) { setShown(null); return }
    const started = Date.now()
    let reported: CddProgress | undefined
    let isAsking = false
    const ask = () => {
      isAsking = true
      void api.post<CddProgress[]>('/cdd/progress', {}).then(steps => { reported = steps?.at(-1) ?? reported }).finally(() => { isAsking = false })
    }
    const timer = setInterval(() => {
      const ranMs = Date.now() - started
      if (ranMs >= SHOWN_AFTER_MS) setShown({ step: reported?.message ?? '', tool: reported?.tool ?? '', seconds: Math.floor(ranMs / MS_PER_SECOND) })
      if (!isAsking) ask()
    }, ASKED_EVERY_MS)
    return () => clearInterval(timer)
  }, [api, waiting])
  return shown
}

// The wait shown in the message area: the step, else what the page is waiting for, and how long it has run.
export function WaitShownView({ shown, waitingFor }: { shown: WaitShown; waitingFor: string }) {
  return (
    <div className="edit-failure wait-shown" role="status" aria-label="What the cdd server is doing" title={shown.tool || undefined}>
      <span className="status-dot pending" />
      <span className="failure-band-text"><span>{shown.step || waitingFor} · {shown.seconds} s</span></span>
    </div>
  )
}
