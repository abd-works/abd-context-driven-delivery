import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import type { NodeData } from '../../../harness/graph/web/generated/graph';
import type { NodeEditing } from '@cdd/harness/graph/node-edits';
import { NodeGraphViews } from '@cdd/harness/graph/node-graph-views';
import { NodePlaces } from '@cdd/harness/graph/drawn-edits';
import { STORIES_IN_THE_KNOWLEDGE_GRAPH } from '@practices/stories/web/knowledge_graph';
import { NodeEditorView } from './node-editor-view';

const MAP = '.context/story-map.md';
const SLICE = '.context/thin-slice.md';

// The Stories practice's own node views, as the page registers them, over an API that keeps each call.
function editingThatKeeps(posted: { path: string; body: Record<string, unknown> }[]): NodeEditing {
  return { views: new NodeGraphViews().registered(STORIES_IN_THE_KNOWLEDGE_GRAPH), api: { post: async (path, body) => { posted.push({ path, body }); return null; } }, sending: { sent: async (_drawing, send) => send(), places: new NodePlaces() }, failed: () => undefined };
}

// An increment as the graph answers it: written in the thin slice, and named by its tools by the story map's file.
function incrementOf(path: string): NodeData {
  return { node_id: path, name: path, type: 'Increment', type_label: 'Increment', removal_question: `Delete the increment "${path}"? Are you sure?`, practice: 'stories', source: { file: SLICE, start_line: 3, end_line: 9 }, path, file_named_by_tools: MAP } as NodeData;
}

afterEach(cleanup);

describe('The Node Editor', () => {
  // Card 8b9213ee7496: an increment's tools were sent the thin slice it is written in, which they refuse. Its whole view
  // reads the increment (increment.show) before drawing its values, by the story map's file too.
  describe('showing an increment, which the thin slice holds and its tools find by the story map', () => {
    it("should rename it by the story map's file", async () => {
      const posted: { path: string; body: Record<string, unknown> }[] = [];
      render(<NodeEditorView node={incrementOf('first-sale')} editing={editingThatKeeps(posted)} />);
      fireEvent.change(screen.getByLabelText('Rename'), { target: { value: 'First Gift' } });
      fireEvent.keyDown(screen.getByLabelText('Rename'), { key: 'Enter' });
      await new Promise((settled) => setTimeout(settled, 0));
      expect(posted).toEqual([
        { path: `/increment/${encodeURIComponent(MAP)}/first-sale/show`, body: {} },
        { path: '/graph/batch', body: { edits: [{ tool: 'increment.rename', arguments: { file: MAP, read_path: 'first-sale', name: 'First Gift' } }] } },
      ]);
    });
  });
});
