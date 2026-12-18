// The Story Map client, the Stories sub-type a page draws its map through (story-map-client.ts): the map it holds from
// what the story map tools send, each edit drawn on it at once while it saves through graph.batch and kept or taken back
// by the graph's answer, and a read of the map met by edits under way. The board's server is the only seam, faked as it
// answers (story-map-spec-support.ts); the story map tools themselves are specified against a real cdd server in
// cdd_guidance/practices/stories/model/story_map_edits_spec.py, and what the page draws from the client beside the page
// (panel/apps/story_ui/story-map/story-map-client.spec.tsx).
// Stories: Refactor Story UI App To Web Domain Access; Open Story UI On Ticket Scope.
import { describe, expect, it } from 'vitest'

import { referenceOf } from '@cdd/harness/graph/node-view'
import type { MadeInTreeData } from '@cdd/harness/graph/graph'
import type { BatchEdit } from '@cdd/cdd-shared'
import { StepEdits, type StepData } from '@practices/stories/web/generated/model/step'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import { StoryMapClientGenerated, type StoryMapData } from '@practices/stories/web/generated/model/story-map'
import { delivers, epicsShown } from '@practices/stories/web/stories-on-the-map'
import { StoryMapClient } from '@practices/stories/web/story-map-client'
import { exampleColumns, lanes } from '@practices/stories/web/story_ui'
import {
  AnsweringApi, json, FILE, node, SUB_EPIC, story, OPEN_STORY_UI, TRACE_STORY, INCREMENT, TRACE_SCOPE, CHECKOUT_FLOW, EXAMPLE, STEP, step,
  WITH_EXAMPLES, type Posted, mapOf, rowsOf, storyNamed, epicsOf, incrementsOf, incrementOfStory, enteredRename, enteredDescription,
  enteredRemove, newStory, newSubEpic, newScenario, newStepOf, serverAnswering, savingUntilAnswered, madeInTree, batchAnswered,
  graphAnswering, editsSent,
} from './story-map-spec-support'

describe('the story map the Story UI draws', () => {
  it('should draw each sub-epic under its epic', () => {
    expect(rowsOf(mapOf(CHECKOUT_FLOW)).map(sub => sub.name)).toEqual(['Integrate Practice Content Editor Apps In Chat Bar'])
  })

  it('should draw each story under its sub-epic, named by the path its tools take', () => {
    expect(rowsOf(mapOf(CHECKOUT_FLOW))[0]!.stories.map(referenceOf)).toEqual([{ file: FILE, read_path: OPEN_STORY_UI }, { file: FILE, read_path: TRACE_STORY }])
  })

  it('should draw an epic nested under a sub-epic in a lane of its own, with its own stories', () => {
    const nested = { ...node('ep-nested1', 'Trace Artifacts', 'Epic'), epics: [], stories: [story('st-deep01', 'Follow A Link')] }
    const deep: StoryMapData = { ...CHECKOUT_FLOW, epics: [{ ...CHECKOUT_FLOW.epics[0]!, epics: [{ ...CHECKOUT_FLOW.epics[0]!.epics[0]!, epics: [nested] }] }] }
    expect(rowsOf(mapOf(deep)).map(lane => [lane.name, lane.stories.map(each => each.name)])).toEqual([
      ['Integrate Practice Content Editor Apps In Chat Bar', ['Open Story UI Side Panel From Chat Bar', 'Trace Story Through Artifacts']],
      ['Trace Artifacts', ['Follow A Link']],
    ])
  })

  it("should draw an epic's own stories in the epic's own lane", () => {
    const own: StoryMapData = { ...CHECKOUT_FLOW, epics: [{ ...CHECKOUT_FLOW.epics[0]!, stories: [story('st-own0001', 'Open Board')] }] }
    expect(rowsOf(mapOf(own))[0]!.read_path).toBe('ep-epic01')
  })

  it('should draw the And steps chained onto a step under that step', () => {
    const scenario = rowsOf(mapOf(WITH_EXAMPLES))[0]!.stories[0]!.scenarios[0]!
    expect(scenario.steps.map(each => [each.text, each.ands.map(chained => chained.text)])).toEqual([['the chat bar is open', ['the editor is installed']]])
  })
})

// The person's decisions of 2026-11-12: the story model's descriptions, increments and examples, and the ticket's scope.
describe('the story model the Story UI draws', () => {
  it("should draw each node's description as the story map says it", () => {
    expect(rowsOf(mapOf(CHECKOUT_FLOW))[0]!.description_text).toBe('Requested (2026-11-06): the chat bar opens the editor apps.')
  })

  it('should draw the increments the story model holds, each knowing the stories it delivers', () => {
    const client = mapOf(CHECKOUT_FLOW)
    const [increment] = incrementsOf(client)
    expect([increment!.name, rowsOf(client)[0]!.stories.filter(story => delivers(increment!, story)).map(story => story.read_path)]).toEqual(['Integrate Practice Content Editor Apps', [OPEN_STORY_UI]])
  })

  it('should give each story the increment that delivers it', () => {
    const client = mapOf(CHECKOUT_FLOW)
    expect([incrementOfStory(client, storyNamed(client, 'Open Story UI Side Panel From Chat Bar'))?.read_path, incrementOfStory(client, storyNamed(client, 'Trace Story Through Artifacts'))]).toEqual([INCREMENT, undefined])
  })

  it("should draw a scenario's examples as the story model's one table, each row by the path its tools take", () => {
    const scenario = rowsOf(mapOf(WITH_EXAMPLES))[0]!.stories[0]!.scenarios[0]!
    expect([exampleColumns(scenario), scenario.examples.map(example => [example.read_path, example.row])]).toEqual([['example', 'status'], [[EXAMPLE, { example: 'Story UI editor', status: 'running' }]]])
  })

  it("should draw only the stories the ticket's session names, scoped", () => {
    const scoped = epicsShown(mapOf({ ...CHECKOUT_FLOW, scope: TRACE_SCOPE }).shown, true)
    expect(scoped.flatMap(epic => lanes(epic).flatMap(sub => sub.stories.map(each => each.name)))).toEqual(['Trace Story Through Artifacts'])
  })

  it('should keep editing a scoped sub-epic through the sub-epic itself', () => {
    const scoped = epicsShown(mapOf({ ...CHECKOUT_FLOW, scope: TRACE_SCOPE }).shown, true)
    expect(lanes(scoped[0]!)[0]!.read_path).toBe(SUB_EPIC)
  })

  it('should draw no epic the scope does not name, though it holds a story the scope names', () => {
    expect(epicsShown(mapOf({ ...CHECKOUT_FLOW, scope: [{ file: FILE, read_path: TRACE_STORY }] }).shown, true)).toEqual([])
  })

  it('should draw the whole map when the session names no story', () => {
    expect(lanes(epicsShown(mapOf(CHECKOUT_FLOW).shown, true)[0]!)[0]!.stories.length).toBe(2)
  })
})

