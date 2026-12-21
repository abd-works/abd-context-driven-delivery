import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, createEvent, fireEvent, render, screen } from '@testing-library/react';
import type { ExplorerEntryData, NodeData } from '../../../../harness/graph/web/generated/graph';
import { STORIES_IN_THE_KNOWLEDGE_GRAPH } from '@practices/stories/web/knowledge_graph';
import { ExplorerTrees } from '@cdd/harness/graph/explorer-trees';
import { DrawnEdits, type Saving, NodePlaces } from '@cdd/harness/graph/drawn-edits';
import { PagelessGraphView } from './graph-view-fixtures';
import { failures } from '@guidance-panel/shared/page-failures';
import { NodeGraphViews } from '@cdd/harness/graph/node-graph-views';
import type { NodeEditing } from '@cdd/harness/graph/node-edits';

const MAP = '.context/story-map.md';

function entry(node: NodeData, children: ExplorerEntryData[] = [], creations: { label: string; tool: string; arguments: Record<string, string> }[] = []): ExplorerEntryData {
  return { node, label: node.name, children, creations, rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: 0, files_changed_since_check: 0, edge: null, children_left_out: 0, violation_total: 0 } as unknown as ExplorerEntryData;
}

// The Stories tree's Story Map area, which has the root's empty path and no file of its own, offering a new Epic as the
// graph answers it, holding the epics given.
function storyMap(...epics: string[]): ExplorerEntryData {
  const area = { node_id: 'stories:Area:Story Map', name: 'Story Map', type: 'Area', type_label: 'Area', practice: 'stories', source: { file: '.', start_line: 0, end_line: 0 }, path: '' } as NodeData;
  const held = epics.map((name) => entry({ node_id: `epic-${name}`, name, type: 'Epic', type_label: 'Epic', practice: 'stories', source: { file: MAP, start_line: 1, end_line: 1 }, path: name.toLowerCase(), file_named_by_tools: MAP } as NodeData));
  return entry(area, held, [{ label: 'Epic', tool: 'story-map.new_epic', arguments: { file: MAP } }]);
}

