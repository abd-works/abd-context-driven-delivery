import { useEffect, useReducer } from 'react';

import { look } from '../page-look';
import wordmarkBlack from './brand/abd.works.wordmark.black.svg?url';
import wordmarkWhite from './brand/abd.works.wordmark.white.svg?url';

type SiteNavProps = {
  canReload: boolean;
  onReload: () => void;
};

// The page's header: the brand, the theme a person reads it in, and the button that reloads the graph from its files.
export function SiteNav({ canReload, onReload }: SiteNavProps) {
  const [, redraw] = useReducer((count: number) => count + 1, 0);
  useEffect(() => look.onChanged(redraw), []);
  const engineering = look.worn === 'engineering';
  return (
    <header className="site-nav">
      <div className="nav-brand">
        <a className="nav-logo" href="/" aria-label="abd.works">
          <img src={engineering ? wordmarkWhite : wordmarkBlack} alt="abd.works" />
        </a>
        <p className="page-hero-label">Knowledge graph</p>
      </div>
      <div className="nav-actions">
        <div className="mode-toggle" role="group" aria-label="Theme">
          <button type="button" className={engineering ? '' : 'is-active'} onClick={() => look.wear('light')}>
            <span className="mode-label">Executive</span>
            <span className="mode-icon" aria-hidden="true">☀</span>
          </button>
          <button type="button" className={engineering ? 'is-active' : ''} onClick={() => look.wear('engineering')}>
            <span className="mode-label">Engineering</span>
            <span className="mode-icon" aria-hidden="true">☾</span>
          </button>
        </div>
        <button type="button" className="btn-refresh" data-testid="force-reload" title="Force reload" disabled={!canReload} onClick={onReload}>
          Force reload
        </button>
      </div>
    </header>
  );
}
