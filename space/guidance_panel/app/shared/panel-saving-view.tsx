import { useEffect, type ReactNode } from 'react';

import { SavingView } from '@cdd/harness/graph/node-edits-views';
import type { Saving } from '@cdd/harness/graph/drawn-edits';

import { failures } from '../knowledge-graph/graph/graph-page';

// What a pane of the guidance page says of the edits it sent: Saving and Saved in the pane, as every node view says
// them (SavingView), and an edit not saved on the guidance panel's error icon with every other failure of the page,
// never in the pane (the person, 2026-12-17: "why are errors showing up in ther KG or Striu UI put at top on panelt").
// pane is what the person calls the pane, such as Knowledge Graph.
export function PanelSavingView({ saving, pane }: { saving: Saving; pane: string }): ReactNode {
  useEffect(() => {
    if (saving.state === 'failed') failures.say(`Not saved in the ${pane}: ${saving.reason}`);
  }, [saving, pane]);
  return saving.state === 'failed' ? null : <SavingView saving={saving} />;
}