describe('The Knowledge Graph tree, the Story Map area', () => {
  afterEach(cleanup);

  // The person, 2026-12-16: "we need to be able to create top level nodes e.g. Story Map needs a create Epic".
  // The + on the Story Map, the name typed, and the key that ends it; what the graph answers the batch, or a batch
  // that has not answered yet. The tree is never read again: each edit is drawn on it (DrawnEdits), as the pane draws it.
  function created(typed = 'Gift Books', key = 'Enter', answer: Record<string, unknown> | 'unanswered' = { failed: false, edits: [] }) {
    const posted: { path: string; body: Record<string, unknown> }[] = [];
    let trees = new ExplorerTrees([storyMap('Sell Books')]);
    let saving: Saving = { state: 'idle' };
    const drawn = new DrawnEdits(trees, (shown, said) => { trees = shown; saving = said; });
    const answered = (path: string) => (answer === 'unanswered' ? new Promise(() => undefined) : Promise.resolve(answer));
    const editing: NodeEditing = {
      views: new NodeGraphViews().registered(STORIES_IN_THE_KNOWLEDGE_GRAPH),
      api: { post: async <Result,>(path: string, body: Record<string, unknown>) => { posted.push({ path, body }); return (await answered(path)) as Result; } },
      sending: drawn,
      failed: (failure, context) => failures.failWith(failure, context),
    };
    const shown = () => <PagelessGraphView trees={trees} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} editing={editing} />;
    const view = render(shown());
    fireEvent.click(screen.getByRole('button', { name: 'Add to Story Map' }));
    fireEvent.click(screen.getByRole('button', { name: 'Add Epic to Story Map' }));
    const name = screen.getByRole('textbox', { name: 'New Epic' });
    fireEvent.change(name, { target: { value: typed } });
    fireEvent.keyDown(name, { key });
    return { posted, again: () => view.rerender(shown()), saving: () => saving };
  }

  // What the graph answers a batch that made Gift Books: the new epic whole, under the Story Map, after Sell Books.
  const MADE = {
    failed: false,
    edits: [{ tool: 'story-map.new_epic', position: 1, failure: '', refusal: '', told: {}, made: [{ under: 'stories:Area:Story Map', after: 'epic-Sell Books', entry: entry({ node_id: 'stories:Epic:.context:Gift Books', name: 'Gift Books', type: 'Epic', type_label: 'Epic', practice: 'stories', source: { file: MAP, start_line: 3, end_line: 3 }, path: 'gift-books', file_named_by_tools: MAP } as NodeData) }] }],
  };

  // The ids of the epics the Story Map shows, in order, once it is opened.
  function epicsShown(): string[] {
    if (!document.querySelector('li[data-kind="Epic"]')) fireEvent.click(screen.getByTestId('tree-expand'));
    return [...document.querySelectorAll('li[data-kind="Epic"], li[data-kind=""]')].map((each) => (each as HTMLElement).dataset.nodeId ?? '');
  }

  // A drag of the entry of from dropped near the top edge of the entry of to, as a browser sends it.
  function droppedBefore(from: string, to: string): void {
    const carried = new Map<string, string>();
    const transfer = { setData: (kind: string, value: string) => carried.set(kind, value), getData: () => '', get types() { return [...carried.keys()]; } };
    const row = (id: string) => document.querySelector(`[data-node-id="${id}"] > .tree-row`) as HTMLElement;
    for (const [kind, target] of [['dragStart', row(from)], ['dragOver', row(to)], ['drop', row(to)]] as const) {
      const event = createEvent[kind](target, { dataTransfer: transfer });
      Object.defineProperty(event, 'clientY', { value: 0.1 });
      fireEvent(target, event);
    }
  }

  // What the graph answers a batch whose one edit it refused: the failure named by its kind, and its refusal in words.
  function refusedWith(refusal: string) {
    return { failed: true, edits: [{ tool: 'story-map.new_epic', position: 0, failure: `NodeNameRefused: ${refusal}`, refusal, told: {} }] };
  }

  // What the graph answers a batch whose one edit failed with no refusal meant for the person.
  function failedWith(failure: string) {
    return { failed: true, edits: [{ tool: 'story-map.new_epic', position: 0, failure, refusal: '', told: {} }] };
  }

  const settled = () => new Promise((done) => setTimeout(done));

  describe('with a new Epic named through its +', () => {
    it('should send the node tool the graph names, with its arguments and the name typed', async () => {
      const { posted } = created();
      await settled();
      expect(posted).toEqual([{ path: '/graph/batch', body: { edits: [{ tool: 'story-map.new_epic', arguments: { file: MAP, name: 'Gift Books' } }] } }]);
    });

    it('should draw the new epic last in the Story Map at once, before the graph answers', async () => {
      const { again } = created('Gift Books', 'Enter', 'unanswered');
      await settled();
      again();
      expect(epicsShown()).toEqual(['epic-Sell Books', 'drawn:stories:Area:Story Map/Gift Books']);
    });

    it('should say Saving while the graph has not answered', async () => {
      const { saving } = created('Gift Books', 'Enter', 'unanswered');
      await settled();
      expect(saving()).toEqual({ state: 'saving' });
    });

    it('should draw the epic whole where the graph put it once it answers, before the tree is read again', async () => {
      const { again } = created('Gift Books', 'Enter', MADE);
      await settled();
      again();
      expect(epicsShown()).toEqual(['epic-Sell Books', 'stories:Epic:.context:Gift Books']);
    });

    it('should say Saved once the graph answers', async () => {
      const { saving } = created('Gift Books', 'Enter', MADE);
      await settled();
      expect(saving()).toEqual({ state: 'saved' });
    });

    it('should move the new epic before Sell Books with no read between, naming it by the path the graph gave it', async () => {
      const { again, posted } = created('Gift Books', 'Enter', MADE);
      await settled();
      again();
      epicsShown();
      droppedBefore('stories:Epic:.context:Gift Books', 'epic-Sell Books');
      await settled();
      again();
      expect([posted[1], epicsShown()]).toEqual([{ path: '/graph/batch', body: { edits: [{ tool: 'epic.move_before', arguments: { file: MAP, read_path: 'gift-books', other: { file: MAP, read_path: 'sell books' } } }] } }, ['stories:Epic:.context:Gift Books', 'epic-Sell Books']]);
    });
  });

  // Found walking the served Graph app, 2026-12-16: a new Increment added through the + of the closed Increments area
  // said Saved, but showed nowhere until the person opened the area.
  describe('with the Story Map closed when the + adds to it', () => {
    const shownNow = (id: string) => document.querySelector(`li[data-node-id="${id}"]`) !== null;

    it('should open the Story Map so the new epic shows at once, before the graph answers', async () => {
      const { again } = created('Gift Books', 'Enter', 'unanswered');
      await settled();
      again();
      expect(shownNow('drawn:stories:Area:Story Map/Gift Books')).toBe(true);
    });
  });

  describe('with a new Epic added through the + of the practice, the Story Map under it closed', () => {
    it('should open the entry the graph put the epic under, so it shows once the graph answers', async () => {
      const practice = entry({ node_id: 'stories:Practice:stories', name: 'stories', type: 'Practice', type_label: 'Practice', practice: 'stories', source: null, path: '' } as unknown as NodeData, [storyMap('Sell Books')], [{ label: 'Epic', tool: 'story-map.new_epic', arguments: { file: MAP } }]);
      let trees = new ExplorerTrees([practice]);
      const drawn = new DrawnEdits(trees, (shown) => { trees = shown; });
      const editing: NodeEditing = { views: new NodeGraphViews().registered(STORIES_IN_THE_KNOWLEDGE_GRAPH), api: { post: async <Result,>() => MADE as Result }, sending: drawn, failed: (failure, context) => failures.failWith(failure, context) };
      const shown = () => <PagelessGraphView trees={trees} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} editing={editing} />;
      const view = render(shown());
      fireEvent.click(screen.getByRole('button', { name: 'Add to stories' }));
      fireEvent.click(screen.getByRole('button', { name: 'Add Epic to stories' }));
      const name = screen.getByRole('textbox', { name: 'New Epic' });
      fireEvent.change(name, { target: { value: 'Gift Books' } });
      fireEvent.keyDown(name, { key: 'Enter' });
      await settled();
      view.rerender(shown());
      // Counted by every entry that shows the name, so a drawn entry left beside the real one fails it.
      const shownAs = [...document.querySelectorAll('li[data-node-id]')].filter((each) => each.querySelector(':scope > .tree-row')?.textContent?.includes('Gift Books')).map((each) => (each as HTMLElement).dataset.nodeId);
      expect(shownAs).toEqual(['stories:Epic:.context:Gift Books']);
    });
  });

  describe('with the new epic dropped on the Story Map itself', () => {
    it('should move it first among the epics, before Sell Books, drawn there at once', async () => {
      const { again, posted } = created('Gift Books', 'Enter', MADE);
      await settled();
      again();
      epicsShown();
      droppedBefore('stories:Epic:.context:Gift Books', 'stories:Area:Story Map');
      await settled();
      again();
      expect([posted[1], epicsShown()]).toEqual([{ path: '/graph/batch', body: { edits: [{ tool: 'epic.move_before', arguments: { file: MAP, read_path: 'gift-books', other: { file: MAP, read_path: 'sell books' } } }] } }, ['stories:Epic:.context:Gift Books', 'epic-Sell Books']]);
    });
  });

  describe('with an edit the graph fails', () => {
    afterEach(() => vi.restoreAllMocks());

    it('should take the drawn epic back', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      const { again } = created('Gift Books', 'Enter', failedWith('PersistentNodeNotFound: no StoryMap at .context/story-map.md'));
      await settled();
      again();
      expect(epicsShown()).toEqual(['epic-Sell Books']);
    });

    it('should say why it was not saved', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      const { saving } = created('Gift Books', 'Enter', failedWith('PersistentNodeNotFound: no StoryMap at .context/story-map.md'));
      await settled();
      expect(saving()).toEqual({ state: 'failed', reason: 'PersistentNodeNotFound: no StoryMap at .context/story-map.md' });
    });
  });

  describe('with a name the graph refuses', () => {
    afterEach(() => vi.restoreAllMocks());

    it('should show the refusal beside the +, in the words the graph says it', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('Sell Books', 'Enter', refusedWith('the story map already holds an epic called Sell Books'));
      await settled();
      expect(screen.getByText('the story map already holds an epic called Sell Books')).toBeTruthy();
    });

    it('should clear the refusal once the person presses elsewhere on the page', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('Sell Books', 'Enter', refusedWith('the story map already holds an epic called Sell Books'));
      await settled();
      fireEvent.pointerDown(document.body);
      expect(screen.queryByRole('status')).toBeNull();
    });

    it('should clear the refusal once the person closes it', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('Sell Books', 'Enter', refusedWith('the story map already holds an epic called Sell Books'));
      await settled();
      fireEvent.click(screen.getByRole('button', { name: 'Close the refusal' }));
      expect(screen.queryByRole('status')).toBeNull();
    });

    it('should clear the refusal once the person presses Escape', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('Sell Books', 'Enter', refusedWith('the story map already holds an epic called Sell Books'));
      await settled();
      fireEvent.keyDown(document, { key: 'Escape' });
      expect(screen.queryByRole('status')).toBeNull();
    });

    it('should keep the refusal while the person presses on it', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('Sell Books', 'Enter', refusedWith('the story map already holds an epic called Sell Books'));
      await settled();
      fireEvent.pointerDown(screen.getByRole('status'));
      expect(screen.getByRole('status').textContent).toContain('the story map already holds an epic called Sell Books');
    });

    it('should send nothing to the failure pane, since a refusal is no failure', async () => {
      const failed = vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('Sell Books', 'Enter', refusedWith('the story map already holds an epic called Sell Books'));
      await settled();
      expect(failed).not.toHaveBeenCalled();
    });
  });

  describe('with an edit that failed with no refusal meant for the person', () => {
    afterEach(() => vi.restoreAllMocks());

    it('should send the failure, by its kind, to the failure pane', async () => {
      const failed = vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('Gift Books', 'Enter', failedWith('PersistentNodeNotFound: no StoryMap at .context/story-map.md'));
      await settled();
      expect((failed.mock.calls[0]?.[0] as Error | undefined)?.message).toBe('PersistentNodeNotFound: no StoryMap at .context/story-map.md');
    });
  });

  describe('with no name typed', () => {
    afterEach(() => vi.restoreAllMocks());

    it('should send the blank name, so the graph says what is missing', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      const { posted } = created('  ', 'Enter', refusedWith('an epic needs a name'));
      await settled();
      expect(posted).toEqual([{ path: '/graph/batch', body: { edits: [{ tool: 'story-map.new_epic', arguments: { file: MAP, name: '' } }] } }]);
    });

    it('should show the refusal that the epic needs a name', async () => {
      vi.spyOn(failures, 'failWith').mockImplementation(() => undefined);
      created('  ', 'Enter', refusedWith('an epic needs a name'));
      await settled();
      expect(screen.getByText('an epic needs a name')).toBeTruthy();
    });
  });

  describe('with the name left by Escape', () => {
    it('should send nothing', async () => {
      const { posted } = created('Gift Books', 'Escape');
      await settled();
      expect(posted).toEqual([]);
    });
  });
});

