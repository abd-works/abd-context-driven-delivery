// How the Story UI draws adding a node, kept by hand in its presentation of Stories nodes: the add button and the name
// field of the new node, over the naming the Stories sub-type lends the page's node views (NamingContext).
import type React from 'react';
import { useNaming } from '@practices/stories/web/story-map-shown';
import type { NewNode } from '@practices/stories/web/stories-on-the-map';

import { AddButton, NewNameField } from './node-buttons';

// An add, drawn by AddButton: the new node's card shows at once where the add puts it, its name field focused to type
// into (NewNodeNameField), and nothing is sent until the person names it. adds is where the new node goes and its kind.
export function AddNodeButton({ adds, ...drawn }: { className: string; title: string; buttonLabel?: string; style?: React.CSSProperties; adds: NewNode }) {
  const naming = useNaming();
  return <AddButton {...drawn} onAdd={() => naming.begin(adds)} />;
}

// The name field of a new node, drawn by NewNameField: named, the node is added with the name typed, or the name a new
// node of its kind takes when nothing is typed; dropped, it goes.
export function NewNodeNameField(drawn: { kind: string; placeholder: string; className: string }) {
  const naming = useNaming();
  return <NewNameField {...drawn} onNamed={(name) => void naming.finish(name)} onDropped={() => naming.cancel()} />;
}
