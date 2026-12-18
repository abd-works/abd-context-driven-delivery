// How the Story UI marks the node chosen (layer 6, drawing only): its card or lane outlined, and scrolled into view as it
// becomes chosen, so a node chosen in a pane the Story UI follows is seen without looking for it.
import { useEffect, useRef } from 'react';

export function useChosenMark(isChosen: boolean) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (isChosen) ref.current?.scrollIntoView?.({ block: 'nearest', inline: 'nearest' });
  }, [isChosen]);
  return { ref, chosenClass: isChosen ? ' chosen' : '' };
}
