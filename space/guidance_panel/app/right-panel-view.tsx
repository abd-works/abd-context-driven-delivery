import type { ViolationData } from '@cdd/harness/graph/graph';

import { useRightPanel, type RightPanel } from './right-panel';
import type { FilesPage } from './shared/files/files-page';

// The right panel, the column at the right of the page the whole height under the guidance panel, with its title and
// ✕, and under them the violations report of its practice and fidelity: each rule broken, and under it each violation
// with its file and lines, which opens the file at those lines. It draws nothing while it shows nothing.
export function RightPanelView({ panel, files }: { panel: RightPanel | null; files: FilesPage | null }) {
  const report = useRightPanel(panel);
  if (!panel || !report) return null;
  const byRule = new Map<string, ViolationData[]>();
  report.violations.forEach((violation) => byRule.set(violation.rule, [...(byRule.get(violation.rule) ?? []), violation]));
  return (
    <aside className="right-panel" aria-label={`Violations of the ${report.title} rules`}>
      <header className="right-panel-head">
        <span>
          <span className={report.violations.length ? 'violation-count has-violations' : 'violation-count'}>{report.violations.length}</span> violations of the {report.title} rules
        </span>
        <button type="button" aria-label="Close the right panel" title="Close" onClick={() => panel.close()}>
          ✕
        </button>
      </header>
      <p className="files-note">
        {report.isReading ? `Reading ${report.filesRead} of ${report.filesListed} files…` : report.filesListed ? `${report.filesListed} files read` : 'The session lists no file of this fidelity.'}
      </p>
      {report.problems.map((problem) => (
        <p key={problem} className="files-note" role="alert">
          {problem}
        </p>
      ))}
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
              </li>
            ))}
          </ul>
        </div>
      ))}
    </aside>
  );
}
