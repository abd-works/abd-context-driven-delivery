// How the Story UI draws the formats the story map is saved in, kept by hand in its presentation of Stories nodes: a
// badge for each, coloured by how it stands, with the changes it is behind. What a press sends is the app's.

// One format's badge: standing gives its colour, said its tooltip, behind the changes it has still to write.
export interface FormatBadge {
  format: string;
  standing: 'failed' | 'behind' | 'off' | 'caught-up';
  said: string;
  isOn: boolean;
  behind: number;
  onPress: () => void;
}

export function FormatBadges({ badges }: { badges: readonly FormatBadge[] }) {
  return (
    <div className="mode-switch format-badges" role="group" aria-label="Formats saved">
      {badges.map((badge) => (
        <button key={badge.format} type="button" className={`format-badge ${badge.standing}`} aria-pressed={badge.isOn} title={badge.said} onClick={badge.onPress}>
          {badge.format}{badge.behind > 0 && <span className="format-behind">{badge.behind}</span>}
        </button>
      ))}
    </div>
  );
}
