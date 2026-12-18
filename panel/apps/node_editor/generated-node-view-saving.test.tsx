import { afterEach, describe, expect, it } from 'vitest';
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { CddCallRefused } from '@cdd/cdd-shared';
import { EditsSentThrough } from '@cdd/harness/graph/node-edits-views';
import { EntriesCaughtBy, NodeView, NodeViewPartsFor, RefusedEntries, RefusedEntriesKeptBy, type NodeEntered } from '@cdd/harness/graph/node-view';
import { DrawnEdits, NodePlaces, type Saving } from '@cdd/harness/graph/drawn-edits';
import { EpicClientGenerated, type EpicData } from '@practices/stories/web/generated/model/epic';
import { EpicViewGenerated } from '@practices/stories/web/generated/model/epic-views';
import { StoryMapClientGenerated, type StoryMapData } from '@practices/stories/web/generated/model/story-map';
import { StoryMapViewGenerated } from '@practices/stories/web/generated/model/story-map-views';

// Card 2c07e4fa0690: the base every node view sends its edits through lives beside the graph's client (harness/graph),
// so a practice's generated node view, with no hand code, draws its edits and says Saving, Saved or why an edit was not
// saved by itself, and says nothing of its own when a page lends it the page's sending.
const MAP = '.context/story-map.md';
const EPIC: EpicData = { node_id: 'epic:sell', name: 'Sell', type: 'Epic', source: null, type_label: 'Epic', removal_question: '', practice: 'stories', path: 'sell', file_named_by_tools: MAP, file: MAP, read_path: 'sell', description_text: '', epics: [], stories: [] };

// An api that answers each read of the epic with it, and each edit as answer says: answered, or refused.
function apiAnswering(answer: () => Promise<unknown>) {
  return { post: async (path: string) => (path.endsWith('/show') ? EPIC : answer()) as never };
}

async function savedDescription(): Promise<void> {
  fireEvent.change(screen.getAllByRole('textbox')[0], { target: { value: 'Selling books' } });
  fireEvent.click(screen.getAllByRole('button', { name: 'Save' })[0]);
  await new Promise((settled) => setTimeout(settled, 0));
}

