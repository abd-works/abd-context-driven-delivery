// How the Story UI draws the story map's toolbar, kept by hand in its presentation of Stories nodes: the logo, the file,
// the buttons that choose how the map is looked at, the story width box, the formats' badges and the colour mode. What
// each button changes, and which nodes Expand All and Collapse All open and fold, are the app's, handed in.
import type { ReactNode } from 'react';
import { useEffect, useState } from 'react';

// The look of the page: executive, light, or engineering, dark.
export type ColorMode = 'executive' | 'engineering';
const THEME_STORAGE_KEY = 'story-map-theme';

function themeOnOpen(): ColorMode {
  if (typeof window === 'undefined') return 'executive';
  return window.localStorage.getItem(THEME_STORAGE_KEY) === 'engineering' ? 'engineering' : 'executive';
}

// The colour mode the page is drawn in, as the browser kept it, set on the page and kept again at each change.
export function useColorMode() {
  const [theme, setTheme] = useState<ColorMode>(themeOnOpen);
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    window.localStorage.setItem(THEME_STORAGE_KEY, theme);
  }, [theme]);
  return { theme, setTheme };
}

// What a button of the toolbar shows: pressed or not, and what a press does.
export type Toggle = { isOn: boolean; onToggle: () => void };

// The toolbar. scenarios: Show Scenarios, which the stages chosen in the guidance panel may leave nothing to show;
// ticketScope: the Ticket scope button, drawn only when the ticket's session names stories; storyWidth: the width every
// story card is drawn at, and onStoryWidth each width typed at least narrowest wide; formats: the formats' badges.
export function StoryMapToolbarShown({ file, theme, onTheme, scenarios, scenariosShown, increments, ticketScope, onExpandAll, onCollapseAll, descriptions, hugTitles, storyWidth, narrowest, onStoryWidth, formats }: {
  file: string;
  theme: ColorMode;
  onTheme: (theme: ColorMode) => void;
  scenarios: Toggle;
  scenariosShown: boolean;
  increments: Toggle;
  ticketScope: Toggle | null;
  onExpandAll: () => void;
  onCollapseAll: () => void;
  descriptions: Toggle;
  hugTitles: Toggle;
  storyWidth: number;
  narrowest: number;
  onStoryWidth: (width: number) => void;
  formats: ReactNode;
}) {
  return (
    <div className="workspace-toolbar">
      <img className="brand-logo" src={`${import.meta.env.BASE_URL}${theme === 'engineering' ? 'logo-wordmark-white.svg' : 'logo-wordmark-black.svg'}`} alt="abd.works" />
      <span className="toolbar-file" title={file}>{file}</span>
      <span className="toolbar-sep" />
      <button className={`toolbar-btn${scenarios.isOn ? ' active' : ''}`} disabled={!scenariosShown} title={scenariosShown ? undefined : 'The stages chosen in the guidance panel show no scenarios'} onClick={scenarios.onToggle}>Show Scenarios</button>
      <button className={`toolbar-btn${increments.isOn ? ' active' : ''}`} aria-pressed={increments.isOn} onClick={increments.onToggle}>Increments</button>
      {ticketScope && (
        <button className={`toolbar-btn${ticketScope.isOn ? ' active' : ''}`} aria-pressed={ticketScope.isOn} onClick={ticketScope.onToggle} title="The stories the ticket's session names">Ticket scope</button>
      )}
      <span className="toolbar-sep" />
      <button className="toolbar-btn" onClick={onExpandAll}>Expand All</button>
      <button className="toolbar-btn" onClick={onCollapseAll}>Collapse All</button>
      <button className={`toolbar-btn${descriptions.isOn ? ' active' : ''}`} aria-pressed={descriptions.isOn} onClick={descriptions.onToggle} title="Show the description of every epic and sub-epic, to edit it">✎ Descriptions</button>
      <button className={`toolbar-btn${hugTitles.isOn ? ' active' : ''}`} aria-pressed={hugTitles.isOn} onClick={hugTitles.onToggle} title="Size each column to the epic and sub-epic names; story cards are cut off">Hug Titles</button>
      <label className="toolbar-number" title="The width of every story card, in pixels">
        Story width
        {/* The box keeps what is typed, so a width can be typed digit by digit; the cards take each width wide enough. */}
        <input type="number" min={narrowest} step={10} defaultValue={storyWidth}
          onChange={(typed) => { const width = Number(typed.target.value); if (width >= narrowest) onStoryWidth(width); }} />
      </label>
      <span className="toolbar-sep" />
      {formats}
      <div className="mode-switch" role="group" aria-label="Color mode">
        <button type="button" className={theme === 'executive' ? 'active' : ''} aria-pressed={theme === 'executive'} onClick={() => onTheme('executive')}>Executive</button>
        <button type="button" className={theme === 'engineering' ? 'active' : ''} aria-pressed={theme === 'engineering'} onClick={() => onTheme('engineering')}>Engineering</button>
      </div>
    </div>
  );
}
