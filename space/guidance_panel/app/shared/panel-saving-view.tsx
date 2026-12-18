import { useEffect, type ReactNode } from 'react';

import { SavingView } from '@cdd/harness/graph/node-edits-views';
import type { Saving } from '@cdd/harness/graph/drawn-edits';

import { failures } from '../knowledge-graph/graph/graph-page';

// What a pane of the guidance page says of the edits it sent: Saving and Saved in the pane, as every node view says
// them (SavingView), and nothing else there. An edit not saved, and what a save left for the person to look at, such as
// the text a remove took from another file, show on the guidance panel's error icon with every other message of the
// page, never in the pane, where lines of it push the tree out of place (the person, 2026-12-17: "why are errors
// showing up in ther KG or Striu UI put at top on panelt"; 2026-12-18: "shouldnt noty appea here NO messafges should").
// pane is what the person calls the pane, such as Knowledge Graph.
export function PanelSavingView({ saving, pane }: { saving: Saving; pane: string }): ReactNode {
  useEffect(() => {
    if (saving.state === 'failed') failures.say(`Not saved in the ${pane}: ${saving.reason}`);
    if (saving.state === 'saved' && saving.note) failures.say(`Saved in the ${pane}, with this to look at: ${saving.note}`);
  }, [saving, pane]);
  if (saving.state === 'failed') return null;
  return <SavingView saving={saving.state === 'saved' ? { state: 'saved' } : saving} />;
}