describe('the saying of an edit in the Story UI', () => {
  const RENAMED = 'Trace Story Across Artifacts'

  it('should say nothing before the first edit', () => {
    expect(mapOf(CHECKOUT_FLOW).saving).toEqual({ state: 'idle' })
  })

  it('should say Saving while a rename saves', () => {
    const server = savingUntilAnswered(batchAnswered([]))
    const client = new StoryMapClient(new AnsweringApi(server.send), CHECKOUT_FLOW)
    void enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    expect(client.saving).toEqual({ state: 'saving' })
  })

  it('should say Saved once the rename answers', async () => {
    const server = savingUntilAnswered(batchAnswered([]))
    const client = new StoryMapClient(new AnsweringApi(server.send), CHECKOUT_FLOW)
    const renamed = enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    server.answerNow()
    await renamed
    expect(client.saving).toEqual({ state: 'saved' })
  })

  it('should tell the views holding the map that the rename was saved', async () => {
    const server = savingUntilAnswered(batchAnswered([]))
    const client = new StoryMapClient(new AnsweringApi(server.send), CHECKOUT_FLOW)
    const said: string[] = []
    client.onChanged(() => said.push(client.saving.state))
    const renamed = enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    server.answerNow()
    await renamed
    expect(said.at(-1)).toBe('saved')
  })

  it('should take a refused rename back', async () => {
    const server = savingUntilAnswered(null)
    const client = new StoryMapClient(new AnsweringApi(server.send), CHECKOUT_FLOW)
    const renamed = enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    server.answerNow()
    await renamed
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toEqual(['Open Story UI Side Panel From Chat Bar', 'Trace Story Through Artifacts'])
  })

  it('should say why a refused rename was not saved', async () => {
    const server = savingUntilAnswered(null)
    const client = new StoryMapClient(new AnsweringApi(server.send), CHECKOUT_FLOW)
    const renamed = enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    server.answerNow()
    await renamed
    expect(client.saving).toEqual({ state: 'failed', reason: 'The server answered 500 to /graph/batch.' })
  })

  it('should show an added epic once after its add answers', async () => {
    const client = new StoryMapClient(new AnsweringApi(serverAnswering({ '/graph/batch': graphAnswering({ 'story-map.new_epic': madeInTree('ep-epic02', 'Trace Work', 'Epic') }) })), CHECKOUT_FLOW)
    await client.addEpic('Trace Work')
    expect(epicsOf(client).map(each => each.name)).toEqual(['Move Work Forward From Chat Bar', 'Trace Work'])
  })

  it('should say Saving while a new step saves, which draws nothing before its answer', () => {
    const server = savingUntilAnswered(WITH_EXAMPLES)
    const client = new StoryMapClient(new AnsweringApi(server.send), WITH_EXAMPLES)
    void newStepOf(client, rowsOf(client)[0]!.stories[0]!.scenarios[0]!, 'Given', 'the editor shows')
    expect(client.saving).toEqual({ state: 'saving' })
  })

  it('should say Saving while a format is turned off', () => {
    const server = savingUntilAnswered(CHECKOUT_FLOW.formats)
    const client = new StoryMapClient(new AnsweringApi(server.send), CHECKOUT_FLOW)
    void client.chooseFormat('drawio', false)
    expect(client.saving).toEqual({ state: 'saving' })
  })
})

