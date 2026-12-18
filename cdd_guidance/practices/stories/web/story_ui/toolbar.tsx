// How the Story UI draws the story map's toolbar, kept by hand in its presentation of Stories nodes: the logo, the file,
// the buttons that choose how the map is looked at and the story width box. What each button changes, and which nodes
// Expand All and Collapse All open and fold, are the app's, handed in. Whether scenarios show is the stages chosen in
// the guidance panel, the formats are the guidance panel's, and the look is the guidance page's, which the Story UI
// wears as that page tells it (the person, 2026-12-18), so the toolbar offers none of them.

// What a button of the toolbar shows: pressed or not, and what a press does.
export type Toggle = { isOn: boolean; onToggle: () => void };

// The toolbar. ticketScope: the Ticket scope button, drawn only when the ticket's session names stories; storyWidth:
// the width every story card is drawn at, and onStoryWidth each width typed at least narrowest wide.
export function StoryMapToolbarShown({ file, increments, ticketScope, onExpandAll, onCollapseAll, descriptions, hugTitles, storyWidth, narrowest, onStoryWidth }: {
  file: string;
  increments: Toggle;
  ticketScope: Toggle | null;
  onExpandAll: () => void;
  onCollapseAll: () => void;
  descriptions: Toggle;
  hugTitles: Toggle;
  storyWidth: number;
  narrowest: number;
  onStoryWidth: (width: number) => void;
}) {
  return (
    <div className="workspace-toolbar">
      {/* The wordmark of each look; the page's look shows one (workspace.css). */}
      <img className="brand-logo for-light" src={`${import.meta.env.BASE_URL}logo-wordmark-black.svg`} alt="abd.works" />
      <img className="brand-logo for-engineering" src={`${import.meta.env.BASE_URL}logo-wordmark-white.svg`} alt="" />
      <span className="toolbar-file" title={file}>{file}</span>
      <span className="toolbar-sep" />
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
    </div>
  );
}