// From the review of 8b9213ee7496: a renamed node the person had open stays open under its new id, and once they close
// it, it stays closed, even when its entry is drawn again, as when the entry above it is closed and opened again.
describe('The Knowledge Graph tree, a renamed node the person had open', () => {
  afterEach(cleanup);

  const storyNamed = (name: string) => ({ node_id: `story-${name}`, name, type: 'Story', type_label: 'Story', practice: 'stories', source: { file: MAP, start_line: 2, end_line: 2 }, path: `sell/${name.toLowerCase()}`, file_named_by_tools: MAP }) as NodeData;
  const scenario = entry({ node_id: 'scenario-pay', name: 'Pay', type: 'Scenario', type_label: 'Scenario', practice: 'stories', source: { file: MAP, start_line: 3, end_line: 3 }, path: 'sell/checkout/pay', file_named_by_tools: MAP } as NodeData);
  const epic = (story: ExplorerEntryData) => entry({ node_id: 'epic-sell', name: 'Sell', type: 'Epic', type_label: 'Epic', practice: 'stories', source: { file: MAP, start_line: 1, end_line: 1 }, path: 'sell', file_named_by_tools: MAP } as NodeData, [story]);
  const editing: NodeEditing = { views: new NodeGraphViews(), api: { post: async () => null }, sending: { sent: async (_drawing, send) => send(), places: new NodePlaces() }, failed: (failure, context) => failures.failWith(failure, context) };
  const shown = (trees: ExplorerTrees) => <PagelessGraphView trees={trees} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} editing={editing} />;
  const toggle = (label: string) => fireEvent.click(screen.getByRole('button', { name: new RegExp(`^(Expand|Collapse) ${label}$`) }));

  it('should stay closed once closed, when its entry is drawn again', () => {
    const before = new ExplorerTrees([epic(entry(storyNamed('Checkout'), [scenario]))]);
    const view = render(shown(before));
    toggle('Sell');
    toggle('Checkout');
    view.rerender(shown(before.withReplaced('story-Checkout', entry(storyNamed('Pay Out'), [scenario]))));
    toggle('Pay Out');
    toggle('Sell');
    toggle('Sell');
    expect(screen.getByRole('button', { name: /^(Expand|Collapse) Pay Out$/ }).getAttribute('aria-expanded')).toBe('false');
  });
});
