// How the Story UI draws a story's card, kept by hand in its presentation of Stories nodes: the card, collapsed or
// opened, its header with its drag handle, its expand, add and Delete, and the fields of its actor and its name. What is
// sent when a field is left, and what the add and Delete do, are the app's, handed in.
import type React from 'react';
import type { ReactNode } from 'react';

import { useChosenMark } from './chosen-mark';
import { useShownIn, ShownInput } from './shown-fields';
import { focusNameFieldOnDoubleClick, selectWholeName } from './name-fields';

// What a dragged node's handle and card take while it is dragged, from the app's drag handlers.
export interface DragHandle {
  draggable: boolean;
  onDragStart: (e: React.DragEvent<Element>) => void;
  onDragEnd: () => void;
}

// The card: opened or not, chosen or not, saving a move between increments or not, with the classes the drag under way
// gives it.
export function StoryCardShown({ isExpanded, isChosen = false, isSaving, extraClass, drag, children }: {
  isExpanded: boolean;
  isChosen?: boolean;
  isSaving: boolean;
  extraClass: string;
  drag: React.HTMLAttributes<HTMLDivElement>;
  children: ReactNode;
}) {
  const { ref, chosenClass } = useChosenMark(isChosen);
  return (
    <div ref={ref} className={`story-card${isExpanded ? ' expanded' : ''}${chosenClass}${isSaving ? ' saving-delivery' : ''}${extraClass}`} title={isSaving ? 'Saving the move between increments…' : undefined} {...drag}>
      {children}
    </div>
  );
}

// A new story's card, where its add put it, holding only the field its name is typed into until it is named.
export function NewStoryCard({ nameField }: { nameField: ReactNode }) {
  return (
    <div className="story-card being-named">
      <div className="story-card-header">
        <div className="type-label-row">
          <div className="type-label-center">
            <span className="type-label">STORY</span>
          </div>
        </div>
        {nameField}
      </div>
    </div>
  );
}

// The card's header, clicked to pick the story; a double-click puts the pointer in its name.
export function StoryCardHeader({ onClick, children }: { onClick: () => void; children: ReactNode }) {
  return <div className="story-card-header" onClick={onClick} onDoubleClick={focusNameFieldOnDoubleClick}>{children}</div>;
}

// The header's controls: the add at the row's start on its first card, the drag handle, the expand, add and Delete,
// then the actor's and the name's fields.
export function StoryCardControls({ leadAdd, handle, isExpanded, onExpand, add, removal, actor, name }: {
  leadAdd: ReactNode;
  handle: DragHandle;
  isExpanded: boolean;
  onExpand: () => void;
  add: ReactNode;
  removal: ReactNode;
  actor: ReactNode;
  name: ReactNode;
}) {
  return (<>
    <div className="type-label-row">
      <div className="type-label-left">
        {leadAdd}
        <span className="drag-handle" aria-hidden="true" draggable={handle.draggable} onDragStart={(e) => { e.stopPropagation(); handle.onDragStart(e); }} onDragEnd={() => { handle.onDragEnd(); }}>
          ⠿
        </span>
      </div>
      <div className="type-label-center">
        <span className="type-label">STORY</span>
      </div>
      <div className="type-label-right">
        <span className="node-actions">
          <button className="expand-btn" title="Expand story" onClick={(e) => { e.stopPropagation(); onExpand(); }}>
            {isExpanded ? '▲' : '▼'}
          </button>
          {add}
          {removal}
        </span>
      </div>
    </div>
    {actor}
    {name}
  </>);
}

// Who the story serves, its heading's actor or actors (`Customer, Clerk`), handed on trimmed on Enter or when the
// person leaves the field; an empty field names no one. The field keeps what is typed and shows shown anew when it changes.
export function StoryActorField({ storyName, shown, onLeft }: { storyName: string; shown: string; onLeft: (actor: string) => void }) {
  return (
    <ShownInput
      shown={shown}
      className="story-actor-input"
      aria-label={`Actor of ${storyName}`}
      placeholder="actor"
      onClick={(e) => e.stopPropagation()}
      onDoubleClick={(e) => { e.stopPropagation(); e.currentTarget.select(); }}
      onKeyDown={(e) => {
        if (e.key === 'Enter') { e.preventDefault(); onLeft(e.currentTarget.value.trim()); }
        if (e.key === 'Escape') e.currentTarget.value = shown;
      }}
      onBlur={(e) => onLeft(e.currentTarget.value.trim())}
    />
  );
}

// A name as typed into a content-editable field, which gives a space at its end or beside another back as a
// non-breaking space, made plain text: plain spaces, its ends trimmed, as the story map's file reads a name back.
const plainName = (typed: string) => typed.replace(/\u00a0/g, ' ').trim();

// A story's name, handed on on Enter or when the person leaves it. The field shows shown and the browser keeps what is
// typed into it: drawing each key's text back into the field would put the cursor at its start, so the next key would
// go in before the last. A content-editable field draws its text only when shown changes, so a cleared name is put back
// by hand and not handed on.
export function StoryNameField({ shown, onNamed }: { shown: string; onNamed: (name: string) => void }) {
  const shownIn = useShownIn(shown);
  const left = (field: HTMLElement) => {
    const name = plainName(field.textContent || '');
    if (!name) field.textContent = shown;
    else onNamed(name);
  };
  return (
    <div
      ref={shownIn}
      className="story-name-input"
      contentEditable={true}
      suppressContentEditableWarning={true}
      onDoubleClick={(e) => { e.stopPropagation(); e.currentTarget.focus(); selectWholeName(e.currentTarget); }}
      onKeyDown={(e) => {
        if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); e.stopPropagation(); left(e.currentTarget); }
        if (e.key === 'Escape') { e.currentTarget.textContent = shown; e.currentTarget.blur(); }
      }}
      onBlur={(e) => left(e.currentTarget)}
      onClick={(e) => e.stopPropagation()}
    />
  );
}
