import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import type { CddApi } from '@cdd/cdd-shared';
import type { NodeData } from '@cdd/harness/graph/graph';
import { STORIES_NODE_KINDS } from '@cdd/practices/stories/stories-node-kinds';
import { NodeGraphViews } from '../knowledge-graph/graph/node-graph-views';

// Card 8acdaf08f351, Edit A Node's Allowed Properties: the Node Editor drew a story from what the graph's tree answers of
// any node, and so left its description and actor out with a note that they could not be shown yet. It now draws the
// story's generated whole view over the story's own generated client, which reads the story (story.show) before drawing
// it, and reads it again after an edit that answers the story map rather than the story.
const MAP = '.context/story-map.md';
const STORY = 'sell-books/fill-cart/add-book-to-cart';
const atStory = (how: string) => `/story/${encodeURIComponent(MAP)}/${encodeURIComponent(STORY)}/${how}`;

// The story as the graph's tree answers it: no values of its own.
const NODE = { node_id: STORY, name: 'Add Book To Cart', type: 'Story', type_label: 'Story', practice: 'stories', source: { file: MAP, start_line: 9, end_line: 9 }, path: STORY, file_named_by_tools: MAP } as NodeData;

// The cdd server as the page reaches it: story.show answers the story as the graph holds it now, and story.change_actor
// changes its actor and answers the story map.
function bookshop(posted: string[]): CddApi {
  let actor = 'Customer';
  const story = () => ({ node_id: STORY, name: 'Add Book To Cart', type: 'Story', source: null, type_label: 'Story', practice: 'stories', path: STORY, file_named_by_tools: MAP, file: MAP, read_path: STORY, description_text: 'A Customer puts a book in the cart', scenarios: [], story_type: 'user', actor, acceptance_tests: [], scenarios_files: [] });
  return {
    post: async <Result,>(path: string, body: Record<string, unknown>) => {
      posted.push(path);
      if (path === atStory('change-actor')) actor = String(body.actor);
      return (path === atStory('show') ? story() : { file: MAP }) as Result;
    },
  };
}

function storyEditor(posted: string[] = []) {
  return render(<>{new NodeGraphViews().registered(STORIES_NODE_KINDS).ofType('Story')!.whole(bookshop(posted), NODE)}</>);
}

const fieldValue = (label: string) => screen.getByText(label, { selector: '.cdd-field-label' }).parentElement!;

describe('The Node Editor showing a story', () => {
  afterEach(cleanup);

  it("should show the story's actor and description, read from the story", async () => {
    storyEditor();
    expect(((await screen.findByDisplayValue('A Customer puts a book in the cart')) as HTMLInputElement).value).toBe('A Customer puts a book in the cart');
    expect(fieldValue('Actor').querySelector('input')!.value).toBe('Customer');
  });

  it('should say nothing is left out of it', async () => {
    storyEditor();
    await screen.findByDisplayValue('A Customer puts a book in the cart');
    expect(screen.queryByText(/cannot be shown or changed here yet/)).toBeNull();
  });

  describe('whose actor is changed and saved', () => {
    it('should show the actor read again from the story', async () => {
      const posted: string[] = [];
      storyEditor(posted);
      await screen.findByDisplayValue('A Customer puts a book in the cart');
      fireEvent.change(fieldValue('Actor').querySelector('input')!, { target: { value: 'Shopper' } });
      fireEvent.click(fieldValue('Actor').querySelector('button')!);
      await expect.poll(() => posted).toEqual([atStory('show'), atStory('change-actor'), atStory('show')]);
    });
  });
});
