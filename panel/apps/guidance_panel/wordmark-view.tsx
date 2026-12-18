import { useEffect, useReducer } from 'react';

import wordmarkBlack from './brand/abd.works.wordmark.black.svg?url';
import wordmarkWhite from './brand/abd.works.wordmark.white.svg?url';
import type { PageLook } from './shared/page-look';

// The abd.works wordmark at the top right of the guidance panel, titled CDD Interface, the name of the whole page; it
// wears the page's look, white on the dark engineering look and black on the light (the person, 2026-12-16: "belongs
// on the panel top right; title is CDD Interface").
export function WordmarkView({ look }: { look: PageLook }) {
  const [, redraw] = useReducer((count: number) => count + 1, 0);
  useEffect(() => look.onChanged(redraw), [look]);
  const engineering = look.worn === 'engineering';
  return (
    <a className="wordmark" href="/" aria-label="abd.works CDD Interface">
      <img src={engineering ? wordmarkWhite : wordmarkBlack} alt="abd.works" />
      <span className="wordmark-title">CDD Interface</span>
    </a>
  );
}
