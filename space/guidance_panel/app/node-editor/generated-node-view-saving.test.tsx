import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { CddCallRefused } from '@cdd/cdd-shared';
import { EditsSentThrough } from '@cdd/harness/graph/node-edits-views';
import { DrawnEdits, type Saving } from '@cdd/harness/graph/drawn-edits';
import { EpicClientGenerated, type EpicData } from '@cdd/practices/stories/model/epic';
import { EpicViewGenerated } from '@cdd/practices/stories/model/epic-views';

// Card 2c07e4fa0690: the base every node view sends its edits through lives beside the graph's client (harness/graph),
// so a practice's generated node view, with no hand code, draws its edits and says Saving, Saved or why an edit was not
// saved by itself, and says nothing of its own when a page lends it the page's sending.
const MAP = '.context/story-map.md';
const EPIC: EpicData = { node_id: 'epic:sell', name: 'Sell', type: 'Epic', source: null, type_label: 'Epic', practice: 'stories', path: 'sell', file_named_by_tools: MAP, file: MAP, read_path: 'sell', description_text: '', epics: [], stories: [] };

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
      expect([said.map((each) => each.state), screen.queryByTestId('edit-saving')]).toEqual([['saving', 'saved'], null]);
    });
  });
});
