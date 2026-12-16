type SiteNavProps = {
  canReload: boolean;
  onReload: () => void;
};

// The button that reloads the graph from its files, which the pane draws in its header beside its title (PaneActions).
// The abd.works wordmark is the guidance panel's (WordmarkView), so the pane draws none of its own.
export function SiteNav({ canReload, onReload }: SiteNavProps) {
  return (
    <button type="button" className="btn-refresh" data-testid="force-reload" title="Force reload" disabled={!canReload} onClick={onReload}>
      Force reload
    </button>
  );
}
