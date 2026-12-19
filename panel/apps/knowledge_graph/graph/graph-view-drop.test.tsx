import { afterEach, describe, expect, it } from 'vitest';
import { NodePlaces } from '@cdd/harness/graph/drawn-edits';
import { cleanup, createEvent, fireEvent, render, screen, waitFor } from '@testing-library/react';
import type { ExplorerEntryData, NodeData } from '@cdd/harness/graph/graph';
import { STORIES_IN_THE_KNOWLEDGE_GRAPH } from '@practices/stories/web/knowledge_graph';
import { ExplorerTrees } from '@cdd/harness/graph/explorer-trees';
import { PagelessGraphView } from './graph-view-fixtures';
import { NodeGraphViews } from '@cdd/harness/graph/node-graph-views';
import type { NodeEditing } from '@cdd/harness/graph/node-edits';

const FILE = '.context/story-map.md';
const EDITING: NodeEditing = { views: new NodeGraphViews().registered(STORIES_IN_THE_KNOWLEDGE_GRAPH), api: { post: async () => null }, sending: { sent: async (_drawing, send) => send(), places: new NodePlaces() }, failed: () => undefined };

function epic(name: string): ExplorerEntryData {
  const node = { node_id: `epic-${name}`, name, type: 'Epic', type_label: 'Epic', practice: 'stories', source: { file: FILE, start_line: 1, end_line: 1 }, path: name.toLowerCase(), file_named_by_tools: FILE } as NodeData;
  return { node, label: name, children: [], rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: 0, files_changed_since_check: 0, edge: null, children_left_out: 0 } as unknown as ExplorerEntryData;
}

// The row of the entry of the epic called name.
function rowOf(name: string): HTMLElement {
  return document.querySelector(`[data-node-id="epic-${name}"] > .tree-row`) as HTMLElement;
}

const carried = new Map<string, string>();
const transfer = { setData: (kind: string, value: string) => carried.set(kind, value), getData: () => '', get types() { return [...carried.keys()]; } };

// A drag event on target, as a browser sends it, depth down its row (jsdom lays nothing out, so a row's box is 0 high).
function dragged(kind: 'dragStart' | 'dragOver' | 'dragLeave' | 'dragEnd', target: HTMLElement, depth = 0, relatedTarget: Element | null = null): void {
  const event = createEvent[kind](target, { dataTransfer: transfer });
  Object.defineProperty(event, 'clientY', { value: depth });
  Object.defineProperty(event, 'relatedTarget', { value: relatedTarget });
  fireEvent(target, event);
}

function cues(): Record<string, string> {
  return Object.fromEntries(['One', 'Two', 'Three'].map((name) => [name, [...rowOf(name).classList].filter((each) => each.startsWith('is-drop')).join(' ')]));
}

describe('The Knowledge Graph tree, an epic dragged over another', () => {
  afterEach(() => {
    carried.clear();
    cleanup();
  });

  function tree(names: string[]) {
    return <PagelessGraphView trees={new ExplorerTrees(names.map(epic))} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(entry) => entry.rules} onSelect={() => undefined} editing={EDITING} />;
  }

  function shown() {
    const drawn = render(tree(['One', 'Two', 'Three']));
    dragged('dragStart', rowOf('One'));
    return drawn;
  }

  describe('near the top edge of the third', () => {
    it('should draw a line over the third entry alone', () => {
      shown();
      dragged('dragOver', rowOf('Three'), 0.1);
      expect(cues()).toEqual({ One: '', Two: '', Three: 'is-drop-before' });
    });
  });

  describe('in the middle of the third', () => {
    it('should draw a dashed border round the third entry alone', () => {
      shown();
      dragged('dragOver', rowOf('Three'), 0.5);
      expect(cues()).toEqual({ One: '', Two: '', Three: 'is-drop-over' });
    });
  });

  describe('then over the name inside the third entry', () => {
    it('should keep the line over the entry', () => {
      shown();
      dragged('dragOver', rowOf('Three'), 0.1);
      dragged('dragLeave', rowOf('Three'), 0, rowOf('Three').querySelector('.node-name'));
      expect(cues().Three).toBe('is-drop-before');
    });
  });

  describe('then over the second, the third shown first', () => {
    it('should move the cue to the second entry', () => {
      shown();
      dragged('dragOver', rowOf('Three'), 0.5);
      dragged('dragOver', rowOf('Two'), 0.5);
      expect(cues()).toEqual({ One: '', Two: 'is-drop-over', Three: '' });
    });
  });

  // From the review of card 8a9da626cc14: the dragged entry's own end of the drag never comes once it has left the page.
  describe('then the tree drawn again without the dragged entry, as when its node is removed meanwhile', () => {
    it('should draw no cue on the entries left', () => {
      const drawn = shown();
      dragged('dragOver', rowOf('Three'), 0.1);
      drawn.rerender(tree(['Two', 'Three']));
      expect([rowOf('Two').className, rowOf('Three').className]).toEqual(['tree-row', 'tree-row']);
    });
  });

  // From the review of card 85ef451324b4: the tree is drawn again on every answer from the server, each entry under a
  // new object, and the dragged entry drawn again so has not left the tree.
  describe('then the tree drawn again with every entry under a new object, the dragged one included', () => {
    it('should keep the cue where it was', () => {
      const drawn = shown();
      dragged('dragOver', rowOf('Three'), 0.1);
      drawn.rerender(tree(['One', 'Two', 'Three']));
      expect(cues()).toEqual({ One: '', Two: '', Three: 'is-drop-before' });
    });

    it('should go on with the drag over the next entry', () => {
      const drawn = shown();
      dragged('dragOver', rowOf('Three'), 0.1);
      drawn.rerender(tree(['One', 'Two', 'Three']));
      dragged('dragOver', rowOf('Two'), 0.5);
      expect(cues()).toEqual({ One: '', Two: 'is-drop-over', Three: '' });
    });
  });

  describe('then the drag ends without a drop, as Escape or a drop outside the tree ends it', () => {
    it('should draw no cue on any entry', () => {
      shown();
      dragged('dragOver', rowOf('Three'), 0.1);
      dragged('dragEnd', rowOf('One'));
      expect(cues()).toEqual({ One: '', Two: '', Three: '' });
    });
  });
});

