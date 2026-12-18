import { FIX_STAGES_SAID, reasonOf } from '@cdd/cdd-page-failures'

import type { ShownFailure } from './failure-fixes'
import type { FilesPage } from './files-page'
import { useFilesState } from './use-files-state'
import './failure-band.css'

// The band of failures under the page's head: each failure the page met, with Fix and ✕. Fix lists the most common
// causes of that kind of failure, which Python answers (failure.describe), and sends the failure with those causes to
// the chat that opened the page to fix; ✕ takes the failure off the band.
export function FailureBandView({ page }: { page: FilesPage }) {
  const { failures, serverUpdated } = useFilesState(page)
  if (!failures.length && !serverUpdated) return null
  return (
    <ul className="failure-band" aria-label="Failures">
      {serverUpdated ? <ServerUpdatedView notice={serverUpdated} /> : null}
      {failures.map(shown => (
        <FailureFixView key={shown.failure} page={page} shown={shown} />
      ))}
    </ul>
  )
}

// The colour of how far a failure's fix has come, as the chat bar and FailureDashboardView.dc.html draw it: red while
// nobody sent it to be fixed, yellow once sent and while the chat fixes it, green once fixed, blue while the fix waits on
// a reload of the page or a reinstall of CDD.
export type FailureTone = 'red' | 'yellow' | 'green' | 'blue'

type StageLook = { tone: FailureTone; glyph: string; said: string }

const STAGE_LOOKS: Record<string, StageLook> = {
  raised: { tone: 'red', glyph: '▲', said: 'raised' },
  sent: { tone: 'yellow', glyph: '⋯', said: 'sent' },
  fixing: { tone: 'yellow', glyph: '⋯', said: 'fixing' },
  fixed: { tone: 'green', glyph: '✓', said: 'fixed' },
  reload: { tone: 'blue', glyph: '↻', said: 'reload the page' },
  reinstall: { tone: 'blue', glyph: '⬇', said: 'reinstall CDD' },
}

// How a failure looks at the stage the chat reported of its fix ('' while it reported none), or sent when it was sent
// to the chat and the chat has reported nothing yet.
export function stageLookOf(fixStage: string, isSent = false): StageLook {
  return STAGE_LOOKS[fixStage] ?? STAGE_LOOKS[isSent ? 'sent' : 'raised']
}

// A failure's glyph in the colour of its fix stage, named for a screen reader by the glyph, the stage and the colour.
export function FixStageGlyph({ look }: { look: StageLook }) {
  return (
    <span role="img" className={`failure-fix-glyph is-${look.tone}`} aria-label={`${look.glyph} ${look.said}, ${look.tone}`}>
      {look.glyph}
    </span>
  )
}

// Copy for AI: puts a failure's words on the clipboard for the person to paste to a chat; a copy that fails is a failure
// of its own, handed to failed.
export function CopyForAiButton({ failure, failed }: { failure: string; failed: (failure: string, context: string) => void }) {
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(failure)
    } catch (cause) {
      failed(`The failure was not copied: ${reasonOf(cause)}`, 'Copy for AI in the failure list')
    }
  }
  return (
    <button type="button" className="copy-prompt" title="Put this failure on the clipboard to paste to a chat" onClick={() => void copy()}>
      Copy for AI
    </button>
  )
}

// The page's server was started again from a newer build, so the page runs older code: Reload loads the newer one.
function ServerUpdatedView({ notice }: { notice: string }) {
  return (
    <li className="failure-fix is-server-updated" role="status">
      <div className="failure-fix-line">
        <span className="failure-fix-said">{notice}</span>
        <button type="button" className="failure-fix-button" onClick={() => location.reload()}>
          Reload
        </button>
      </div>
    </li>
  )
}

// How many times the page met one failure while it showed, beside its words once it is more than once, in the look
// every count across the interface wears (.violation-count in guidance-page.css, from the brand's tokens), with the
// words a screen reader reads in its place.
export function RepeatCount({ count }: { count: number }) {
  if (count < 2) return null
  return (
    <span className="violation-count has-violations" title={`Met ${count} times`}>
      <span aria-hidden="true">×{count}</span>
      <span className="visually-hidden">{`met ${count} times`}</span>
    </span>
  )
}

