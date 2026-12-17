// What a long load or save of the story map is doing, shown in the message area at the top of the Story UI: what the
// page waits for and how long it has waited, with the steps the cdd server last reported for its running calls
// (report_progress), drawn by the generated progress view every page shares (ProgressViewGenerated), so a person can
// tell slow work from a load stuck at one step.
import { useEffect, useMemo, useState } from 'react'

import type { CddApi } from '@cdd/cdd-shared'
import { ProgressViewGenerated } from '@cdd/cdd-views'

import { StoryMapApi } from './story-map-api'

// How often the page counts the seconds it has waited.
const COUNTED_EVERY_MS = 1_000
// A load or save that answers within this shows nothing, so an ordinary edit does not flash a message.
const SHOWN_AFTER_MS = 1_000
const MS_PER_SECOND = 1_000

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

// While the page waits, the band in the message area: what it is waiting for, how long it has run, and the steps the
// server reports, shown once the wait has run a second. The steps are asked from the start of the wait, so the band
// shows the server's latest step the moment it shows, through an api of their own, which shows no failure: a question
// about progress that fails is not the person's problem, and the load or save itself shows its own failure.
export function WaitShownView({ waiting, waitingFor }: { waiting: boolean; waitingFor: string }) {
  const seconds = useSecondsWaited(waiting)
  const api: CddApi = useMemo(() => new StoryMapApi(() => {}), [])
  if (!waiting) return null
  return (
    <div className="edit-failure wait-shown" role="status" aria-label="What the cdd server is doing" style={seconds === null ? { display: 'none' } : undefined}>
      <span className="status-dot pending" />
      <span className="failure-band-text"><span>{waitingFor} · {seconds ?? 0} s</span></span>
      <ProgressViewGenerated api={api} />
    </div>
  )
}
