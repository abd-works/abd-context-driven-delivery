// The scenarios files a page opens (scenarios-files.ts, the Stories sub-type's part over the base's RootsReadBeside): an
// opened story read as each of its scenarios files holds it, through a map of that file's own. The board's server is the
// only seam, faked as it answers (story-map-spec-support.ts); the page's own drawing of an opened story, and its reads
// again for the edits the graph's following tells of, are driven through the page in
// panel/apps/story_ui/story-map/story-map-client.spec.tsx.
import { createElement, type ReactNode } from 'react'
import { renderHook, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import { StoryMapClient } from '@practices/stories/web/story-map-client'
import { scenariosFilesOpened, ScenariosFilesContext, storyOnEveryMap, useStoryInScenariosFiles, type ScenariosFilesOpened } from '@practices/stories/web/scenarios-files'
import { AnsweringApi, CHECKOUT_FLOW, FILE, OPEN_STORY_UI, batchAnswered, enteredRename, json, rowsOf, storyNamed } from './story-map-spec-support'

const SCENARIOS_FILE = 'story_tests/move-work-forward-from-chat-bar/open_story_ui_side_panel_from_chat_bar_story.test.md'
const openStory = (map: StoryMapData): StoryData => map.epics[0]!.epics[0]!.stories.find(each => each.read_path === OPEN_STORY_UI)!
const OPENED: StoryData = { ...openStory(CHECKOUT_FLOW), scenarios_files: [SCENARIOS_FILE] }

// A page's scenarios files read through a server that answers each file's show with map, and lent to the views under it.
const storyIn = (map: StoryMapData, story = OPENED, scenariosShown = true) => {
  const asked: string[] = []
  const opened = scenariosFilesOpened(new StoryMapClient(new AnsweringApi(async (path: string) => {
    asked.push(path)
    return json({ ...map, file: SCENARIOS_FILE })
  })))
  const wrapper = ({ children }: { children: ReactNode }) => createElement(ScenariosFilesContext.Provider, { value: opened }, children)
  return { asked, ...renderHook(() => useStoryInScenariosFiles(story, scenariosShown), { wrapper }) }
}

describe('the maps an opened story\'s scenarios are drawn and added through', () => {
  const onMap = new StoryMapClient(new AnsweringApi(async () => json(CHECKOUT_FLOW)), CHECKOUT_FLOW)
  const inFile = { map: new StoryMapClient(new AnsweringApi(async () => json(CHECKOUT_FLOW)), { ...CHECKOUT_FLOW, file: SCENARIOS_FILE }), story: OPENED }

  it('should draw the scenarios the story map writes, then those each scenarios file holds', () => {
    expect(storyOnEveryMap(onMap, OPENED, [inFile]).holders.map(({ map }) => map.file)).toEqual([FILE, SCENARIOS_FILE])
  })

  it('should add a new scenario to the first scenarios file', () => {
    expect(storyOnEveryMap(onMap, OPENED, [inFile]).addedTo.map.file).toBe(SCENARIOS_FILE)
  })

  it('should add a new scenario through the story map\'s own story when the story has no scenarios file', () => {
    expect(storyOnEveryMap(onMap, OPENED, []).addedTo.map.file).toBe(FILE)
  })
})

describe('an opened story read as each of its scenarios files holds it', () => {
  it('should show the story as its scenarios file holds it, through that file\'s own map', async () => {
    const { result } = storyIn(CHECKOUT_FLOW)
    await waitFor(() => expect(result.current.map(({ map, story }) => [map.file, story.read_path])).toEqual([[SCENARIOS_FILE, OPEN_STORY_UI]]))
  })

  it('should read each scenarios file once as the story opens', async () => {
    const { asked, result } = storyIn(CHECKOUT_FLOW)
    await waitFor(() => expect(result.current).toHaveLength(1))
    expect(asked).toEqual([`/api/story-map/${encodeURIComponent(SCENARIOS_FILE)}/show`])
  })

  it('should show nothing of a scenarios file that holds no story at the story\'s path', async () => {
    const { asked, result } = storyIn({ ...CHECKOUT_FLOW, epics: [] })
    await waitFor(() => expect(asked).toHaveLength(1))
    expect(result.current).toEqual([])
  })

  // From the judge of card 1fdf43015170's later commits (C): a framed page that hides scenarios read them all the same.
  it('should read no scenarios file while the scenarios are not shown', async () => {
    const { asked } = storyIn(CHECKOUT_FLOW, OPENED, false)
    await new Promise(resolve => setTimeout(resolve, 10))
    expect(asked).toEqual([])
  })

  it('should read nothing for a story with no scenarios file of its own', async () => {
    const { asked } = storyIn(CHECKOUT_FLOW, openStory(CHECKOUT_FLOW))
    await new Promise(resolve => setTimeout(resolve, 10))
    expect(asked).toEqual([])
  })
})

// From the review of 379d22e2346a: an opened scenarios file's read, begun before a rename and answered after it, was
// drawn over the rename.
describe('a story map read and edited at once, in a scenarios file the page opened', () => {
  const RENAMED = 'Trace Story Across Artifacts'

  it("should keep a rename drawn when an opened scenarios file's read, begun before it, answers after it", async () => {
    let reads = 0
    let answerRead: () => void = () => {}
    const readAnswered = new Promise<void>(resolve => { answerRead = resolve })
    const opened: ScenariosFilesOpened = scenariosFilesOpened(new StoryMapClient(new AnsweringApi(async (path: string) => {
      if (!path.endsWith('/show')) return json(batchAnswered([]))
      return ++reads === 1 ? json(CHECKOUT_FLOW) : readAnswered.then(() => json(CHECKOUT_FLOW))
    })))
    const client = (await opened.read(FILE))!
    const read = opened.read(FILE)
    await enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    answerRead()
    await read
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toContain(RENAMED)
  })
})
