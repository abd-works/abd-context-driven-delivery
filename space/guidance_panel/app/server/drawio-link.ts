import { existsSync, statSync } from 'node:fs'
import { dirname, isAbsolute, join, relative, resolve } from 'node:path'

import { ANCHOR_QUERY, FILE_QUERY, FILES_QUERY } from '../shared/files/files-paths'

// The ticket a link from a diagram lists files of when the viewer was opened with none, as the board's main session is.
const MAIN_TICKET = 'main'

// A link a cell of a draw.io diagram carries, such as ../story_tests/a/b_story.test.md or story-map.md#e-register, read
// beside the diagram, as the story map writes it. The draw.io viewer sends a press on it here, since the viewer serves
// only diagrams; the Files app shows the file it names, at the heading its anchor names, which it finds by the session's
// section folds of the file (session.file), so no reading of headings is kept here.
export class DrawioLink {
  readonly target: string
  readonly anchor: string

  constructor(
    readonly diagram: string,
    readonly link: string,
    readonly project: string,
  ) {
    const [path, anchor = ''] = link.split('#', 2)
    this.anchor = decodeURIComponent(anchor)
    const diagramPath = isAbsolute(diagram) ? diagram : join(project, diagram)
    this.target = resolve(dirname(diagramPath), decodeURIComponent(path))
  }

  // Whether the file the link names is there to show.
  get isThere(): boolean {
    return existsSync(this.target) && statSync(this.target).isFile()
  }

  // The file named from the project's root, as the Files app takes it; its whole path when it sits outside the project.
  get file(): string {
    const fromProject = relative(this.project, this.target)
    return fromProject && !fromProject.startsWith('..') && !isAbsolute(fromProject) ? fromProject.split('\\').join('/') : this.target.split('\\').join('/')
  }

  // The Files app's page on the file, at the heading the link's anchor names, for ticket's files.
  pageOf(ticket: string, chat: string): string {
    const query = new URLSearchParams({ [FILES_QUERY]: ticket || MAIN_TICKET, project: this.project, [FILE_QUERY]: this.file })
    if (this.anchor) query.set(ANCHOR_QUERY, this.anchor)
    if (chat) query.set('chat', chat)
    return `/?${query.toString()}`
  }

  // What the person is told when the link names a file that is not there.
  get missing(): string {
    return `The link ${this.link} in ${this.diagram} names ${this.target}, which is not there`
  }
}
