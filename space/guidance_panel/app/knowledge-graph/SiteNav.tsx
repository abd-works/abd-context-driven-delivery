type SiteNavProps = {
  canReload: boolean;
  onReload: () => void;
};

// The pane's header: the button that reloads the graph from its files. The abd.works wordmark is the guidance panel's
// (WordmarkView), so the pane draws none of its own.
export function SiteNav({ canReload, onReload }: SiteNavProps) {
  return (
    <header className="site-nav">
      <div className="nav-actions">
        <button type="button" className="btn-refresh" data-testid="force-reload" title="Force reload" disabled={!canReload} onClick={onReload}>
          Force reload
        </button>
      </div>
    </header>
  );
}