// Card 8ea31046d88c: a drag over a node whose tools move it before no other, such as an outline's example, whose place
// its table gives it, built that node's move_before with `moveBefore!` and threw, which no compiler caught.
describe('The Knowledge Graph tree, an epic dragged over an example, which its tools move before no other node', () => {
  afterEach(() => {
    carried.clear();
    cleanup();
  });

  function example(name: string): ExplorerEntryData {
    const entry = epic(name);
    return { ...entry, node: { ...entry.node, type: 'Example', type_label: 'Example', path: `sell-books/add-book/add-one-book/${name.toLowerCase()}`, file_named_by_tools: 'story_tests/sell-books/sell_books_story.test.md' } as NodeData };
  }

  it('should draw no cue on it, and fail nowhere', () => {
    render(<PagelessGraphView trees={new ExplorerTrees([epic('One'), example('Two')])} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(entry) => entry.rules} onSelect={() => undefined} editing={EDITING} />);
    dragged('dragStart', rowOf('One'));
    dragged('dragOver', rowOf('Two'), 0.9);
    expect([...rowOf('Two').classList].filter((each) => each.startsWith('is-drop'))).toEqual([]);
  });
});

// Card 6ca69e300aec: a sub-epic dragged in the Knowledge Graph could only be dropped inside another, never before or after
// a sibling, so sub-epics could not be put in order.
describe('The Knowledge Graph tree, a sub-epic dragged over a sibling under its epic', () => {
  afterEach(() => {
    carried.clear();
    cleanup();
  });

  function subEpic(name: string): ExplorerEntryData {
    const entry = epic(name);
    return { ...entry, node: { ...entry.node, type: 'SubEpic', type_label: 'Sub-epic', path: `top/${name.toLowerCase()}` } } as ExplorerEntryData;
  }

  async function shown() {
    const top = { ...epic('Top'), children: ['One', 'Two', 'Three'].map(subEpic) } as ExplorerEntryData;
    render(<PagelessGraphView trees={new ExplorerTrees([top])} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(entry) => entry.rules} onSelect={() => undefined} editing={EDITING} />);
    fireEvent.click(screen.getByRole('button', { name: 'Expand Top' }));
    await waitFor(() => expect(rowOf('One')).toBeTruthy());
    dragged('dragStart', rowOf('One'));
  }

  it('should draw a line over the sibling near its top edge, to drop the sub-epic before it', async () => {
    await shown();
    dragged('dragOver', rowOf('Three'), 0.1);
    expect(cues()).toEqual({ One: '', Two: '', Three: 'is-drop-before' });
  });

  it('should draw a line under the last sibling near its bottom edge, to drop the sub-epic after it', async () => {
    await shown();
    dragged('dragOver', rowOf('Three'), 0.9);
    expect(cues()).toEqual({ One: '', Two: '', Three: 'is-drop-after' });
  });
});

// An epic and a sub-epic are one kind of node, which the story map's tools move before each other (Epic.move_before
// takes any epic), so a sub-epic dragged to the top of the map, or an epic into a list of sub-epics, goes before or after.
describe('The Knowledge Graph tree, a sub-epic dragged over an epic at the top of the map', () => {
  afterEach(() => {
    carried.clear();
    cleanup();
  });

  async function shown() {
    const inner = { ...epic('Inner'), node: { ...epic('Inner').node, type: 'SubEpic', type_label: 'Sub-epic', path: 'two/inner' } } as ExplorerEntryData;
    const two = { ...epic('Two'), children: [inner] } as ExplorerEntryData;
    render(<PagelessGraphView trees={new ExplorerTrees([epic('One'), two])} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(entry) => entry.rules} onSelect={() => undefined} editing={EDITING} />);
    fireEvent.click(screen.getByRole('button', { name: 'Expand Two' }));
    await waitFor(() => expect(rowOf('Inner')).toBeTruthy());
    dragged('dragStart', rowOf('Inner'));
  }

  function cue(name: string): string {
    return [...rowOf(name).classList].filter((each) => each.startsWith('is-drop')).join(' ');
  }

  it('should draw a line over the epic near its top edge, to put the sub-epic before it at the top of the map', async () => {
    await shown();
    dragged('dragOver', rowOf('One'), 0.1);
    expect(cue('One')).toBe('is-drop-before');
  });

  it('should draw a line under the epic near its bottom edge, to put the sub-epic after it', async () => {
    await shown();
    dragged('dragOver', rowOf('One'), 0.9);
    expect(cue('One')).toBe('is-drop-after');
  });
});
