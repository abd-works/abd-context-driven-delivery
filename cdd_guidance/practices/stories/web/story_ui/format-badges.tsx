// How the Story UI draws the formats the story map is saved in, kept by hand in its presentation of Stories nodes: a
// badge for each, coloured by how it stands, with the changes it is behind. What a press sends is the app's.

// One format's badge: standing gives its colour, said its tooltip, behind the changes it has still to write.
export interface FormatBadge {
  format: string;
  standing: string;
  said: string;
  isOn: boolean;
  behind: number;
  onPress: () => void;
}

// A badge whose standing the map does not say, as a cdd server started before it said one sends, is drawn as not known.
const NOT_KNOWN = 'unknown';

export function FormatBadges({ badges }: { badges: readonly FormatBadge[] }) {
  return (
    <div className="mode-switch format-badges" role="group" aria-label="Formats saved">
      {badges.map((badge) => (
        <button key={badge.format} type="button" className={`format-badge ${badge.standing || NOT_KNOWN}`} aria-pressed={badge.isOn} title={badge.said || `How ${badge.format} stands is not known yet.`} onClick={badge.onPress}>
          {badge.format}{badge.behind > 0 && <span className="format-behind">{badge.behind}</span>}
        </button>
      ))}
    </div>
  );
}
