import type { ReactNode } from 'react'

import type { PracticeNodeViewProps } from '@cdd/harness/graph/node-view'
import { BddNodeViewGenerated } from '@cdd/practices/bdd/bdd-node-view'
import { CleanEngineeringNodeViewGenerated } from '@cdd/practices/clean_engineering/clean-engineering-node-view'
import { DddNodeViewGenerated } from '@cdd/practices/ddd/ddd-node-view'
import { StoriesNodeViewGenerated } from '@cdd/practices/stories/stories-node-view'
import { UxNodeViewGenerated } from '@cdd/practices/ux/ux-node-view'

// A practice's generated base view, which every node view of the practice is built on (base node view, then the
// practice's base view, then the application's view).
export type PracticeBaseView = (props: PracticeNodeViewProps) => ReactNode

// The generated base view of each practice, by the practice the graph names a node of, so an application view draws a
// node of any practice on its practice's own base, naming no practice itself, as NODE_VIEWS gives its kind.
const BASE_VIEWS: ReadonlyMap<string, PracticeBaseView> = new Map([
  ['stories', StoriesNodeViewGenerated],
  ['ux', UxNodeViewGenerated],
  ['ddd', DddNodeViewGenerated],
  ['clean_engineering', CleanEngineeringNodeViewGenerated],
  ['bdd', BddNodeViewGenerated],
])

// The base view of practice; none for a node of no practice, such as an area of a tree.
export function practiceBaseViewOf(practice: string): PracticeBaseView | null {
  return BASE_VIEWS.get(practice) ?? null
}
