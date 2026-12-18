import type { ReactNode } from 'react'
import type { BatchEdit, CddApi } from './cdd-shared'

// Where a practice node's tools find it: its file and the read path its node tools name it by.
export type NodePlace = { file: string; read_path: string }

// A node as the graph answers it, as far as its kind draws it: the file and the path its tools name it by.
export type NodeNamed = { file_named_by_tools: string; path: string }

// The base edits of a practice node as its generated client builds them for graph.batch ({Object}Edits), each naming
// its own tool, so a page sends no tool's name itself. A node with no such tool has none, as a UX map has no remove,
// and a node whose tools edit only its fields, as a DDD context mapping, builds its field's edit alone; one whose class
// edits its description, as an epic or a story, builds that edit too.
export type NodeEdits = {
  rename?(name: string): BatchEdit
  remove?(): BatchEdit
  moveBefore?(other: NodePlace): BatchEdit
  moveAfter?(other: NodePlace): BatchEdit
  editField?(field: string, text: string): BatchEdit
  editDescription?(text: string): BatchEdit
}

// What a page reads of a practice node's generated client: the edits it builds, and its own read of the node alone
// (show), as a page reads a node an add made, Python's own data of it, without the root it is in. A node whose place its
// file gives it, such as an outline example's in its table, builds no moveBefore, so no drop moves it before another.
export type NodeClient = {
  readonly edits: NodeEdits
  show?(): Promise<{ toJSON(): unknown } | null>
}

// One kind of child a node adds through its own node tool, such as an epic's story through epic.new_story: the type of
// node it is, as its parent's class declares it (an epic's 'Epic' and 'Story', a scenario's 'Given'), what a person calls
// it, the name it takes when the person types none, as Python says it (New SubEpic, New step), and the edit graph.batch
// is sent for the node at place and the name typed: just before the child at the path before, when its tool takes one
// and a page gives it, else last, in one edit.
export type ChildKind = { type: string; label: string; newName: string; edit: (place: NodePlace, name: string, before?: string) => BatchEdit }

// What a practice node class declares in Python, generated beside its views: the name its tools are published under,
// the types of graph node they take, how to build its client and draw its whole view, the children it adds, the types
// it moves under with the edit that moves it there, sent as its move_under takes the parent, and the fields its
// edit_field writes; and the lists of its data that hold the nodes under it, each with the types of graph node it holds
// (childLists, an epic's { epics: ['Epic', 'SubEpic'], stories: ['Story'] }), and those that name nodes held in full
// elsewhere by their identity alone (referenceLists, an increment's stories), so a page draws a node added or moved in
// the list Python holds it in and guesses none.
export type NodeKind = {
  tools: string
  nodeTypes: string[]
  client: (api: CddApi, file: string, readPath: string) => NodeClient
  whole: (api: CddApi, node: NodeNamed) => ReactNode
  childKinds: ChildKind[]
  movableUnder: string[]
  moveUnder?: (place: NodePlace, parent: NodePlace) => BatchEdit
  editableFields: string[]
  childLists: Record<string, string[]>
  referenceLists?: string[]
}

// Draws nothing in place of each operation a page already offers beside the view, such as the tree's rename, remove,
// move and add of a child: two controls for one operation soon disagree.
export function offeredBeside<Operation extends string>(...operations: Operation[]): Partial<Record<Operation, () => null>> {
  return Object.fromEntries(operations.map((operation) => [operation, () => null])) as Partial<Record<Operation, () => null>>
}
