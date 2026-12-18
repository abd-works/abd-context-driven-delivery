// How the Story UI draws a node's add and Delete, and the name field of a node just added, kept by hand in its
// presentation of Stories nodes. Where an add puts the new node, and what is sent when it is named or removed, are the
// app's, handed in.
import type React from 'react';
import { useLayoutEffect, useRef, useState } from 'react';
import { NodeNaming, NodeRemoval, type RemovableNode, type RemovalAsked } from '@cdd/harness/graph/node-view';

// An add: onAdd shows the new node's card where the add puts it; a double-click on the button opens nothing behind it.
export function AddButton({ className, title, buttonLabel = '+', style, onAdd }: {
  className: string;
  title: string;
  buttonLabel?: string;
  style?: React.CSSProperties;
  onAdd: () => void;
}) {
  return (
    <button
      className={className}
      title={title}
      style={style}
      onClick={(e) => { e.stopPropagation(); onAdd(); }}
      onDoubleClick={(e) => e.stopPropagation()}
    >
      {buttonLabel}
    </button>
  );
}

// The name field of a new node, on its card where the add put it, focused as it shows: the Story UI's look of the base's
// one naming of a node being added (NodeNaming), which names it on Enter or on leaving with a name typed, and drops it on
// Escape or on leaving with none.
export function NewNameField({ kind, placeholder, className, onNamed, onDropped }: {
  kind: string;
  placeholder: string;
  className: string;
  onNamed: (name: string) => void;
  onDropped: () => void;
}) {
  return (
    <NodeNaming onNamed={onNamed} onDropped={onDropped}>
      {(naming) => (
        <input
          className={`${className} new-node-name`}
          aria-label={`Name of the new ${kind}`}
          autoFocus
          placeholder={placeholder}
          value={naming.typed}
          onClick={(e) => e.stopPropagation()}
          onDoubleClick={(e) => e.stopPropagation()}
          onChange={(e) => naming.typedAs(e.target.value)}
          onKeyDown={naming.keyPressed}
          onBlur={naming.left}
        />
      )}
    </NodeNaming>
  );
}

// A node's Delete: the Story UI's look of the base's one ask before a removal (NodeRemoval), naming the node and what
// goes with it, so one stray press never takes a sub-epic and its stories off the map. The − asks and, pressed again,
// stops asking; Delete removes, Cancel, Escape or a press elsewhere leaves the node.
export function RemoveButton({ title, node, onRemove }: { title: string; node: RemovableNode; onRemove: () => void }) {
  return <NodeRemoval node={node} onRemove={onRemove}>{(asked) => <RemoveAsked title={title} asked={asked} />}</NodeRemoval>;
}

function RemoveAsked({ title, asked }: { title: string; asked: RemovalAsked }) {
  const [rightwards, setRightwards] = useState(false);
  const question = useRef<HTMLSpanElement>(null);
  // The question opens leftwards from the button; beside a button near the window's left edge, such as an increment's,
  // that runs off the window and hides Delete and Cancel, so there it opens rightwards instead.
  useLayoutEffect(() => {
    if (!asked.asking) { setRightwards(false); return; }
    if (question.current && question.current.getBoundingClientRect().left < 0) setRightwards(true);
  }, [asked.asking]);
  return (
    <span ref={asked.heldIn} className="add-node-popover" onClick={(e) => e.stopPropagation()} onDoubleClick={(e) => e.stopPropagation()}>
      <button className="node-btn minus-btn" title={title} onClick={(e) => { e.stopPropagation(); if (asked.asking) asked.cancel(); else asked.ask(); }}>−</button>
      {asked.asking && (
        <span ref={question} className={`add-node-popover-card remove-node-question${rightwards ? ' opens-rightwards' : ''}`} role="dialog" aria-label={`${title} dialog`}>
          <span>{asked.question}</span>
          <button className="save-inline-btn" type="button" autoFocus onClick={asked.confirm}>Delete</button>
          <button className="cancel-inline-btn" type="button" onClick={asked.cancel}>Cancel</button>
        </span>
      )}
    </span>
  );
}
