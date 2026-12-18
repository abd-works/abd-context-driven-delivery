// How wide the Story UI draws the story map's cards and columns, kept by hand in its presentation of Stories nodes: the
// width every story card takes, whether each column hugs its epic and sub-epic names, and the width a person dragged
// each node's column to. How the page is looked at, never part of the map. Which nodes are folded is the app's, handed in.
import { useCallback, useMemo, useState } from 'react';

// The width every story card starts at, in pixels: the widest a card's name wrapped at before the width could be set.
export const DEFAULT_STORY_WIDTH = 280;
// The narrowest the story width box lets a card go, so its buttons and a word of its name still fit.
export const NARROWEST_STORY_WIDTH = 80;

// The width every story card is drawn at, set from the story width box in the header, and whether hugged titles size
// each column to the epic and sub-epic names above it, cutting off the story cards, so a big map fits on the screen by
// its names.
export function useStoryWidths() {
  const [hugTitles, setHugTitles] = useState(false);
  const [storyWidth, setStoryWidth] = useState(DEFAULT_STORY_WIDTH);
  return { hugTitles, toggleHugTitles: () => setHugTitles((hugged) => !hugged), storyWidth, setStoryWidth };
}

// The widths the person dragged nodes' columns to, given which nodes are folded now. A width dragged while a node is
// folded is its folded width, kept apart from its open width, so unfolding it spreads it over its stories again rather
// than squeezing them into the folded column.
export function useColumnWidths(folded: ReadonlySet<string>) {
  const [openWidths, setOpenWidths] = useState<ReadonlyMap<string, number>>(new Map());
  const [foldedWidths, setFoldedWidths] = useState<ReadonlyMap<string, number>>(new Map());
  const setWidth = useCallback((id: string, width: number) => {
    const setWidths = folded.has(id) ? setFoldedWidths : setOpenWidths;
    setWidths((was) => new Map(was).set(id, width));
  }, [folded]);
  // Each node's width as it is drawn now: its folded width while folded, its open width otherwise.
  const widths = useMemo<ReadonlyMap<string, number>>(() => {
    const drawn = new Map([...openWidths].filter(([id]) => !folded.has(id)));
    for (const [id, width] of foldedWidths) if (folded.has(id)) drawn.set(id, width);
    return drawn;
  }, [folded, openWidths, foldedWidths]);
  return { widths, setWidth };
}
