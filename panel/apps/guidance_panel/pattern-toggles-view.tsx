import type { PatternOverlayData } from '../../../harness/graph/web/generated/pattern-overlay';

// A pattern's name read as words: lern_domain_driven is Lern domain driven.
const wordsOf = (pattern: string): string => {
  const words = pattern.replace(/_/g, ' ');
  return words.charAt(0).toUpperCase() + words.slice(1);
};

// The session's patterns, at the right of the panes' switches: each pressed while it lies over the graph every pane
// shows, and Add folder, which turns on the pattern kept in a folder.
export function PatternTogglesView({ patterns, onToggle, onAddFolder }: { patterns: PatternOverlayData[]; onToggle: (pattern: string) => void; onAddFolder: () => void }) {
  return (
    <div className="pattern-toggles" role="group" aria-label="Patterns">
      {patterns.map(({ name: pattern, applied: is_chosen }) => (
        <button key={pattern} type="button" className={`pattern-toggle ${is_chosen ? 'is-on' : 'is-off'}`} aria-pressed={is_chosen} title={`${wordsOf(pattern)}: ${is_chosen ? 'on, press to take it off the graph of every pane' : 'off, press to lay it over the graph of every pane'}`} onClick={() => onToggle(pattern)}>
          {wordsOf(pattern)}
        </button>
      ))}
      <button type="button" className="pattern-toggle is-off" title="Turn on the pattern kept in a folder" onClick={onAddFolder}>
        Add folder…
      </button>
    </div>
  );
}
