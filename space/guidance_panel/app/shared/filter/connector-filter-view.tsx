import { useState } from 'react';

import './connector-filter.css';

type ConnectorFilterViewProps = {
  // Where this browser remembers whether the person opened the filter.
  storedAs: string;
  offered: string[];
  chosen: string[];
  onChoose: (connectors: string[]) => void;
};

// The one filter a graph view has of its own: the connectors it shows, behind a Filters button. Closed until the person
// opens it, so the tree gets the space, then as this browser remembers. The guidance panel filters by everything else.
export function ConnectorFilterView({ storedAs, offered, chosen, onChoose }: ConnectorFilterViewProps) {
  const [isShown, setShown] = useState(() => wasShown(storedAs));
  const toggle = () => {
    remember(storedAs, !isShown);
    setShown(!isShown);
  };
  return (
    <div className="connector-filter">
      <button type="button" className="connector-filter-toggle" aria-expanded={isShown} onClick={toggle}>
        <span aria-hidden="true">{isShown ? '▼' : '▶'}</span> Filters
      </button>
      {isShown ? (
        <div className="connector-filter-list" role="group" aria-label="Connectors">
          <span>Connector</span>
          <button type="button" onClick={() => onChoose(offered)}>All</button>
          <button type="button" onClick={() => onChoose([])}>None</button>
          <select multiple aria-label="Connector" value={chosen} onChange={(event) => onChoose(Array.from(event.target.selectedOptions, (option) => option.value))}>
            {offered.map((connector) => (
              <option key={connector} value={connector}>
                {connector}
              </option>
            ))}
          </select>
        </div>
      ) : null}
    </div>
  );
}

// A browser that keeps nothing, such as a private window, refuses with a DOMException: the filter then opens closed.
function wasShown(storedAs: string): boolean {
  try {
    return window.localStorage.getItem(storedAs) === 'shown';
  } catch (refusal) {
    if (!(refusal instanceof DOMException)) throw refusal;
    return false;
  }
}

function remember(storedAs: string, isShown: boolean): void {
  try {
    window.localStorage.setItem(storedAs, isShown ? 'shown' : 'closed');
  } catch (refusal) {
    if (!(refusal instanceof DOMException)) throw refusal;
  }
}
