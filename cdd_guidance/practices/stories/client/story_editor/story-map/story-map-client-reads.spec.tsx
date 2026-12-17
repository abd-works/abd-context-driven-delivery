/**
 * Edit Story Map In Practice Explorer, 'An edit on the story map stays shown and is let go after a read of the map fails'
 * (card d43554867841, from the review of card 60dfd59f4774): the page reads the map every two seconds, and a read that
 * fails, or answers after a newer one and is dropped, never lands. The Knowledge Graph kept each edit answered after such a
 * read started for good; the Story UI holds it no longer, since an edit's answer is a read of the map of its own, which
 * lands before the edit is marked answered and lets go every read older than it. A plain spec beside the client, since
 * the Story UI's vitest does not read story_tests yet.
 *
 * Story: Edit Story Map In Practice Explorer (.context/story-map.md, Edit Nodes In Practice Windows).
 */
import { describe, expect, it } from 'vitest'

import type { StoryMapData } from '@cdd/practices/stories/model/story-map'

import { StoryMapApi } from './story-map-api'
import { StoryMapClient } from './story-map-client'
import type { StoryNodeOnPage } from './story-map-nodes'

const FILE = '.context/story-map.md'
const node = (path: string, name: string, type: string) => ({ node_id: `stories:${type}:${FILE}:${name}`, name, type, type_label: type, path, read_path: path, source: null, practice: 'stories', file: FILE, file_named_by_tools: FILE, description_text: '' })
const story = (path: string, name: string) => ({ ...node(path, name, 'Story'), story_type: 'user', actor: '', scenarios: [], acceptance_tests: [], scenarios_files: [] })

// The story card Add Book To Cart under the epic Sell Books, as the story map tools send it.
const SELL_BOOKS: StoryMapData = {
  ...node('', 'StoryMap', 'StoryMap'),
  refusal: '',
  text_left: '', scenarios_left: '', code_taken: '', code_left: '', givens_not_run: '', text_taken: '',
  scope: [],
  increments: [],
  formats: { session_file: '.sessions/sell-books/session.json', practice_name: 'stories', name: 'story_map', offered_formats: ['markdown'], chosen_formats: ['markdown'] },
  format_states: [{ format: 'markdown', active: true, behind: 0, failure: '' }],
  epics: [{ ...node('sell-books', 'Sell Books', 'Epic'), epics: [], stories: [story('sell-books/add-book-to-cart', 'Add Book To Cart')] }],
}
const RENAMED = 'Add A Book To The Cart'
const renamedIn = (map: StoryMapData): StoryMapData => JSON.parse(JSON.stringify(map).replace('"Add Book To Cart"', `"${RENAMED}"`))
const json = (answer: unknown) => new Response(JSON.stringify(answer), { status: 200, headers: { 'content-type': 'application/json' } })

// The page's map, whose server answers each read with SELL_BOOKS and the rename once the spec lets it.
function mapSavingUntilAnswered() {
  let answerRename: () => void = () => {}
  const renameAnswered = new Promise<void>(resolve => { answerRename = resolve })
  const api = new StoryMapApi(() => {}, async (path: string) => (path.endsWith('/show') ? json(SELL_BOOKS) : renameAnswered.then(() => json(renamedIn(SELL_BOOKS)))))
  return { client: new StoryMapClient(api, SELL_BOOKS), api, answerRename }
}

const cardNames = (client: StoryMapClient) => client.epicsOnPage[0]!.lanes.flatMap(lane => lane.stories).map(each => each.name)
const renamedCard = (client: StoryMapClient) => {
  const card = client.epicsOnPage[0]!.lanes.flatMap(lane => lane.stories).find(each => each.name === 'Add Book To Cart')! as StoryNodeOnPage
  return card.sentAsEntered({ operation: 'rename', values: { name: RENAMED } }, () => card.saved(tools => tools.rename(RENAMED)))
}
// How many edits the page's shared sending draws over what its reads show: those unanswered, and those answered that a
// read still out started before.
const editsHeld = (client: StoryMapClient) => client['drawn']?.editsDrawn ?? 0

describe('An edit on the story map stays shown and is let go after a read of the map fails', () => {
  it('should show the new name on the card while the rename saves', () => {
    const { client } = mapSavingUntilAnswered()
    client.readStarting()
    void renamedCard(client)
    expect(cardNames(client)).toEqual([RENAMED])
  })

  it('should hold the rename no longer once it answers, though the read begun before it failed', async () => {
    const { client, answerRename } = mapSavingUntilAnswered()
    client.readStarting()
    const renamed = renamedCard(client)
    answerRename()
    await renamed
    expect(editsHeld(client)).toBe(0)
  })

  it('should hold the rename no longer once a read begun before it answers after it and is dropped', async () => {
    const { client, api, answerRename } = mapSavingUntilAnswered()
    const started = client.readStarting()
    const read = new StoryMapClient(api, null, FILE).show()
    const renamed = renamedCard(client)
    answerRename()
    await renamed
    client.takeOn((await read)!, started)
    expect([editsHeld(client), cardNames(client)]).toEqual([0, [RENAMED]])
  })
})
