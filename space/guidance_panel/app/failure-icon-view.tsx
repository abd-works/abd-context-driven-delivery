import { useState } from 'react';

import { useShownFailures } from './failures-pane-view';
import type { GraphFailures } from './knowledge-graph/graph/graph-failures';
import type { FilesPage } from './shared/files/files-page';

// The guidance panel's error icon, the one place a window's failure shows until the person asks for more (the person,
// 2026-12-17: "fix errors SHOULD NOT DISPLAY IN KG OR ANY OF THE UI you need to notify the icon on the panel and hover
// to see details, and click to see error list"): ▲ alone, in the colour of how far the newest failure's fix has come, as
// GuidancePanelView.dc.html and the chat bar draw it; its words in the card resting the pointer on it, or the keyboard's
// focus, shows; a press opens the failure list, and closes it again. It draws nothing while nothing failed.
export function FailureIconView({ failures, files }: { failures: GraphFailures; files?: FilesPage | null }) {
  const shown = useShownFailures(failures, files ?? null);
  const [isPointedAt, setPointedAt] = useState(false);
  const [isFocused, setFocused] = useState(false);
  if (!shown.words.length) return null;
  const words = shown.words.join('; ');
  return (
    <span className="failure-icon" onMouseEnter={() => setPointedAt(true)} onMouseLeave={() => setPointedAt(false)}>
      <button type="button" className={`failure-icon-button is-${shown.tone}${shown.isListOpen ? ' is-open' : ''}`} data-tone={shown.tone} aria-label={`Failures: ${words}`} aria-expanded={shown.isListOpen} onClick={() => failures.toggleList()} onFocus={() => setFocused(true)} onBlur={() => setFocused(false)}>
        ▲
      </button>
      {isPointedAt || isFocused ? (
        <span className="failure-icon-card" role="tooltip">
          {shown.words.map((said) => (
            <span key={said} className="failure-icon-said">
              {said}
            </span>
          ))}
        </span>
      ) : null}
    </span>
  );
}
