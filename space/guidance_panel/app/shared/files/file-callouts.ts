import type { SessionClientGenerated, SessionFileData } from '@cdd/space/session/session'
import type { SourceCallout } from '../source/source-callouts'
import { ChosenRules } from './chosen-rules'

import type { FilesStore } from './files-state'
import { calloutsOf, fileAnswered } from './source-of-file'

// The files a file view shows, read through the session following its guidance selection (session.file with
// follows_selection), in the rendered view and the source view alike. Which callouts a file holds is the session's
// answer, decided in Python from the stages, practices and formats the selection has on: the page draws the callouts
// answered and reads the open files again when the selection changes. It keeps no rule of its own.
export class FileCallouts {
  constructor(
    private readonly store: FilesStore,
    private readonly session: SessionClientGenerated,
  ) {}

  // What a file was read for: the version of the guidance selection the page last took, the same until the selection
  // changes, so the page reads its open files, and the nodes chosen, again only then.
  get readFor(): string {
    return String(this.store.state.guidance?.version ?? '')
  }

  // The file at path as the session answers it for the selection, with its own rules, the working copy's, or neither,
  // and always its folds, from which a code file opens as an outline of its classes. A session that does not answer the
  // file fails the read.
  async file(path: string, rules: boolean, crossFile: boolean): Promise<SessionFileData | null> {
    return fileAnswered(await this.session.file(path, rules, crossFile, true, true))
  }

  // The file at path with no folds and no rules: its text, comments and the chat's changes, which never wait on the
  // session's graph, so the page shows the source while the folds are read.
  async source(path: string): Promise<SessionFileData | null> {
    return fileAnswered(await this.session.file(path, false, false, false, true))
  }

  // The callouts of the file at path, read as the open file is read, which a section opened in place shows on its lines.
  async in(path: string): Promise<SourceCallout[]> {
    const { isRead: rules, isCrossFile: crossFile } = new ChosenRules(this.store.state.guidance)
    const file = await this.file(path, rules, crossFile)
    return file ? calloutsOf(file) : []
  }
}
