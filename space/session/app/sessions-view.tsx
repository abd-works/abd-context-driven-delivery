import type { SessionData } from '@cdd/space/session/session'

type SessionsViewProps = {
  session: SessionData | null
  names: string[]
  // The session being opened, until it answers; empty otherwise.
  opening: string
  onOpen: (name: string) => void
}

// The repository a page works in and the session open there, beside the sessions a person can open in its place.
export function SessionsView({ session, names, opening, onOpen }: SessionsViewProps) {
  if (!session) return <p className="sessions-view" role="status">Reading the open session…</p>
  return (
    <div className="sessions-view">
      <span className="sessions-repo" title={session.root}>{session.repo_name}</span>
      <span className="sessions-divider" aria-hidden="true">/</span>
      <select
        className="sessions-picker"
        aria-label="Session"
        title={`The session every pane shows, in ${session.root}: choose another to open it here`}
        value={opening || session.name}
        disabled={Boolean(opening)}
        onChange={event => onOpen(event.target.value)}
      >
        {names.map(name => <option key={name} value={name}>{name}</option>)}
      </select>
      {opening && <span className="sessions-opening" role="status">Opening {opening}…</span>}
    </div>
  )
}