// From the review of e2baba0d1aa1: the map read every two seconds was numbered when it answered, so a read begun before
// an edit and answered after it drew the map without the edit for up to two seconds; and an added node was drawn again
// on the map its add answered, which holds it, so it showed twice until the add's drawing was taken off.
describe('a story map read and edited at once', () => {
  const RENAMED = 'Trace Story Across Artifacts'
  const epicNames = (client: StoryMapClient) => epicsOf(client).map(each => each.name)

  it('should keep a rename drawn when a read begun before it answers after it', async () => {
    let answerRead: () => void = () => {}
    const readAnswered = new Promise<void>(resolve => { answerRead = resolve })
    const api = new AnsweringApi(async (path: string) => (path.endsWith('/show') ? readAnswered.then(() => json(CHECKOUT_FLOW)) : json(batchAnswered([]))))
    const client = new StoryMapClient(api, CHECKOUT_FLOW)
    const started = client.readStarting()
    const read = new StoryMapClient(api, null, FILE).show()
    await enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    answerRead()
    client.takeOn((await read)!, started)
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toContain(RENAMED)
  })

  // From the review of 379d22e2346a: the map's own read, as Retry asks it (StoryMapClient.show) and as an opened
  // scenarios file reads its map, was numbered when it answered, so one begun before a rename and answered after it was
  // drawn over the rename.
  const readHeldUntil = () => {
    let answerRead: () => void = () => {}
    const readAnswered = new Promise<void>(resolve => { answerRead = resolve })
    const api = new AnsweringApi(async (path: string) => (path.endsWith('/show') ? readAnswered.then(() => json(CHECKOUT_FLOW)) : json(batchAnswered([]))))
    return { api, answerRead }
  }

  it("should keep a rename drawn when the map's own read, begun before it, answers after it", async () => {
    const { api, answerRead } = readHeldUntil()
    const client = new StoryMapClient(api, CHECKOUT_FLOW)
    const read = client.show()
    await enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    answerRead()
    await read
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toContain(RENAMED)
  })


  it('should draw a read begun after the edit answered', async () => {
    const api = new AnsweringApi(async (path: string) => json(path.endsWith('/show') ? CHECKOUT_FLOW : batchAnswered([])))
    const client = new StoryMapClient(api, CHECKOUT_FLOW)
    await enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), RENAMED)
    const started = client.readStarting()
    client.takeOn((await new StoryMapClient(api, null, FILE).show())!, started)
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toContain('Trace Story Through Artifacts')
  })

  it('should never show an added epic twice while its add answers', async () => {
    const client = new StoryMapClient(new AnsweringApi(serverAnswering({ '/graph/batch': graphAnswering({ 'story-map.new_epic': madeInTree('ep-epic02', 'Trace Work', 'Epic') }) })), CHECKOUT_FLOW)
    const shown: number[] = []
    client.onChanged(() => shown.push(epicNames(client).filter(name => name === 'Trace Work').length))
    await client.addEpic('Trace Work')
    expect(Math.max(...shown)).toBe(1)
  })

  it('should keep an epic added before another in its place while its move saves', async () => {
    const client = new StoryMapClient(new AnsweringApi(serverAnswering({ '/graph/batch': graphAnswering({ 'story-map.new_epic': madeInTree('ep-epic02', 'Trace Work', 'Epic') }) })), CHECKOUT_FLOW)
    const orders = new Set<string>()
    client.onChanged(() => orders.add(epicNames(client).join(' | ')))
    await client.addEpic('Trace Work', epicsOf(client)[0])
    expect([...orders]).toEqual(['Trace Work | Move Work Forward From Chat Bar'])
  })
})

// Save Story Map Edit Through Domain, the outline 'A node added in the Story UI editor shows once, where it was added'
// (card 401e539ea0f7, from the review of 9a91d2ce9b18): an add draws only where it placed its node once its save
// answers a map holding it (placedOnly), for every kind the page adds, not only an epic.
describe('A node added in the Story UI editor shows once, where it was added', () => {
  const ADDED = 'st-new0001'
  const [OPEN, TRACE] = CHECKOUT_FLOW.epics[0]!.epics[0]!.stories as [StoryMapData['epics'][number]['stories'][number], StoryMapData['epics'][number]['stories'][number]]
  const NEW_STORY = story(ADDED, 'Open Graph Side Panel From Board')
  // Every drawing the views were told of while the add saved and once it answered, as the counts of the node named.
  const drawnWhileAdding = async (client: StoryMapClient, named: () => string[], add: () => Promise<unknown>) => {
    const shown: number[] = []
    client.onChanged(() => shown.push(named().length))
    await add()
    return shown
  }
  const sentAnswering = (made: Record<string, MadeInTreeData>, map: StoryMapData) => new StoryMapClient(new AnsweringApi(serverAnswering({ '/graph/batch': graphAnswering(made) })), map)

  it('should never show a story added before another in an increment twice, and show it once before that story, in the increment', async () => {
    const client = sentAnswering({ 'epic.new_story': madeInTree(ADDED, NEW_STORY.name, 'Story') }, CHECKOUT_FLOW)
    const row = () => rowsOf(client)[0]!
    const shown = await drawnWhileAdding(client, () => row().stories.filter(each => each.name === NEW_STORY.name).map(each => each.read_path), () => newStory(client, row(), NEW_STORY.name, row().stories[1], incrementsOf(client)[0]))
    expect([Math.max(...shown), row().stories.map(each => each.name), incrementOfStory(client, storyNamed(client, NEW_STORY.name))?.read_path]).toEqual([1, [OPEN.name, NEW_STORY.name, TRACE.name], INCREMENT])
  })

  it('should keep a story added before another in an increment in its place and its increment while its move and its giving save', async () => {
    const client = sentAnswering({ 'epic.new_story': madeInTree(ADDED, NEW_STORY.name, 'Story') }, CHECKOUT_FLOW)
    const row = () => rowsOf(client)[0]!
    const places = new Set<string>()
    client.onChanged(() => places.add(`${row().stories.map(each => each.name).join(' | ')} @ ${incrementOfStory(client, storyNamed(client, NEW_STORY.name))?.read_path ?? 'none'}`))
    await newStory(client, row(), NEW_STORY.name, row().stories[1], incrementsOf(client)[0])
    expect([...places]).toEqual([`${OPEN.name} | ${NEW_STORY.name} | ${TRACE.name} @ ${INCREMENT}`])
  })

  it('should never show a scenario added twice, and show it once last under its story', async () => {
    const client = sentAnswering({ 'story.new_scenario': madeInTree('sc-new0001', 'A press opens the board', 'Scenario') }, WITH_EXAMPLES)
    const scenarios = () => rowsOf(client)[0]!.stories[0]!.scenarios.map(each => each.name)
    const shown = await drawnWhileAdding(client, () => scenarios().filter(name => name === 'A press opens the board'), () => newScenario(client, rowsOf(client)[0]!.stories[0]!, 'A press opens the board'))
    expect([Math.max(...shown), scenarios()]).toEqual([1, ['A press opens the editor', 'A press opens the board']])
  })

  it('should never show a step added twice, and show it once last under its scenario', async () => {
    const client = sentAnswering({ 'scenario.new_step': madeInTree('st-new0002', 'the board is open', 'Step') }, WITH_EXAMPLES)
    const steps = () => rowsOf(client)[0]!.stories[0]!.scenarios[0]!.steps.map(each => each.name)
    const shown = await drawnWhileAdding(client, () => steps().filter(name => name === 'the board is open'), () => newStepOf(client, rowsOf(client)[0]!.stories[0]!.scenarios[0]!, 'Given', 'the board is open'))
    expect([Math.max(...shown), steps()]).toEqual([1, ['the chat bar is open', 'the board is open']])
  })

  it('should never show an increment added twice, and show it once last among the increments', async () => {
    const client = sentAnswering({ 'story-map.new_increment': madeInTree('in-new0001', 'Trace Work Across Apps', 'Increment') }, CHECKOUT_FLOW)
    const increments = () => incrementsOf(client).map(each => each.name)
    const shown = await drawnWhileAdding(client, () => increments().filter(name => name === 'Trace Work Across Apps'), () => client.addIncrement('Trace Work Across Apps'))
    expect([Math.max(...shown), increments()]).toEqual([1, ['Integrate Practice Content Editor Apps', 'Trace Work Across Apps']])
  })
})

