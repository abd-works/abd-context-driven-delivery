// The line above the filter, with the button that folds the filter away and brings it back.
export function FilterBar({ open, onToggle }: { open: boolean; onToggle: () => void }) {
  return (
    <div className="filter-bar">
      <button type="button" className="filter-toggle" data-testid="toggle-filters" aria-expanded={open} aria-label={open ? 'Collapse filters' : 'Expand filters'} onClick={onToggle}>
        {open ? '▼' : '▶'} Filter
      </button>
    </div>
  );
}
