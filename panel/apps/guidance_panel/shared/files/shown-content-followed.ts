import type { BatchAnsweredData } from '@cdd/harness/graph/graph'
import { ChangesMadeHere, changesAtOrUnder, type PaneReadAgain } from '@cdd/harness/graph/graph-changes-followed'
import type { ChangedNodeData } from '@cdd/space/session/session'

import type { FilesPage } from './files-page'

// Whether file, as the graph names it, such as .context/story-map.md for a practice's folder, is shown, as the page
// names it from the project.
const isShown = (file: string, shown: string[]): boolean => shown.some(each => each === file || each.endsWith(`/${file}`) || file.endsWith(`/${each}`))

// What the Content Viewer shows, read again only when something changed it (card 17d7688e8ff0, B1 and B2): an edit made
// elsewhere, such as by a chat, that the page's one following of the change log names in it, a node chosen or a node
// under it by its path, or a node held in a file it shows; an edit of the page's own that wrote a file it shows, once its
// answer comes; and a comment on a file it shows that changed state, since a chat's hand edit while it works on the
// comment never reaches the change log. Never on a timer, and never because the graph list's trees were read again.
export class ShownContentFollowed implements PaneReadAgain<ChangedNodeData> {
  // The positions of the change log the page's own edits wrote, which the chosen nodes and this read for already.
  readonly madeHere = new ChangesMadeHere()

  constructor(private readonly page: FilesPage) {}

  get isSaving(): boolean {
    return this.page.nodes.chosen.isSaving
  }

  // Whether changed is a chosen node, or a node under one, or a node held in a file shown. A cdd server older than the
  // files of each change names none, and a file shown whole is then read again only as the person comes back to the page.
  shows(changed: ChangedNodeData): boolean {
    if ((changed.files ?? []).some(file => isShown(file, this.page.shownFiles))) return true
    return this.page.nodes.chosen.all.some(node => !!node.nodePath && !!node.source && changesAtOrUnder(changed, node.source.node.practice, node.nodePath))
  }

  // Read again what the edits told changed, a chosen node a chat renamed, moved or removed first followed to where they
  // left it (ChosenNodes.followed), so it is read where it is now and never by an id that names it as it was.
  readAgain(_upTo: number, changed: ChangedNodeData[] | null): void {
    void this.page.nodes.chosen.followed(changed ?? []).then(() => this.page.readShownAgain())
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

  // Comments on files changed state, as a chat processing them does: the content is read again when one is on a file shown.
  commentsChangedOn(files: string[]): void {
    if (files.some(file => isShown(file, this.page.shownFiles))) void this.page.readShownAgain()
  }
}