// Card 1fdf43015170, fault 3: Python decides where a new step goes and the keyword it takes (Scenario.new_step chains an
// And or But, and a step of the last step's type, under the last step), so the page draws the step its add made from
// that step's own read (the base's addedAs), under the parent its path names, never from a guess of its own.
describe('a new step, drawn where Python puts it with the keyword Python gives it', () => {
  const THEN = 'st-then001'
  const withSteps = (steps: StepData[]): StoryMapData => {
    const sub = WITH_EXAMPLES.epics[0]!.epics[0]!
    const opened = sub.stories[0]!
    return { ...WITH_EXAMPLES, epics: [{ ...WITH_EXAMPLES.epics[0]!, epics: [{ ...sub, stories: [{ ...opened, scenarios: [{ ...opened.scenarios[0]!, steps }] }] }] }] }
  }
  const GIVEN_THEN = withSteps([step(STEP, 'Given', 'the chat bar is open'), step(THEN, 'Then', 'the editor opens')])
  const scenarioOf = (client: StoryMapClient) => rowsOf(client)[0]!.stories[0]!.scenarios[0]!
  const drawn = (client: StoryMapClient) => scenarioOf(client).steps.map(each => [each.keyword, each.text, each.ands.map(and => [and.keyword, and.text, and.keywords_allowed])])
  const stepShow = (path: string) => `/step/${encodeURIComponent(FILE)}/${encodeURIComponent(path)}/show`
  // The board's server answering a new step's add with the node made at path, and that step's own read with read.
  const adding = (map: StoryMapData, path: string, read: StepData | null, posted: Posted[] = []) => {
    const answers: Record<string, unknown> = { '/graph/batch': graphAnswering({ 'scenario.new_step': madeInTree(path, read?.text ?? 'the editor shows', 'Then') }) }
    if (read) answers[stepShow(path)] = read
    return new StoryMapClient(new AnsweringApi(serverAnswering(answers, posted)), map)
  }

  it("should draw a new And added after a Then under the Then's ands, with the keyword And and And, But allowed, once its add answers", async () => {
    const client = adding(GIVEN_THEN, `${THEN}/st-and0002`, step(`${THEN}/st-and0002`, 'And', 'the editor shows'))
    await newStepOf(client, scenarioOf(client), 'And', 'the editor shows')
    expect(drawn(client)).toEqual([['Given', 'the chat bar is open', []], ['Then', 'the editor opens', [['And', 'the editor shows', ['And', 'But']]]]])
  })

  // Card cb64efdd777e item 4: a step's add is the scenario kind's child of the step's keyword, an And or But one too.
  it('should send a But through the add the scenario\'s kind declares for a But, new_step with step_type but', async () => {
    const posted: Posted[] = []
    const client = adding(GIVEN_THEN, `${THEN}/st-and0002`, null, posted)
    await newStepOf(client, scenarioOf(client), 'But', 'the editor shows')
    expect(editsSent(posted)).toEqual([['scenario.new_step', { file: FILE, read_path: scenarioOf(client).read_path, step_type: 'but', text: 'the editor shows' }]])
  })

  it('should draw a new Given added after a Given chained under it, as Python answers it', async () => {
    const client = adding(WITH_EXAMPLES, `${STEP}/st-and0002`, step(`${STEP}/st-and0002`, 'And', 'the board is open'))
    await newStepOf(client, scenarioOf(client), 'Given', 'the board is open')
    expect(drawn(client)).toEqual([['Given', 'the chat bar is open', [['And', 'the editor is installed', ['And', 'But']], ['And', 'the board is open', ['And', 'But']]]]])
  })

  it('should read only the step its add made once the add answers, never the map or its file', async () => {
    const posted: Posted[] = []
    const client = adding(GIVEN_THEN, `${THEN}/st-and0002`, step(`${THEN}/st-and0002`, 'And', 'the editor shows'), posted)
    await newStepOf(client, scenarioOf(client), 'And', 'the editor shows')
    expect(posted.map(each => each.path)).toEqual(['/api/graph/batch', `/api${stepShow(`${THEN}/st-and0002`)}`])
  })

  it('should draw a new step being added last in its scenario, its keyword written as Python writes it, until its add answers', () => {
    const client = new StoryMapClient(new AnsweringApi(savingUntilAnswered(null).send), GIVEN_THEN)
    void newStepOf(client, scenarioOf(client), 'And', 'the editor shows')
    expect(drawn(client).at(-1)).toEqual(['And', 'the editor shows', []])
  })

  it("should draw a new step under the parent its add's answer names, with the keyword picked and no keywords Python has not said, when its own read is refused", async () => {
    const client = adding(GIVEN_THEN, `${THEN}/st-and0002`, null)
    await newStepOf(client, scenarioOf(client), 'And', 'the editor shows')
    expect(drawn(client)).toEqual([['Given', 'the chat bar is open', []], ['Then', 'the editor opens', [['And', 'the editor shows', undefined]]]])
  })
})

