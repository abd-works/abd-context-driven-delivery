// What the Story UI reads off the story map's nodes as Python sends them (StoryMapData) that is not yet the generator's
// or the base's: the epics a session's scope shows, the increment delivering a story, where an epic may move, and the
// keywords a step may open with. Each is a plain function over the generated data, since each only arranges what the page
// shows: whether an action is allowed is Python's to decide (epic.move_under, step.edit_keyword refuse what the page's
// copy only hides), and the page keeps no node objects of its own beside the data. How the lanes, cards and tables are
// laid out is the Story UI's presentation's (web/story_ui/lanes.ts).
import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { ExampleData } from '@practices/stories/web/generated/model/example'
import type { IncrementData } from '@practices/stories/web/generated/model/increment'
import type { ScenarioData } from '@practices/stories/web/generated/model/scenario'
import type { StepData } from '@practices/stories/web/generated/model/step'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'
import type { StepKeyword } from '@practices/stories/web/stories-on-the-map'
import type { NodeReference } from '@cdd/harness/graph/node-view'
import { idsWithin, type NewNode } from '@practices/stories/web/story_ui'

export const STEP_KEYWORDS: readonly StepKeyword[] = ['given', 'when', 'then', 'and', 'but']
const SCENARIO_KEYWORDS: readonly StepKeyword[] = ['given', 'when', 'then']
const CHAINED_KEYWORDS: readonly StepKeyword[] = ['and', 'but']

// epic with only the epics and stories scope names, as the graph's filter kept them: none when scope does not name it.
export function within(epic: EpicData, scope: ReadonlySet<string>): EpicData | null {
  if (!scope.has(epic.read_path)) return null
  const epics = epic.epics.map(nested => within(nested, scope)).filter((nested): nested is EpicData => nested !== null)
  return { ...epic, epics, stories: epic.stories.filter(story => scope.has(story.read_path)) }
}

// The epics the page shows of map: scoped, only the part the session's ticket covers (its scope, each story it links and
// each epic above one, as the graph's filter keeps them) when the session names any of its stories; else every epic.
export function epicsShown(map: StoryMapData, scoped: boolean): EpicData[] {
  const scope = new Set(map.scope.map(story => story.read_path))
  return scoped && scope.size ? map.epics.flatMap(epic => within(epic, scope) ?? []) : map.epics
}

// Whether epic can be moved under parent: parent is neither epic nor any epic under it.
export function canMoveUnder(epic: EpicData, parent: EpicData): boolean {
  return parent.read_path !== epic.read_path && !idsWithin(epic).has(parent.read_path)
}

// Whether increment delivers story.
export function delivers(increment: IncrementData, story: NodeReference): boolean {
  return increment.stories.some(delivered => delivered.read_path === story.read_path)
}

// The increment of increments delivering story, if one does: a story is delivered by one increment at most.
export function incrementOf(increments: IncrementData[], story: NodeReference): IncrementData | undefined {
  return increments.find(increment => delivers(increment, story))
}

// A new step of scenario: an And or But step is chained onto the scenario's last step, and is a Given while it has none.
export function newStep(scenario: ScenarioData, keyword: StepKeyword): NewNode {
  const last = scenario.steps.at(-1)
  if ((keyword === 'and' || keyword === 'but') && last) return { parent: last.read_path, kind: 'and', keyword }
  return { parent: scenario.read_path, kind: 'step', keyword: keyword === 'and' || keyword === 'but' ? 'given' : keyword }
}

// A step's keyword; one the page does not know reads as Given.
export function keywordOf(step: StepData): StepKeyword {
  const keyword = step.keyword.toLowerCase() as StepKeyword
  return STEP_KEYWORDS.includes(keyword) ? keyword : 'given'
}

// The keywords a step's line may open with: Given, When or Then for a step of its scenario, And or But for one chained
// onto a step, since another would take it into or out of the chain it stands in.
export const keywordsTaken = (chained: boolean): readonly StepKeyword[] => (chained ? CHAINED_KEYWORDS : SCENARIO_KEYWORDS)

// Whether a cell of example's row may be changed: every cell its table writes, but not the name of a row its table names
// by its place, such as example-1, which has no cell to write a new name in.
export function isEditable(example: ExampleData, column: string): boolean {
  return !(column === 'example' && example.named_by_its_place)
}

