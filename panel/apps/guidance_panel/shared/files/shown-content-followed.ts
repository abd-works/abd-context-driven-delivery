import type { BatchAnsweredData } from '@cdd/harness/graph/graph'
import { ChangesMadeHere, changesAtOrUnder, type PaneReadAgain, type ShownWhole } from '@cdd/harness/graph/graph-changes-followed'
import type { ChangedNodeData, SessionFileData } from '@cdd/space/session/session'

import type { FilesPage } from './files-page'

// Whether file is shown: the graph, the change log, the comments and the page each name a file by its exact path from
// the project, the checkout the graph is read from and the page is open on, so a file is joined by that path alone,
// never by how its name ends.
const isShown = (file: string, shown: string[]): boolean => shown.includes(file)

// What the Content Viewer shows, read again only when something changed it (card 17d7688e8ff0, B1 and B2): an edit made
// elsewhere, such as by a chat, that the page's one following of the change log names in it, a node chosen or a node
// under it by its path, or a node held in a file it shows; an edit of the page's own that wrote a file it shows, once its
// answer comes; a file it shows whole that the same following finds at another version, as one a chat's editor or
// the person's wrote outside the node tools; and a comment on a file it shows that changed state. Never on a timer, never
// on a return to the window, and never because the graph list's trees were read again.
export class ShownContentFollowed implements PaneReadAgain<ChangedNodeData> {
  // The positions of the change log the page's own edits wrote, which the chosen nodes and this read for already.
  readonly madeHere = new ChangesMadeHere()

  constructor(private readonly page: FilesPage) {}

  get isSaving(): boolean {
    return this.page.nodes.chosen.isSaving
  }

  // Whether changed is a chosen node, or a node under one, or a node held in a file shown.
  shows(changed: ChangedNodeData): boolean {
    if ((changed.files ?? []).some(file => isShown(file, this.page.shownFiles))) return true
    return this.page.nodes.chosen.all.some(node => !!node.nodePath && !!node.source && changesAtOrUnder(changed, node.source.node.practice, node.nodePath))
  }

  // Read again what the edits told changed, a chosen node a chat renamed, moved or removed first followed to where they
  // left it (ChosenNodes.followed), so it is read where it is now and never by an id that names it as it was. When the log
  // could not say every edit (changed null), as after the cdd server started again, a chosen node is followed through the
  // edits it still knew, then looked for where it stands, and let go when it is there no more (card db4eb3ba1918).
  readAgain(_upTo: number, changed: ChangedNodeData[] | null, known: ChangedNodeData[] = []): void {
    void this.page.nodes.chosen.followed(changed ?? known, changed === null).then(() => this.page.readShownAgain())
  }

  // An edit the page sent was answered: its positions are its own, and a file shown it wrote is read again, the chosen
  // nodes reading their own (ChosenNodes.changedBy).
  ownEditAnswered(answer: unknown): void {
    const batch = answer as Partial<BatchAnsweredData> | null
    if (!batch) return
    if (batch.first_position !== undefined && batch.last_position !== undefined) this.madeHere.made({ first_position: batch.first_position, last_position: batch.last_position })
    const shownWhole = this.page.shownFiles.filter(path => !this.page.nodes.chosen.all.some(node => node.path === path))
    if ((batch.files_written ?? []).some(file => isShown(file, shownWhole))) void this.page.readShownAgain()
  }

  // The files shown whole, the open file, each beside it and the file a link opened, by the version the session read
  // each at, which the page's one call on the session's graph carries: it names each that holds another version since,
  // such as one a chat's editor wrote outside the node tools, which the change log never names (card b4ff53a63098).
  shownWhole(): ShownWhole {
    const { file, moreFiles, linked } = this.page.state
    const shown: (SessionFileData | null | undefined)[] = [file, ...moreFiles, linked?.file]
    return Object.fromEntries(shown.filter((each): each is SessionFileData => !!each?.version).map(each => [each.path, each.version]))
  }

  // Files shown whole that the session's graph found holding another version: the content is read again.
  filesChanged(files: string[]): void {
    if (files.some(file => isShown(file, this.page.shownFiles))) void this.page.readShownAgain()
  }

  // Comments on files changed state, as a chat processing them does: the content is read again when one is on a file shown.
  commentsChangedOn(files: string[]): void {
    if (files.some(file => isShown(file, this.page.shownFiles))) void this.page.readShownAgain()
  }
}