// Card 379d22e2346a: the page's map holds the story map's generated client and composes it, never extends it
// (cdd_architecture adapter-is-generated); the client it holds is the map as last answered.
describe('the story map the page holds', () => {
  it('should hold the generated client of the story map rather than be one', () => {
    expect([mapOf(CHECKOUT_FLOW) instanceof StoryMapClientGenerated, mapOf(CHECKOUT_FLOW).client instanceof StoryMapClientGenerated]).toEqual([false, true])
  })

  it('should hold the map it was made with', () => {
    expect(mapOf(CHECKOUT_FLOW).client.toJSON()).toEqual(CHECKOUT_FLOW)
  })

  // graph.batch answers no map: what the person entered stays drawn on the map shown until a read answers the map that
  // holds it.
  it('should keep an edit drawn once graph.batch made it', async () => {
    const client = new StoryMapClient(new AnsweringApi(serverAnswering({ '/graph/batch': graphAnswering() })), CHECKOUT_FLOW)
    await enteredDescription(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Requested: one trace view.')
    expect(storyNamed(client, 'Trace Story Through Artifacts').description_text).toBe('Requested: one trace view.')
  })

  it('should show the map the next read answers once an edit was made', async () => {
    const sub = CHECKOUT_FLOW.epics[0]!.epics[0]!
    const traced = sub.stories.map(each => (each.read_path === TRACE_STORY ? { ...each, description_text: 'Requested: a trace view of its own.' } : each))
    const described: StoryMapData = { ...CHECKOUT_FLOW, epics: [{ ...CHECKOUT_FLOW.epics[0]!, epics: [{ ...sub, stories: traced }] }] }
    const client = new StoryMapClient(new AnsweringApi(serverAnswering({ '/graph/batch': graphAnswering(), '/show': described })), CHECKOUT_FLOW)
    await enteredDescription(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Requested: one trace view.')
    await client.show()
    expect(storyNamed(client, 'Trace Story Through Artifacts').description_text).toBe('Requested: a trace view of its own.')
  })

  it('should hold the map a read answered', async () => {
    const read: StoryMapData = { ...CHECKOUT_FLOW, description_text: 'Read again.' }
    const client = new StoryMapClient(new AnsweringApi(serverAnswering({ '/show': read })), CHECKOUT_FLOW)
    await client.show()
    expect(client.client.descriptionText).toBe('Read again.')
  })
})

// Card 359712e8a55f: Delete asks whether the person is sure, naming the node and what goes with it, and deletes only on
// yes; the node deleted leaves the page at once and comes back if its save fails.
// Every edit the person makes on the page, whatever node and whatever kind, shows the moment it is made, stays shown
// while the page reads the map again before the save answers, and is put back only when the save is refused.
describe('an edit on the page that is still saving', () => {
  const CLOSE_SUB_EPIC = 'ep-subep2'
  const CLOSE_STORY = 'st-close1'
  const TWO_SUB_EPICS: StoryMapData = {
    ...CHECKOUT_FLOW,
    epics: [{ ...CHECKOUT_FLOW.epics[0]!, epics: [...CHECKOUT_FLOW.epics[0]!.epics, { ...node(CLOSE_SUB_EPIC, 'Close Editor Apps In Chat Bar', 'Epic'), epics: [], stories: [story(CLOSE_STORY, 'Close Story UI Side Panel')] }] }],
  }
  // What the page draws: each sub-epic with its stories, and each increment with the stories it delivers.
  const drawn = (client: StoryMapClient) => ({
    lanes: rowsOf(client).map(lane => [lane.name, lane.description_text, ...lane.stories.map(each => each.name)]),
    increments: incrementsOf(client).map(increment => [increment.name, ...rowsOf(client).flatMap(lane => lane.stories).filter(each => delivers(increment, each)).map(each => each.name)]),
  })
  const lane = (client: StoryMapClient, name: string) => rowsOf(client).find(each => each.name === name)!
  const EDITS: [string, (client: StoryMapClient) => Promise<unknown>][] = [
    ['a story renamed', client => enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Trace Story Across Artifacts')],
    ['a sub-epic described', client => enteredDescription(client, lane(client, 'Close Editor Apps In Chat Bar'), 'Requested: close the editor apps.')],
    ['a story deleted', client => enteredRemove(client, storyNamed(client, 'Trace Story Through Artifacts'))],
    ['a story added', client => newStory(client, lane(client, 'Close Editor Apps In Chat Bar'), 'Reopen Story UI Side Panel')],
    ['a story moved before a story of another sub-epic', client => client.moveBefore(storyNamed(client, 'Trace Story Through Artifacts'), storyNamed(client, 'Close Story UI Side Panel'))],
    ['a story dropped last in another sub-epic', client => client.moveInto(storyNamed(client, 'Trace Story Through Artifacts'), lane(client, 'Close Editor Apps In Chat Bar').stories)],
    ['a sub-epic dropped last among its sub-epics', client => client.moveInto(lane(client, 'Integrate Practice Content Editor Apps In Chat Bar'), epicsOf(client)[0]!.epics)],
    ['a story taken into an increment', client => client.deliver(incrementsOf(client)[0]!, storyNamed(client, 'Close Story UI Side Panel'))],
  ]

  // A drop where the node already is, before the node that already follows it or last where it is already last,
  // moves nothing.
  describe('with a story dropped where it already is', () => {
    const droppedInPlace = (drop: (client: StoryMapClient) => Promise<unknown>) => {
      const posted: Posted[] = []
      const client = mapOf(TWO_SUB_EPICS, serverAnswering({}, posted))
      void drop(client)
      return { client, posted }
    }

    it('should keep it where it is, dropped before the story that follows it', () => {
      const { client } = droppedInPlace(client => client.moveInto(storyNamed(client, 'Open Story UI Side Panel From Chat Bar'), rowsOf(client)[0]!.stories, storyNamed(client, 'Trace Story Through Artifacts')))
      expect(drawn(client)).toEqual(drawn(mapOf(TWO_SUB_EPICS)))
    })

    it('should send no move, dropped before the story that follows it', () => {
      const { posted } = droppedInPlace(client => client.moveInto(storyNamed(client, 'Open Story UI Side Panel From Chat Bar'), rowsOf(client)[0]!.stories, storyNamed(client, 'Trace Story Through Artifacts')))
      expect(posted).toEqual([])
    })

    it('should send no move, dropped last where it is already last', () => {
      const { posted } = droppedInPlace(client => client.moveInto(storyNamed(client, 'Trace Story Through Artifacts'), rowsOf(client)[0]!.stories))
      expect(posted).toEqual([])
    })
  })

  for (const [edit, made] of EDITS) {
    describe(`with ${edit}`, () => {
      // The page with the edit made and its save not yet answered, and what it drew the moment the edit was made.
      const editedOnce = () => {
        const client = new StoryMapClient(new AnsweringApi(savingUntilAnswered(TWO_SUB_EPICS).send), TWO_SUB_EPICS)
        void made(client)
        return { client, shown: drawn(client) }
      }

      it('should show it the moment it is made', () => {
        expect(editedOnce().shown).not.toEqual(drawn(mapOf(TWO_SUB_EPICS)))
      })

      it('should keep showing it while the map is read again before the save answers', () => {
        const { client, shown } = editedOnce()
        client.takeOn(new StoryMapClient(new AnsweringApi(serverAnswering({})), { ...TWO_SUB_EPICS, refusal: ' ' }))
        expect(drawn(client)).toEqual(shown)
      })

      it('should show the map as it was once the save is refused', async () => {
        const server = savingUntilAnswered(null)
        const client = new StoryMapClient(new AnsweringApi(server.send), TWO_SUB_EPICS)
        const saving = made(client)
        server.answerNow()
        await saving
        expect(drawn(client)).toEqual(drawn(mapOf(TWO_SUB_EPICS)))
      })
    })
  }
})

// Card 359712e8a55f: a node added on the page shows where it was added the moment it is made, as a dropped node shows
// where it was dropped, and goes again only when its save is refused.
describe('a node added on the page that is still saving', () => {
  const savingClient = (answer: unknown) => {
    const server = savingUntilAnswered(answer)
    return { server, client: new StoryMapClient(new AnsweringApi(server.send), CHECKOUT_FLOW) }
  }

  // Card cb64efdd777e item 2: a node being added was drawn with data Python had not said, a story's kind 'user', a
  // step's keywords and an empty Delete question; it is drawn with only what its add says until Python's read of it.
  it('should draw a story being added with no kind Python has not said of it', () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    void newStory(client, rowsOf(client)[0]!, 'New Story')
    const added = rowsOf(client)[0]!.stories.at(-1)! as Partial<StoryData>
    expect([added.story_type, added.removal_question]).toEqual([undefined, undefined])
  })

  it('should draw a step being added with no keywords Python has not said it may open with', () => {
    const client = new StoryMapClient(new AnsweringApi(savingUntilAnswered(WITH_EXAMPLES).send), WITH_EXAMPLES)
    void newStepOf(client, rowsOf(client)[0]!.stories[0]!.scenarios[0]!, 'When', 'the editor shows')
    const added = rowsOf(client)[0]!.stories[0]!.scenarios[0]!.steps.at(-1)! as Partial<StepData>
    expect([added.keyword, added.keywords_allowed]).toEqual(['When', undefined])
  })

  it('should show a new story before its save answers, ahead of the story it was added ahead of', () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    const row = rowsOf(client)[0]!
    void newStory(client, row, 'New Story', row.stories[1])
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toEqual(['Open Story UI Side Panel From Chat Bar', 'New Story', 'Trace Story Through Artifacts'])
  })

  it('should show a new sub-epic last under its epic before its save answers', () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    void newSubEpic(client, epicsOf(client)[0]!, 'New Sub-Epic')
    expect(rowsOf(client).map(each => each.name)).toEqual(['Integrate Practice Content Editor Apps In Chat Bar', 'New Sub-Epic'])
  })

  it('should show a new epic last before its save answers', () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    void client.addEpic('New Epic')
    expect(epicsOf(client).map(each => each.name)).toEqual(['Move Work Forward From Chat Bar', 'New Epic'])
  })

  it('should show a new scenario last under its story before its save answers', () => {
    const server = savingUntilAnswered(WITH_EXAMPLES)
    const client = new StoryMapClient(new AnsweringApi(server.send), WITH_EXAMPLES)
    void newScenario(client, rowsOf(client)[0]!.stories[0]!, 'A second press closes the editor')
    expect(rowsOf(client)[0]!.stories[0]!.scenarios.map(each => each.name)).toEqual(['A press opens the editor', 'A second press closes the editor'])
  })

  // Card cb64efdd777e item 1: the name a node added with none typed takes is Python's, read from its parent's
  // generated kind, so the page keeps no list of its own (the e2e specs assert these words).
  it('should show a node added with no name typed under the name its parent\'s kind gives a new one of its kind', () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    const epic = epicsOf(client)[0]!
    void client.namedAdded({ parent: null, kind: 'epic' }, '')
    void client.namedAdded({ parent: epic.read_path, kind: 'epic' }, '')
    void client.namedAdded({ parent: null, kind: 'increment' }, '')
    expect([epicsOf(client).at(-1)!.name, rowsOf(client).at(-1)!.name, incrementsOf(client).at(-1)!.name]).toEqual(['New Epic', 'New SubEpic', 'New Increment'])
  })

  it('should show a new increment last before its save answers', () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    void client.addIncrement('Later Still')
    expect(incrementsOf(client).map(each => each.name)).toEqual(['Integrate Practice Content Editor Apps', 'Later Still'])
  })

  it('should no longer show the new story once its save is refused', async () => {
    const { server, client } = savingClient(null)
    const saved = newStory(client, rowsOf(client)[0]!, 'New Story')
    server.answerNow()
    await saved
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toEqual(['Open Story UI Side Panel From Chat Bar', 'Trace Story Through Artifacts'])
  })

  // The person renames or deletes a sub-epic the page shows while its add still saves: the edit waits for the add's
  // answer and goes out under the path the file gave the sub-epic, since the page's own path names nothing.
  describe('with the node edited before its add answers', () => {
    const ADDED = 'ep-new001'
    const WITH_ADDED: StoryMapData = { ...CHECKOUT_FLOW, epics: [{ ...CHECKOUT_FLOW.epics[0]!, epics: [...CHECKOUT_FLOW.epics[0]!.epics, { ...node(ADDED, 'New Sub-Epic', 'Epic'), epics: [], stories: [] }] }] }
    // A server that answers the add only once the spec lets it, with the map holding the new sub-epic or a refusal,
    // and every other call at once.
    const addingClient = (added: StoryMapData | null) => {
      const posted: Posted[] = []
      const adding = savingUntilAnswered(added && batchAnswered([{ tool: 'epic.new_epic', arguments: {} }], { 'epic.new_epic': madeInTree(ADDED, 'New Sub-Epic', 'Epic') }))
      const send = async (path: string, init: RequestInit): Promise<Response> => {
        posted.push({ path, body: JSON.parse(String(init.body)) })
        if (path.endsWith('/graph/batch')) return adding.send()
        return new Response(JSON.stringify(WITH_ADDED), { status: 200, headers: { 'content-type': 'application/json' } })
      }
      const client = new StoryMapClient(new AnsweringApi(send), CHECKOUT_FLOW)
      const saved = newSubEpic(client, epicsOf(client)[0]!, 'New Sub-Epic')
      return { client, posted, saved, answerNow: adding.answerNow, added: () => rowsOf(client).at(-1)! }
    }

    it('should show the rename at once', () => {
      const { client, added } = addingClient(WITH_ADDED)
      void enteredRename(client, added(), 'Renamed Sub-Epic')
      expect(rowsOf(client).map(each => each.name)).toEqual(['Integrate Practice Content Editor Apps In Chat Bar', 'Renamed Sub-Epic'])
    })

    it('should send nothing but the add before the add answers', async () => {
      const { client, posted, added } = addingClient(WITH_ADDED)
      void enteredRename(client, added(), 'Renamed Sub-Epic')
      await new Promise(resolve => setTimeout(resolve, 0))
      expect(posted.map(each => each.path)).toEqual(['/api/graph/batch'])
    })

    it('should send the rename once, under the path the file gave the sub-epic', async () => {
      const { client, posted, saved, answerNow, added } = addingClient(WITH_ADDED)
      const renamed = enteredRename(client, added(), 'Renamed Sub-Epic')
      answerNow()
      await Promise.all([saved, renamed])
      expect(editsSent(posted)).toEqual([['epic.new_epic', { file: FILE, read_path: 'ep-epic01', name: 'New Sub-Epic' }], ['epic.rename', { file: FILE, read_path: ADDED, name: 'Renamed Sub-Epic' }]])
    })

    it('should send the removal under the path the file gave the sub-epic', async () => {
      const { client, posted, saved, answerNow, added } = addingClient(WITH_ADDED)
      const removed = enteredRemove(client, added())
      answerNow()
      await Promise.all([saved, removed])
      expect(editsSent(posted)).toEqual([['epic.new_epic', { file: FILE, read_path: 'ep-epic01', name: 'New Sub-Epic' }], ['epic.remove', { file: FILE, read_path: ADDED }]])
    })

    // Debug 2026-12-08: a story dropped before a story still being added went out naming the page's own path,
    // adding-1, which no node on the map has, so the server refused the move.
    it('should send a move before it under the path the file gave the sub-epic', async () => {
      const { client, posted, saved, answerNow, added } = addingClient(WITH_ADDED)
      const moved = client.moveBefore(rowsOf(client)[0]!, added())
      answerNow()
      await Promise.all([saved, moved])
      expect(editsSent(posted).at(-1)).toEqual(['epic.move_before', { file: FILE, read_path: SUB_EPIC, other: { file: CHECKOUT_FLOW.file, read_path: ADDED } }])
    })

    it('should send no edit once the add is refused', async () => {
      const { client, posted, saved, answerNow, added } = addingClient(null)
      const renamed = enteredRename(client, added(), 'Renamed Sub-Epic')
      answerNow()
      await Promise.all([saved, renamed])
      expect(posted.map(each => each.path)).toEqual(['/api/graph/batch'])
    })
  })
})

