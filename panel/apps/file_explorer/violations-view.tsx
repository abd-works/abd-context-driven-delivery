import type { FilesPage } from '@guidance-panel/shared/files/files-page'
import { useFilesState } from '@guidance-panel/shared/files/use-files-state'

// The rules the latest reports find broken in the file or folder the file menu displayed the violations of: each
// violation opens its file at its line.
export function ViolationsPanelView({ page }: { page: FilesPage }) {
  const { violations } = useFilesState(page)
  if (!violations) return null
  return (
    <section className="violations-panel" aria-label={`Violations of ${violations.path}`}>
      <header>
        <span>Violations of {violations.path}</span>
        <button type="button" title="Close" onClick={() => page.closeViolations()}>
          ✕
        </button>
      </header>
      {page.violationsNote ? <p className="files-note">{page.violationsNote}</p> : null}
      {violations.report.rules.map(rule => (
        <div key={`${rule.fidelity.slug}-${rule.rule.slug}`} className="violations-rule">
          <h4>
            {rule.rule.slug} <span className="files-note">{rule.fidelity.slug}</span>
          </h4>
          <ul>
            {rule.violations.map(({ violation }) => (
              <li key={`${violation.location}:${violation.line}:${violation.message}`}>
                <button type="button" onClick={() => void page.openViolation(violation)}>
                  {violation.location}
                  {violation.line ? `:${violation.line}` : ''} — {violation.message}
                </button>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </section>
  )
}
