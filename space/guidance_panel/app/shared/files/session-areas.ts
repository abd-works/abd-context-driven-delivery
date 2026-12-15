import type { AreaNodeData, SessionClientGenerated } from '@cdd/space/session/session'

import type { FilesNotices } from './files-notices'
import { reasonOf } from './reason'

// The three areas a session narrows its graph to, in the order it keeps them, each by the key the session gives it and
// the name a person reads, as the board's areas dialog names them.
export const AREAS: readonly { key: string; name: string }[] = [
  { key: 'primary_area_of_change', name: 'Primary area of change' },
  { key: 'areas_impacted', name: 'Areas impacted' },
  { key: 'areas_depended_on', name: 'Areas depended on' },
]

// How many nodes a toast names before it counts the rest.
const MOST_NAMED = 3

// The session reads a file its graph has not read yet first, which for a folder can take a minute: a wait longer than
// this, in milliseconds, is told.
const TOLD_AFTER = 1_000

type AreaPaths = Record<string, Record<string, string[]>>

const held = (areas: AreaPaths, area: string, node: AreaNodeData): boolean => Boolean(areas[area]?.[node.practice]?.includes(node.path))

// The nodes as a person reads them in a sentence, each name once: Order and Refund, or the first few and how many more.
function named(nodes: AreaNodeData[]): string {
  const names = [...new Set(nodes.map(node => node.name))]
  const more = names.length - MOST_NAMED
  const said = more > 0 ? [...names.slice(0, MOST_NAMED), `${more} more`] : names
  return said.length > 1 ? `${said.slice(0, -1).join(', ')} and ${said.at(-1)}` : said.join('')
}

const isOrAre = (nodes: AreaNodeData[]): string => (new Set(nodes.map(node => node.name)).size > 1 ? 'are' : 'is')

// The session's areas as the Files app changes them: a file or folder is added as the nodes the session says it holds.
// Taking a node out, and adding one that has no file, stay with the board's areas dialog.
export class SessionAreas {
  constructor(
    private readonly session: SessionClientGenerated,
    private readonly notices: FilesNotices,
    private readonly changed: () => void,
  ) {}

  // The nodes the file or folder at path holds added to area, each once; a file the graph reads nothing from is not
  // added, and the person is told why.
  async add(path: string, area: string): Promise<void> {
    const name = AREAS.find(each => each.key === area)?.name ?? area
    const telling = setTimeout(() => this.notices.toast(`Finding what ${path} holds…`), TOLD_AFTER)
    const added: AreaNodeData[] = []
    try {
      const nodes = (await this.session.fileNodes(path)) ?? []
      if (!nodes.length) return this.notices.toast(`${path} was not added to ${name}: the knowledge graph reads nothing from it`)
      const before = (await this.session.areas()) ?? {}
      const there = nodes.filter(node => held(before, area, node))
      for (const [practice, found] of this.byPractice(nodes.filter(node => !there.includes(node)))) {
        await this.session.addToArea(area, practice, found.map(node => node.path))
        added.push(...found)
      }
      this.notices.toast(this.told(added, there, name))
    } catch (failure) {
      const refused = added.length ? `Only ${named(added)} of ${path} was added to ${name}` : `${path} was not added to ${name}`
      this.notices.fail(`${refused}: ${reasonOf(failure)}`, `Adding ${path} to ${name} from the Files app's file menu, calling session.file_nodes and session.add_to_area`)
    } finally {
      clearTimeout(telling)
      if (added.length) this.changed()
    }
  }

  private told(added: AreaNodeData[], there: AreaNodeData[], name: string): string {
    if (!added.length) return `${named(there)} ${isOrAre(there)} already in ${name}`
    return `${named(added)} added to ${name}${there.length ? `; ${named(there)} ${isOrAre(there)} already in it` : ''}`
  }

  // An area holds each practice's nodes apart, so they are added a practice at a time.
  private byPractice(nodes: AreaNodeData[]): [string, AreaNodeData[]][] {
    return [...new Set(nodes.map(node => node.practice))].map(practice => [practice, nodes.filter(node => node.practice === practice)])
  }
}