// A scenario or an increment deleted is taken off the page while its save runs, as an epic, sub-epic or story is.
describe('a scenario or an increment deleted on the page that is still saving', () => {
  it('should take the scenario off its story at once', () => {
    const server = savingUntilAnswered(WITH_EXAMPLES)
    const client = new StoryMapClient(new AnsweringApi(server.send), WITH_EXAMPLES)
    void enteredRemove(client, rowsOf(client)[0]!.stories[0]!.scenarios[0]!)
    expect(rowsOf(client)[0]!.stories[0]!.scenarios).toEqual([])
  })

  it('should take the increment off at once', () => {
    const server = savingUntilAnswered(CHECKOUT_FLOW)
    const client = new StoryMapClient(new AnsweringApi(server.send), CHECKOUT_FLOW)
    void enteredRemove(client, incrementsOf(client)[0]!)
    expect(incrementsOf(client)).toEqual([])
  })
})

// Card 37b1f6022747: an increment dragged before another shows there the moment it is dropped, as a dropped epic or story
// does, while its save runs, and goes back only when the save is refused.
describe('increments reordered on the page that are still saving', () => {
  const LATER = 'in-later1'
  const TWO_INCREMENTS: StoryMapData = { ...CHECKOUT_FLOW, increments: [...CHECKOUT_FLOW.increments, { ...node(LATER, 'Maybe Later', 'Increment'), stories: [] }] }
  const savingClient = (answer: unknown) => {
    let answerNow: () => void = () => {}
    const answered = new Promise<void>(resolve => { answerNow = resolve })
    const send = async (): Promise<Response> => {
      await answered
      return new Response(JSON.stringify(answer), { status: answer === null ? 500 : 200, headers: { 'content-type': 'application/json' } })
    }
    return { answerNow, client: new StoryMapClient(new AnsweringApi(send), TWO_INCREMENTS) }
  }
  const incrementNames = (client: StoryMapClient) => incrementsOf(client).map(each => each.name)

  it('should show the increment before the other before its save answers', () => {
    const { client } = savingClient(batchAnswered([]))
    void client.reorder(incrementsOf(client), [LATER, INCREMENT])
    expect(incrementNames(client)).toEqual(['Maybe Later', 'Integrate Practice Content Editor Apps'])
  })

  it('should show the increments as they were when its save fails', async () => {
    const { answerNow, client } = savingClient(null)
    const saved = client.reorder(incrementsOf(client), [LATER, INCREMENT])
    answerNow()
    await saved.catch(() => null)
    expect(incrementNames(client)).toEqual(['Integrate Practice Content Editor Apps', 'Maybe Later'])
  })
})

