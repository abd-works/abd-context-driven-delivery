import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import type { CddApi } from '@cdd/cdd-shared';
import type { NodeData } from '@cdd/harness/graph/graph';
import { STORIES_NODE_KINDS } from '@practices/stories/web/generated/stories-node-kinds';
import { StoriesNodeViewGenerated } from '@practices/stories/web/generated/stories-node-view';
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
  return render(<>{new NodeGraphViews().registered(STORIES_NODE_KINDS, StoriesNodeViewGenerated).ofType('Story')!.whole(bookshop(posted), NODE)}</>);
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

// Card 738d424bad28, Edit A Node's Allowed Properties: every story kind's editor is its generated whole view, which reads
// the node before drawing it and reads it again after an edit that answers the story map rather than the node.
function practiceServer(tools: string, file: string, path: string, posted: string[], sent: Record<string, unknown>[] = []): CddApi {
  const at = (how: string) => `/${tools}/${encodeURIComponent(file)}/${encodeURIComponent(path)}/${how}`;
  let description = 'As it was written';
  return {
    post: async <Result,>(route: string, body: Record<string, unknown>) => {
      posted.push(route.slice(at('').length));
      sent.push(body);
      if (route === at('edit-description')) description = String(body.description);
      const node = { node_id: path, name: path.split('/').pop(), type: tools, source: null, type_label: tools, practice: 'stories', path, file_named_by_tools: file, file, read_path: path, description_text: description, epics: [], stories: [], scenarios: [], acceptance_tests: [], scenarios_files: [], steps: [], examples: [], ands: [] };
      return (route === at('show') ? node : { file }) as Result;
    },
  };
}

function kindEditor(type: string, tools: string, file: string, path: string, posted: string[], sent: Record<string, unknown>[] = []) {
  const node = { node_id: path, name: path.split('/').pop(), type, type_label: type, practice: 'stories', source: { file, start_line: 1, end_line: 1 }, path, file_named_by_tools: file } as NodeData;
  return render(<>{new NodeGraphViews().registered(STORIES_NODE_KINDS, StoriesNodeViewGenerated).ofType(type)!.whole(practiceServer(tools, file, path, posted, sent), node)}</>);
}

const SCENARIOS = 'story_tests/sell-books/fill-cart/add-book-to-cart/add_book_to_cart_story.test.md';

