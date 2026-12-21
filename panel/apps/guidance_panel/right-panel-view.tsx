import type { ViolationData } from '../../../harness/graph/web/generated/graph';

import { useRightPanel, type RightPanel } from './right-panel';
import { LoadProgressView } from './shared/graph/LoadProgressView';
import { FixButton } from './shared/source/FixButton';
import type { FilesPage } from './shared/files/files-page';
import { SessionCommentsListView } from './shared/files/session-comments-list-view';

// The right panel, the column at the right of the page the whole height under the guidance panel, with its title and
// ✕, and under them the violations report of its practice and fidelity, or of every fidelity of a practice opened from
// the Knowledge Graph: Fix all, then each rule broken, and under it each violation with its file and lines, which opens
// the file at those lines, and its Fix, which sends it to the chat as the session's comments go (RightPanel.fix), as the
// Kanban board's violations report offers Fix all and Fix; or the session's comments. It draws nothing while it shows
// nothing.
export function RightPanelView({ panel, files }: { panel: RightPanel | null; files: FilesPage | null }) {
  const shown = useRightPanel(panel);
  if (!panel || !shown) return null;
  if (shown === 'comments') return files ? <SessionCommentsListView comments={files.sessionComments} onClose={() => panel.close()} /> : null;
  const report = shown.answered;
  const violations = report?.violations ?? [];
  // The session names the report once it answers (ViolationsReport.title); until then the panel says only what it is.
  const title = report?.title;
  const byRule = new Map<string, ViolationData[]>();
  violations.forEach((violation) => byRule.set(violation.rule, [...(byRule.get(violation.rule) ?? []), violation]));
  return (
    <aside className="right-panel" aria-label={title ? `Violations of the ${title} rules` : 'Violations report'}>
      <header className="right-panel-head">
        {title ? (
          <span>
            <span className={violations.length ? 'violation-count has-violations' : 'violation-count'}>{violations.length}</span> violations of the {title} rules
          </span>
        ) : (
          <span>Violations report</span>
        )}
        <button type="button" aria-label="Close the right panel" title="Close" onClick={() => panel.close()}>
          ✕
        </button>
      </header>
      {panel.isReading ? <LoadProgressView loadingLabel="Reading the violations report…" loadingLog={panel.log} /> : null}
      {shown.failure ? (
        <p className="files-note" role="alert">
          The report was not read: {shown.failure}
        </p>
      ) : null}
      {report ? <p className="files-note">{report.files_listed ? `${report.files_read} of ${report.files_listed} files read` : 'The session lists no file of this fidelity.'}</p> : null}
      {(report?.problems ?? []).map((problem) => (
        <p key={problem} className="files-note" role="alert">
          {problem}
        </p>
      ))}
      {violations.length ? <FixButton label="Fix all" title="Send every violation listed to the chat chosen for messages, as comments on the lines each rule breaks" testId="right-panel-fix-all" fix={() => panel.fix(violations)} /> : null}
      {[...byRule.entries()].map(([rule, violations]) => (
        <div key={rule} className="violations-rule">
          <h4>{rule}</h4>
          <ul>
            {violations.map((violation) => (
              <li key={`${violation.location}:${violation.line}:${violation.message}`}>
                <button type="button" onClick={() => void files?.openViolation(violation)}>
                  {violation.location}
                  {violation.line ? `:${violation.line}` : ''}
                  {violation.end_line && violation.end_line !== violation.line ? `-${violation.end_line}` : ''} — {violation.message}
                </button>
                <FixButton label="Fix" title={`Send ${rule} on ${placeOf(violation)} to the chat chosen for messages, as a comment on its lines`} ariaLabel={`Fix ${placeOf(violation)}`} testId="right-panel-fix" fix={() => panel.fix([violation])} />
              </li>
            ))}
          </ul>
        </div>
      ))}
    </aside>
  );
}

// Where a violation is, as the panel lists it: its file and first line.
function placeOf(violation: ViolationData): string {
  return violation.line ? `${violation.location}:${violation.line}` : violation.location;
}