// Card c2d99a0ce156: a rename or a description edit shows on the page the moment it is made, while its save runs, and
// the node is shown as it was again only when the save is refused.
describe('a node renamed or described on the page that is still saving', () => {
  const savingClient = (answer: unknown) => {
    const server = savingUntilAnswered(answer)
    return { server, client: new StoryMapClient(new AnsweringApi(server.send), CHECKOUT_FLOW) }
  }

  // Card cb64efdd777e item 2: a step renamed kept asking to delete it by its old name until the map was read again.
  it('should ask Delete\'s question of a renamed step by the name the graph\'s answer gives it', async () => {
    const question = 'Delete the step "the board is open"? Are you sure?'
    const renamedAs = (sent: { edits: BatchEdit[] }) => ({ ...batchAnswered(sent.edits), answer: { ...step(STEP, 'Given', 'the board is open'), removal_question: question } })
    const client = new StoryMapClient(new AnsweringApi(serverAnswering({ '/graph/batch': renamedAs })), WITH_EXAMPLES)
    const given = rowsOf(client)[0]!.stories[0]!.scenarios[0]!.steps[0]!
    await client.entered(given.read_path, { field: 'text', value: 'the board is open' }, () => client.saved(StepEdits, given, edits => edits.rename('the board is open')))
    expect(rowsOf(client)[0]!.stories[0]!.scenarios[0]!.steps[0]!.removal_question).toBe(question)
  })

  it('should show the story under its new name before its save answers', () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    void enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Trace Story Across Artifacts')
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toContain('Trace Story Across Artifacts')
  })

  it('should show the story under its old name again when its save fails', async () => {
    const { server, client } = savingClient(null)
    const saved = enteredRename(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Trace Story Across Artifacts')
    server.answerNow()
    await saved
    expect(rowsOf(client)[0]!.stories.map(each => each.name)).toContain('Trace Story Through Artifacts')
  })

  it('should show the epic under its new name before its save answers', () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    void enteredRename(client, epicsOf(client)[0]!, 'Advance Work From Chat Bar')
    expect(epicsOf(client)[0]!.name).toBe('Advance Work From Chat Bar')
  })

  it("should show the story's new description before its save answers", () => {
    const { client } = savingClient(CHECKOUT_FLOW)
    void enteredDescription(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Requested: one trace view.')
    expect(storyNamed(client, 'Trace Story Through Artifacts').description_text).toBe('Requested: one trace view.')
  })

  it("should show the story's old description again when its save fails", async () => {
    const { server, client } = savingClient(null)
    const was = storyNamed(client, 'Trace Story Through Artifacts').description_text
    const saved = enteredDescription(client, storyNamed(client, 'Trace Story Through Artifacts'), 'Requested: one trace view.')
    server.answerNow()
    await saved
    expect(storyNamed(client, 'Trace Story Through Artifacts').description_text).toBe(was)
  })
})