describe("The Node Editor showing each story kind's node", () => {
  afterEach(cleanup);

  describe.each([
    ['Epic', 'epic', MAP, 'sell-books'],
    ['Scenario', 'scenario', SCENARIOS, 'sell-books/fill-cart/add-book-to-cart/add-one-book'],
    ['Increment', 'increment', MAP, 'first-sale'],
  ])('a %s whose description is changed and saved', (type, tools, file, path) => {
    it('should save it through its edit-description tool and show the node read again', async () => {
      const posted: string[] = [];
      kindEditor(type, tools, file, path, posted);
      await screen.findByDisplayValue('As it was written');
      fireEvent.change(fieldValue('Description text').querySelector('input')!, { target: { value: 'As it reads now' } });
      fireEvent.click(fieldValue('Description text').querySelector('button')!);
      await expect.poll(() => posted).toEqual(['show', 'edit-description', 'show']);
    });
  });

  describe.each([
    ['Given', 'step', 'Edit keyword', 'Keyword', 'And', 'sell-books/fill-cart/add-book-to-cart/add-one-book/step-1', 'edit-keyword'],
    ['Example', 'example', 'Edit field', 'Field', 'name', 'sell-books/fill-cart/add-book-to-cart/add-one-book/example-1', 'edit-field'],
  ])('a %s whose form is run', (type, tools, label, input, typed, path, tool) => {
    it(`should run ${tool} and show the node read again`, async () => {
      const posted: string[] = [];
      kindEditor(type, tools, SCENARIOS, path, posted);
      const form = (await screen.findByRole('button', { name: label })).closest('form')!;
      for (const argument of form.querySelectorAll('label')) fireEvent.change(argument.querySelector('input')!, { target: { value: argument.textContent!.startsWith(input) ? typed : 'Shopper' } });
      fireEvent.submit(form);
      await expect.poll(() => posted).toEqual(['show', tool, 'show']);
    });
  });

  // Card 13c17fe549d7, from the review of 3671468d4620: a background's givens are Needed, so its add takes them.
  describe('a story whose New background form is run', () => {
    const backgroundForm = async () => (await screen.findByRole('button', { name: 'New background' })).closest('form')!;
    const argument = (form: HTMLElement, label: string) => [...form.querySelectorAll('label')].find(each => each.textContent!.startsWith(label))!;

    it('should show the givens as required', async () => {
      kindEditor('Story', 'story', MAP, STORY, []);
      expect(argument(await backgroundForm(), 'Givens').textContent).toBe('Givens *');
    });

    it('should send the name and each given, one a line', async () => {
      const posted: string[] = [];
      const sent: Record<string, unknown>[] = [];
      kindEditor('Story', 'story', MAP, STORY, posted, sent);
      const form = await backgroundForm();
      fireEvent.change(argument(form, 'Name').querySelector('input')!, { target: { value: 'A cart' } });
      fireEvent.change(argument(form, 'Givens').querySelector('textarea')!, { target: { value: 'a cart\nholding one book' } });
      fireEvent.submit(form);
      await expect.poll(() => posted).toEqual(['show', 'new-background', 'show']);
      expect(sent[1]).toMatchObject({ name: 'A cart', givens: ['a cart', 'holding one book'] });
    });
  });
});

describe('The Node Editor showing a story whose read fails', () => {
  afterEach(cleanup);

  it('should say the story could not be read, with the reason the server gave', async () => {
    const failing: CddApi = { post: async () => Promise.reject(new Error('the cdd server is not running')) };
    render(<>{new NodeGraphViews().registered(STORIES_NODE_KINDS, StoriesNodeViewGenerated).ofType('Story')!.whole(failing, NODE)}</>);
    expect((await screen.findByRole('alert')).textContent).toBe('Could not read the story: the cdd server is not running');
  });

  // Card 13c17fe549d7: after a cdd server restart the read failed and stayed failed until the node was picked again.
  it('should read the story again when the person tries again, and show it', async () => {
    let restarting = true;
    const answering = bookshop([]);
    const restarted: CddApi = { post: async <Result,>(path: string, body: Record<string, unknown>) => (restarting ? Promise.reject(new Error('the cdd server is restarting')) : answering.post<Result>(path, body)) };
    render(<>{new NodeGraphViews().registered(STORIES_NODE_KINDS, StoriesNodeViewGenerated).ofType('Story')!.whole(restarted, NODE)}</>);
    await screen.findByRole('alert');
    restarting = false;
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(((await screen.findByDisplayValue('Customer')) as HTMLInputElement).value).toBe('Customer');
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('should leave the story shown as the later read answered it when an earlier read fails late', async () => {
    let failEarlier: (reason: Error) => void = () => undefined;
    const earlier: CddApi = { post: <Result,>() => new Promise<Result>((_, reject) => (failEarlier = reject)) };
    const views = new NodeGraphViews().registered(STORIES_NODE_KINDS, StoriesNodeViewGenerated).ofType('Story')!;
    const { rerender } = render(<>{views.whole(earlier, NODE)}</>);
    rerender(<>{views.whole(bookshop([]), NODE)}</>);
    await screen.findByDisplayValue('Customer');
    failEarlier(new Error('the cdd server is restarting'));
    await new Promise(resolve => setTimeout(resolve, 0));
    expect(screen.queryByRole('alert')).toBeNull();
    expect((screen.getByDisplayValue('Customer') as HTMLInputElement).value).toBe('Customer');
  });
});
