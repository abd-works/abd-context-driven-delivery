import type { AreaNodeData } from '../../../../../session/web/generated/session'

import type { BoardPage } from '../board/board-page'
import type { FindingNode, ShownAreas } from '../shared/board-store'
import type { TicketClient } from './ticket-client'

type AreaPaths = Record<string, Record<string, string[]>>

const isSame = (one: AreaNodeData, other: AreaNodeData): boolean => one.practice === other.practice && one.path === other.path

// Each area's nodes from the paths it holds, each named as known names it; one known does not name shows its path alone.
const namedFrom = (areas: AreaPaths, known: AreaNodeData[]): Record<string, AreaNodeData[]> =>
  Object.fromEntries(
    Object.entries(areas).map(([area, held]) => [
      area,
      Object.entries(held).flatMap(([practice, paths]) =>
        paths.map(path => {
          const node = { practice, path, name: '', kind: '' }
          return known.find(each => isSame(each, node)) ?? node
        }),
      ),
    ]),
  )

// The three areas the open dialog's ticket narrows the repository's graph to, as a person sees and changes them. What an
// area may hold is the session's to say: each change is one call to it, and the dialog shows the areas it answers.
export class AreasClient {
  constructor(private readonly page: BoardPage) {}

  private get shown(): ShownAreas | null {
    return this.page.store.state.rootChoice?.areas ?? null
  }

  // Changes what the dialog shows of ticket's areas, unless it closed or opened on another ticket since the call began.
  private change(ticket: TicketClient, changed: (shown: ShownAreas | null) => ShownAreas | null): void {
    this.page.store.change(({ rootChoice }) => (rootChoice?.ticket?.client.name === ticket.client.name ? { rootChoice: { ...rootChoice, areas: changed(rootChoice.areas) } } : {}))
  }

  // The paths come from the session's own file at once; their names come from its graph, which can take a minute to open.
  async read(): Promise<void> {
    const ticket = this.page.roots.ticket
    if (!ticket) return
    const paths = await ticket.sessionClient.areas()
    if (!paths) return
    this.change(ticket, () => ({ nodes: namedFrom(paths, []), areNamesRead: false, finding: null }))
    const nodes = await ticket.sessionClient.areaNodes()
    if (nodes) this.change(ticket, shown => shown && { ...shown, nodes, areNamesRead: true })
  }

  startFinding(area: string): void {
    this.changeFinding(() => ({ area, text: '', found: null, isLooking: false }))
  }

  type(text: string): void {
    this.changeFinding(finding => finding && { ...finding, text })
  }

  stopFinding(): void {
    this.changeFinding(() => null)
  }

  // The nodes of the whole graph the text written names, those the area holds already left out.
  async find(): Promise<void> {
    const ticket = this.page.roots.ticket
    const finding = this.shown?.finding
    if (!ticket || !finding || !finding.text.trim()) return
    this.changeFinding(now => now && { ...now, isLooking: true })
    const found = await ticket.sessionClient.matchingNodes(finding.text)
    const held = this.shown?.nodes[finding.area] ?? []
    this.changeFinding(now => (now?.area === finding.area ? { ...now, isLooking: false, found: found && found.filter(node => !held.some(each => isSame(each, node))) } : now))
  }

  async add(area: string, node: AreaNodeData): Promise<void> {
    const ticket = this.page.roots.ticket
    if (!ticket) return
    this.showAnswered(ticket, await ticket.sessionClient.addToArea(area, node.practice, [node.path]), [node])
  }

  async takeOut(area: string, node: AreaNodeData): Promise<void> {
    const ticket = this.page.roots.ticket
    if (!ticket) return
    this.showAnswered(ticket, await ticket.sessionClient.removeFromArea(area, node.practice, [node.path]), [])
  }

  // The ticket's chat works the areas out from the repository's graph and asks the person to confirm them.
  async setUpWithChat(): Promise<void> {
    await this.page.roots.ticket?.chatPrompts.fillSetUpAreas()
    this.page.roots.close()
  }

  private changeFinding(changed: (finding: FindingNode | null) => FindingNode | null): void {
    const ticket = this.page.roots.ticket
    if (ticket) this.change(ticket, shown => shown && { ...shown, finding: changed(shown.finding) })
  }

  // A node just added is found no more. A refused change answers nothing, and the dialog stays as it was.
  private showAnswered(ticket: TicketClient, areas: AreaPaths | null, added: AreaNodeData[]): void {
    if (!areas) return
    this.change(ticket, shown => {
      if (!shown) return shown
      const known = [...Object.values(shown.nodes).flat(), ...added]
      const finding = shown.finding && { ...shown.finding, found: shown.finding.found?.filter(node => !added.some(each => isSame(each, node))) ?? null }
      return { ...shown, nodes: namedFrom(areas, known), finding }
    })
  }
}
