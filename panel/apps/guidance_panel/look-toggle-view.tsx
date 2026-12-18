import { useEffect, useReducer } from 'react';

import type { PageLook } from './shared/page-look';

// The page's look, dark engineering or light: a press wears the other, in every pane.
export function LookToggleView({ look }: { look: PageLook }) {
  const [, redraw] = useReducer((count: number) => count + 1, 0);
  useEffect(() => look.onChanged(redraw), [look]);
  const isDark = look.worn === 'engineering';
  const label = isDark ? 'Light look' : 'Dark engineering look';
  return (
    <button type="button" className="theme-toggle" aria-label={label} aria-pressed={!isDark} title={label} onClick={() => look.wear(isDark ? 'light' : 'engineering')}>
      {isDark ? '☀' : '◐'}
    </button>
  );
}