describe("A practice's generated node view", () => {
  afterEach(cleanup);

  describe('drawn with no page around it', () => {
    it('should say Saving while its edit is unanswered', async () => {
      render(<EpicViewGenerated client={new EpicClientGenerated(apiAnswering(() => new Promise(() => undefined)), EPIC)} />);
      await savedDescription();
      expect(screen.getByTestId('edit-saving').textContent).toBe('Saving…');
    });

    it('should say Saved once its edit answers', async () => {
      render(<EpicViewGenerated client={new EpicClientGenerated(apiAnswering(async () => null), EPIC)} />);
      await savedDescription();
      expect(screen.getByTestId('edit-saving').textContent).toBe('Saved');
    });

    it('should say why the server refused its edit, once', async () => {
      render(<EpicViewGenerated client={new EpicClientGenerated(apiAnswering(async () => { throw new CddCallRefused('The map is being written'); }), EPIC)} />);
      await savedDescription();
      expect(screen.getByTestId('edit-saving').textContent).toBe('Not saved: The map is being written');
    });
  });

  describe('drawn inside a page that lends it its sending', () => {
    it('should send its edit through the page, which says Saved, and say nothing itself', async () => {
      const said: Saving[] = [];
      const page = new DrawnEdits<null>(null, (_shown, saving) => said.push(saving));
      render(
        <EditsSentThrough sending={page}>
          <EpicViewGenerated client={new EpicClientGenerated(apiAnswering(async () => null), EPIC)} />
        </EditsSentThrough>,
      );
      await savedDescription();
      // The page's view shows once as the edit is drawn, saying Saving, and once as it is answered, saying Saved.
      const sayings = said.map((each) => each.state);
      expect([sayings, screen.queryByTestId('edit-saving')]).toEqual([['saving', 'saved'], null]);
    });
  });

  describe('built on its practice\'s base view, which builds on the base node view', () => {
    it('should be drawn as a node of its practice', async () => {
      const { container } = render(<EpicViewGenerated client={new EpicClientGenerated(apiAnswering(async () => null), EPIC)} />);
      await new Promise((settled) => setTimeout(settled, 0));
      expect(container.querySelector('.cdd-node-view.cdd-practice-stories.cdd-epic')).not.toBeNull();
    });

    it('should give what the person entered to the one place a page catches it, before it is sent', async () => {
      const caught: NodeEntered[] = [];
      render(
        <EntriesCaughtBy onEntered={(entered) => caught.push(entered)}>
          <EpicViewGenerated client={new EpicClientGenerated(apiAnswering(async () => null), EPIC)} />
        </EntriesCaughtBy>,
      );
      await savedDescription();
      expect(caught.map(({ kind, practice, entry }) => ({ kind, practice, entry }))).toEqual([{ kind: 'epic', practice: 'stories', entry: { field: 'descriptionText', value: 'Selling books' } }]);
    });
  });

  // Card a61f0a433ad0 (the person, 2026-12-16: "The base story views need to be sub classed so they fit into their
  // apps"): an application sets, for one practice, how the base node view says its edits, its read and what the person
  // entered, and the base's own behaviour is kept where the application sets nothing.
  describe('drawn inside an application that sets the parts of its practice', () => {
    it('should say its edits with the saving view the application set for its practice', async () => {
      render(
        <NodeViewPartsFor practice="stories" parts={{ savingView: (saving) => <p data-testid="app-saving">{saving.state}</p> }}>
          <EpicViewGenerated client={new EpicClientGenerated(apiAnswering(async () => null), EPIC)} />
        </NodeViewPartsFor>,
      );
      await savedDescription();
      expect([screen.getByTestId('app-saving').textContent, screen.queryByTestId('edit-saving')]).toEqual(['saved', null]);
    });

    it('should say its read with the read view the application set for its practice', async () => {
      render(
        <NodeViewPartsFor practice="stories" parts={{ readView: (read) => <p data-testid="app-read">{`${read.state} ${read.kind}`}</p> }}>
          <EpicViewGenerated client={EpicClientGenerated.named({ post: () => new Promise(() => undefined) }, MAP, 'sell')} />
        </NodeViewPartsFor>,
      );
      await new Promise((settled) => setTimeout(settled, 0));
      expect(screen.getByTestId('app-read').textContent).toBe('reading epic');
    });

    it('should give what the person entered to the entry hook the application set for its practice', async () => {
      const hooked: string[] = [];
      render(
        <NodeViewPartsFor practice="stories" parts={{ entered: ({ entry }) => hooked.push(JSON.stringify(entry)) }}>
          <NodeViewPartsFor practice="ux" parts={{ entered: () => hooked.push('ux') }}>
            <EpicViewGenerated client={new EpicClientGenerated(apiAnswering(async () => null), EPIC)} />
          </NodeViewPartsFor>
        </NodeViewPartsFor>,
      );
      await savedDescription();
      expect(hooked).toEqual(['{"field":"descriptionText","value":"Selling books"}']);
    });

    it('should keep the base saving view where the application set parts for another practice only', async () => {
      render(
        <NodeViewPartsFor practice="ux" parts={{ savingView: () => <p data-testid="app-saving">ux</p> }}>
          <EpicViewGenerated client={new EpicClientGenerated(apiAnswering(async () => null), EPIC)} />
        </NodeViewPartsFor>,
      );
      await savedDescription();
      expect([screen.getByTestId('edit-saving').textContent, screen.queryByTestId('app-saving')]).toEqual(['Saved', null]);
    });
  });

  describe('reading its node', () => {
    it('should say it could not read the node when its first read fails', async () => {
      render(<EpicViewGenerated client={EpicClientGenerated.named({ post: async () => { throw new CddCallRefused('No epic sell in the map'); } }, MAP, 'sell')} />);
      await new Promise((settled) => setTimeout(settled, 0));
      expect(screen.getByRole('alert').textContent).toBe('Could not read the epic: No epic sell in the map');
    });

    it('should read the node again once an edit that answers nothing is saved', async () => {
      const shows: string[] = [];
      render(<EpicViewGenerated client={new EpicClientGenerated({ post: async (path: string) => { if (path.endsWith('/show')) { shows.push(path); return EPIC as never; } return null as never; } }, EPIC)} />);
      await savedDescription();
      expect(shows.length).toBe(1);
    });

    it('should not read the node again when the edit answered the node itself', async () => {
      const shows: string[] = [];
      const map = { ...EPIC, node_id: 'map', type: 'StoryMap', read_path: '', path: '', formats: {}, format_states: [], refusal: '', text_left: '', scenarios_left: '', code_taken: '', code_left: '', givens_not_run: '', text_taken: '', scope: [], increments: [] } as unknown as StoryMapData;
      render(<StoryMapViewGenerated client={new StoryMapClientGenerated({ post: async (path: string) => { if (path.endsWith('/show')) shows.push(path); return map as never; } }, map)} />);
      fireEvent.change(screen.getAllByRole('textbox')[0], { target: { value: 'Books' } });
      fireEvent.click(screen.getAllByRole('button', { name: 'Save' })[0]);
      await new Promise((settled) => setTimeout(settled, 0));
      expect([shows.length, screen.getByTestId('edit-saving').textContent]).toEqual([0, 'Saved']);
    });

    it('should say the edit was saved and the node could not be read again when only the read back fails', async () => {
      let reads = 0;
      render(<EpicViewGenerated client={new EpicClientGenerated({ post: async (path: string) => { if (!path.endsWith('/show')) return null as never; reads += 1; throw new CddCallRefused('The map is being written'); } }, EPIC)} />);
      await savedDescription();
      expect([reads, screen.getByTestId('edit-saving').textContent, screen.getByRole('alert').textContent]).toEqual([1, 'Saved', 'Saved, but could not read the epic again: The map is being written']);
    });
  });

  describe('refused an edit', () => {
    it('should keep what the person typed', async () => {
      render(<EpicViewGenerated client={new EpicClientGenerated(apiAnswering(async () => { throw new CddCallRefused('The map is being written'); }), EPIC)} />);
      await savedDescription();
      expect((screen.getAllByRole('textbox')[0] as HTMLInputElement).value).toBe('Selling books');
    });
  });

  // Card 5257b958bc64, B5: the base node view keeps what the person typed in each field of its node in an edit the server
  // refused, which an application's field shows until it saves or the page lets it go (the Story UI kept its own copy,
  // StoryMapClient.typedRefused, before).
  describe('the base node view refused an edit typed in a field', () => {
    const refusing = async (): Promise<never> => { throw new CddCallRefused('The map is being written'); };
    const saving = async () => EPIC;
    // A node's view with a rename and a description entered from buttons, each sent with send, showing what it keeps.
    function Entered({ send }: { send: () => Promise<unknown> }) {
      return (
        <NodeView node={{ isRead: true }} kind="epic" practice="stories">
          {(edited) => (
            <>
              <output data-testid="kept-name">{edited.refused('name') ?? 'none'}</output>
              <output data-testid="kept-description">{edited.refused('descriptionText') ?? 'none'}</output>
              <button type="button" onClick={() => void edited.sent({ operation: 'rename', values: { name: 'Sell Books' } }, send, false)}>Rename</button>
              <button type="button" onClick={() => void edited.sent({ field: 'descriptionText', value: 'Selling books' }, send, false)}>Describe</button>
            </>
          )}
        </NodeView>
      );
    }
    const pressed = async (name: string) => {
      fireEvent.click(screen.getByRole('button', { name }));
      await new Promise((settled) => setTimeout(settled, 0));
    };
    const kept = () => [screen.getByTestId('kept-name').textContent, screen.getByTestId('kept-description').textContent];

    it('should keep the name the person typed once the rename is refused', async () => {
      render(<Entered send={refusing} />);
      await pressed('Rename');
      expect(kept()).toEqual(['Sell Books', 'none']);
    });

    it("should keep each field's words apart when two fields are refused", async () => {
      render(<Entered send={refusing} />);
      await pressed('Rename');
      await pressed('Describe');
      expect(kept()).toEqual(['Sell Books', 'Selling books']);
    });

    it('should keep nothing once the edit saves', async () => {
      render(<Entered send={saving} />);
      await pressed('Rename');
      expect(kept()).toEqual(['none', 'none']);
    });

    // Regression (a) of commit e99700941: a Retry that saved one field's edit let every refused field go, so the words
    // the person typed in the other field were thrown away. A Retry repeats the edit the node view sent, which lets go
    // only its own field once it saves.
    it("should keep the other field's words once a Retry saves the last field's edit", async () => {
      let answering: () => Promise<unknown> = refusing;
      const repeats: (() => Promise<unknown>)[] = [];
      const page = { sent: async (_drawing: unknown, send: () => Promise<unknown>) => { repeats.push(send); return send(); } } as unknown as DrawnEdits<null>;
      render(<EditsSentThrough sending={page}><Entered send={() => answering()} /></EditsSentThrough>);
      await pressed('Rename');
      await pressed('Describe');
      answering = saving;
      await act(async () => { await repeats[1]!(); });
      expect(kept()).toEqual(['Sell Books', 'none']);
    });

    // Regression (b) of commit e99700941: the words were kept by the node view alone, so a card folded and opened again,
    // or a node drawn again at its new path after its parent was renamed, showed the map's value. The page keeps them by
    // the node's place, named where the page's record of places names it now.
    describe('kept by the page, by the place of a node on it', () => {
      function Placed({ path }: { path: string }) {
        return (
          <NodeView node={{ isRead: true, read_path: path } as { isRead: boolean }} kind="epic" practice="stories">
            {(edited) => (
              <>
                <output data-testid="kept-name">{edited.refused('name') ?? 'none'}</output>
                <output data-testid="kept-description">none</output>
                <button type="button" onClick={() => void edited.sent({ operation: 'rename', values: { name: 'Sell Books' } }, refusing, false)}>Rename</button>
              </>
            )}
          </NodeView>
        );
      }
      const refusedThenDrawnAgain = async (drawnAgainAt: string, between: (places: NodePlaces) => void = () => undefined) => {
        const entries = new RefusedEntries();
        const places = new NodePlaces();
        entries.namedBy(places);
        const { unmount } = render(<RefusedEntriesKeptBy entries={entries}><Placed path="sell-books/fill-cart" /></RefusedEntriesKeptBy>);
        await pressed('Rename');
        unmount();
        act(() => between(places));
        render(<RefusedEntriesKeptBy entries={entries}><Placed path={drawnAgainAt} /></RefusedEntriesKeptBy>);
        return kept()[0];
      };

      it('should show the words typed once its card is folded and opened again', async () => {
        expect(await refusedThenDrawnAgain('sell-books/fill-cart')).toBe('Sell Books');
      });

      it('should show them on the node drawn at its new path once its parent is renamed', async () => {
        expect(await refusedThenDrawnAgain('shop-books/fill-cart', (places) => places.movedTo('sell-books', { file: '.context/story-map.md', read_path: 'shop-books' }))).toBe('Sell Books');
      });
    });

    it('should let the words go once the page lets every refused entry go', async () => {
      const entries = new RefusedEntries();
      render(<RefusedEntriesKeptBy entries={entries}><Entered send={refusing} /></RefusedEntriesKeptBy>);
      await pressed('Rename');
      act(() => entries.letGo());
      expect(kept()).toEqual(['none', 'none']);
    });
  });
});
