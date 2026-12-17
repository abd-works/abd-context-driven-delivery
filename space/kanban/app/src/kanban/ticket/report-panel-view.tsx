import { useBoard } from '../shared/board-context'
import type { ReportPanel } from '../shared/board-store'
import { CANDIDATE_TITLE, fixTitleOn } from './report-client'
import { AcceptedViolationsView, RuleView } from './report-rule-view'

export function ReportPanelHeadView({ panel }: { panel: ReportPanel }) {
  const { page } = useBoard()
  const title = panel.progress ? (page.board.practiceNamed(panel.progress.practice.key)?.name ?? panel.progress.fidelity.slug) : panel.ticket.client.name
  return (
    <div className="panel-words">
      <div className="panel-kind">
        VALIDATION REPORT<span className="accent-mark">_</span>
      </div>
      <h1>{title}</h1>
      <div className="panel-subtitle">{panel.report.path}</div>
    </div>
  )
}

export function ReportStatsView({ panel }: { panel: ReportPanel }) {
  // A report whose validate never finished has no result, so it shows no counts: zero would read as clean.
  if (!panel.report.isFinished) return null
  return (
    <>
      <div className="report-stat">
        <span className="report-number is-error">{panel.report.violationCount}</span>
        <span className="panel-subtitle">violations</span>
      </div>
      {panel.report.candidateCount ? (
        <div className="report-stat" title={CANDIDATE_TITLE}>
          <span className="report-number is-candidate">{panel.report.candidateCount}</span>
          <span className="panel-subtitle">candidates</span>
        </div>
      ) : null}
      <div className="report-stat">
        <span className="report-number">{panel.report.rules.length}</span>
        <span className="panel-subtitle">rules hit</span>
      </div>
      {panel.report.acceptedCount ? (
        <div className="report-stat">
          <span className="report-number">{panel.report.acceptedCount}</span>
          <span className="panel-subtitle">accepted</span>
        </div>
      ) : null}
    </>
  )
}

function ValidateAgainView({ panel, isOff, warning }: { panel: ReportPanel; isOff: boolean; warning: string }) {
  const { progress } = panel
  return (
    <>
      <p className="panel-warning">{warning}</p>
      {progress ? (
        <button className="ghost-button" disabled={isOff} title={isOff ? 'Connect a chat to validate' : 'Ask the chat to validate this fidelity again'} onClick={() => void panel.ticket.chatPrompts.validateAgain(progress)}>
          Validate again
        </button>
      ) : null}
    </>
  )
}

const OUT_OF_DATE = "This report's saved graph is out of date, so its graph's rules are not shown. Validate again to read them."
const NOT_FINISHED = 'This validate did not finish: it is still running, or it was cut off before it saved its result. Validate again to get its result.'

function ReportStandingView({ panel, isOff }: { panel: ReportPanel; isOff: boolean }) {
  const { report } = panel
  if (!report.path) return <p className="panel-note">No validation report yet.</p>
  if (!report.isFinished) return <ValidateAgainView panel={panel} isOff={isOff} warning={NOT_FINISHED} />
  if (report.isOutOfDate) return <ValidateAgainView panel={panel} isOff={isOff} warning={OUT_OF_DATE} />
  // The raw text stands in for the rules only when none could be read from it; otherwise it pushes them out of view.
  if (!report.hasSavedGraph) {
    return (
      <>
        <p className="panel-warning">This report has no saved graph, so its rules are only in the report file.</p>
        {report.rules.length ? null : <pre className="report-text">{report.text}</pre>}
      </>
    )
  }
  return report.rules.length ? null : <p className="panel-clean">No open violations. The fidelity is done.</p>
}

export function ReportPanelBodyView({ panel }: { panel: ReportPanel }) {
  const { page, state } = useBoard()
  const isOff = panel.ticket.isLocked || !page.chat.canSend
  return (
    <div className="panel-body report-body" key={state.board?.project}>
      <ReportStandingView panel={panel} isOff={isOff} />
      {panel.report.rules.length ? (
        <button className="ghost-button" disabled={isOff} title={isOff ? 'Connect a chat to send fixes' : fixTitleOn(page.store.state.sendsDirectly)} onClick={() => void panel.report.fixReport()}>
          Fix all violations
        </button>
      ) : null}
      {panel.report.rules.map(rule => (
        <RuleView key={`${rule.fidelity.slug}/${rule.rule.slug}`} panel={panel} rule={rule} isOff={isOff} />
      ))}
      <AcceptedViolationsView panel={panel} />
    </div>
  )
}
