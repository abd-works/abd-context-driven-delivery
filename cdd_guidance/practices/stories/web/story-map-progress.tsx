// What a long load or save of the story map is doing, shown in one line in the message area at the top of the Story UI:
// the step the cdd server reported last for its running calls (report_progress), else what the page waits for, and how
// long it has waited, so a person can tell slow work from a load stuck at one step. The steps are asked as the generated
// progress view every page shares asks them (ProgressViewGenerated, copied here and changed, as views-are-a-starting-point
// allows), which draws every running call's step as a list under the text.
import { useEffect, useMemo, useState } from 'react'

import { cddProgressRoutes, type CddApi, type CddProgress } from '@cdd/cdd-shared'

import { StoryMapApi } from './story-map-api'

// How often the page counts the seconds it has waited.
// The shared route of the running calls' steps, as the install writes it (cddProgressRoutes).
const PROGRESS_PATH = cddProgressRoutes[0]!.path
const COUNTED_EVERY_MS = 1_000
// A load or save that answers within this shows nothing, so an ordinary edit does not flash a message.
const SHOWN_AFTER_MS = 1_000
const MS_PER_SECOND = 1_000
// How often the page asks the server for the steps of its running calls, as the generated progress view asks.
const ASKED_EVERY_MS = 1_000

// While waiting, the whole seconds the wait has run, counted every second from the first second on; null when the page
// is not waiting, and for the first second of a wait.
function useSecondsWaited(waiting: boolean): number | null {
  const [seconds, setSeconds] = useState<number | null>(null)
  useEffect(() => {
    if (!waiting) { setSeconds(null); return }
    const started = Date.now()
    const timer = setInterval(() => {
      const ranMs = Date.now() - started
      if (ranMs >= SHOWN_AFTER_MS) setSeconds(Math.floor(ranMs / MS_PER_SECOND))
    }, COUNTED_EVERY_MS)
    return () => clearInterval(timer)
  }, [waiting])
  return seconds
}

// While waiting, the step the cdd server reported last for the calls it is running, asked from the start of the wait
// through an api of its own, which shows no failure: a question about progress that fails is not the person's problem,
// and the load or save itself shows its own failure. Null before the server reports a step, and once the wait ends.
function useLatestStep(waiting: boolean): string | null {
  const api: CddApi = useMemo(() => new StoryMapApi(() => {}), [])
  const [latest, setLatest] = useState<string | null>(null)
  useEffect(() => {
    if (!waiting) { setLatest(null); return }
    const timer = setInterval(() => void api.post<CddProgress[]>(PROGRESS_PATH, {}).then(steps => steps && setLatest(steps.at(-1)?.message ?? null)), ASKED_EVERY_MS)
    return () => clearInterval(timer)
  }, [api, waiting])
  return latest
}

// While the page waits, the band in the message area, shown once the wait has run a second: in one line, the step the
// server reported last, else what the page is waiting for, and how long it has run. The steps are asked from the start
// of the wait, so the band shows the server's latest step the moment it shows.
export function WaitShownView({ waiting, waitingFor }: { waiting: boolean; waitingFor: string }) {
  const seconds = useSecondsWaited(waiting)
  const latest = useLatestStep(waiting)
  if (!waiting) return null
  return (
    <div className="edit-failure wait-shown" role="status" aria-label="What the cdd server is doing" style={seconds === null ? { display: 'none' } : undefined}>
      <span className="status-dot pending" />
      <span className="failure-band-text"><span>{latest ?? waitingFor} · {seconds ?? 0} s</span></span>
    </div>
  )
}