const FIX_LABELS: Record<ShownFailure['fix'], string> = { not_asked: 'Fix', asking: 'Sending…', sent: 'Sent to fix', not_sent: 'Fix again' }

// One failure with its Fix: what failed, unless the page's problem line already says it, the context it failed in, and,
// once Fix is pressed, the causes to check first and whether the fix reached the chat; once it did, yellow while the chat
// fixes it, with the root cause it found, and green once fixed, saying to reload or install again when that is needed.
function FailureFixView({ page, shown }: { page: FilesPage; shown: ShownFailure }) {
  const fixes = page.notices.fixes
  const stage = shown.reported?.state ?? ''
  const look = stageLookOf(stage, shown.fix === 'sent')
  return (
    <li className={`failure-fix is-${shown.fix}${stage ? ` is-fix-${stage === 'fixing' ? 'fixing' : 'fixed'}` : ''}`} data-fix={stage || 'none'} data-tone={look.tone}>
      <div className="failure-fix-line">
        <FixStageGlyph look={look} />
        <span className="failure-fix-said">
          {shown.isOnProblemLine ? null : <span className="failure-fix-failure">{shown.failure}</span>}
          <RepeatCount count={shown.count} />
          <span className="failure-fix-context">{shown.context}</span>
        </span>
        {shown.isFixable ? (
          <button type="button" className="failure-fix-button" disabled={shown.fix === 'asking' || shown.fix === 'sent'} title="Lists the most common causes of this failure and sends them with it to the chat to fix" onClick={() => void fixes.fix(shown.failure)}>
            {FIX_LABELS[shown.fix]}
          </button>
        ) : null}
        <CopyForAiButton failure={shown.failure} failed={(failure, context) => page.notices.fail(failure, context)} />
        <button type="button" className="failure-fix-dismiss" aria-label="Dismiss this failure" title="Take this failure off the page" onClick={() => fixes.dismiss(shown.failure)}>
          ✕
        </button>
      </div>
      {shown.described ? <FailureCausesView shown={shown} /> : null}
      {shown.note ? <p className="failure-fix-note" role="status">{shown.note}</p> : null}
      {shown.reported ? <FixStageView shown={shown} /> : null}
    </li>
  )
}

// What Python answered for the failure: the most common causes of its kind, the likeliest first, and the command sent
// to the chat, which a page no chat opened shows for the person to copy.
function FailureCausesView({ shown }: { shown: ShownFailure }) {
  const described = shown.described!
  return (
    <div className="failure-fix-causes">
      {described.causes.length ? <p className="failure-fix-heading">Most common causes, checked first:</p> : <p className="failure-fix-heading">No common causes are known for this failure: the chat looks for its cause from the failure and its context.</p>}
      <ol>
        {described.causes.map(cause => (
          <li key={cause}>{cause}</li>
        ))}
      </ol>
      <details className="failure-fix-command">
        <summary>{shown.fix === 'sent' ? 'What was sent to the chat' : 'What goes to the chat'}</summary>
        <pre>{described.fix_command}</pre>
      </details>
    </div>
  )
}

// The stage the chat reports of its fix: what it is doing or what the person does to get the fix, the root cause it
// found, and anything else it said, such as the command to install with.
function FixStageView({ shown }: { shown: ShownFailure }) {
  const reported = shown.reported!
  return (
    <div className="failure-fix-stage" role="status">
      <p className="failure-fix-stage-said">{FIX_STAGES_SAID[reported.state]}</p>
      {reported.root_cause ? <p className="failure-fix-root-cause">Root cause: {reported.root_cause}</p> : null}
      {reported.note ? <p className="failure-fix-stage-note">{reported.note}</p> : null}
      {reported.state === 'reload' ? <button type="button" className="failure-fix-button" onClick={() => location.reload()}>Reload</button> : null}
    </div>
  )
}
