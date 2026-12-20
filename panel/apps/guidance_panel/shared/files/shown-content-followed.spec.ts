// What the Content Viewer shows, read again when a file it shows changed (ShownContentFollowed). Card b4ff53a63098,
// second judge, finding 4: a file was taken for one shown when one name ended with the other, so a change to notes.md
// read again a work/notes.md the page showed, which nothing had written.
import { describe, expect, it } from 'vitest'

import type { ChangedNodeData } from '../../../../../space/session/web/generated/session'

import type { FilesPage } from './files-page'
import { ShownContentFollowed } from './shown-content-followed'

// A page showing files, each named from the project, counting each read of what it shows.
function pageShowing(shownFiles: string[]) {
  const page = {
    shownFiles,
    readsAgain: 0,
    readShownAgain: async () => void (page.readsAgain += 1),
    state: { file: null, moreFiles: [], linked: null },
    followings: [] as { changed: ChangedNodeData[]; placesUnsure: boolean }[],
    nodes: { chosen: { all: [], isSaving: false, isChangedBy: () => false, followed: async (changed: ChangedNodeData[], placesUnsure = false) => void page.followings.push({ changed, placesUnsure }) } },
  }
  return page
}

const followedOn = (page: ReturnType<typeof pageShowing>) => new ShownContentFollowed(page as unknown as FilesPage)
const changedIn = (file: string): ChangedNodeData => ({ practice: 'stories', path: 'sell-books', path_after: 'sell-books', files: [file] })

describe('the content a page shows', () => {
  describe('with work/notes.md shown', () => {
    it('should read it again once the graph names work/notes.md changed', () => {
      const page = pageShowing(['work/notes.md'])
      followedOn(page).filesChanged(['work/notes.md'])
      expect(page.readsAgain).toBe(1)
    })

    it('should read nothing again for notes.md, another file whose name only ends the same', () => {
      const page = pageShowing(['work/notes.md'])
      followedOn(page).filesChanged(['notes.md'])
      expect(page.readsAgain).toBe(0)
    })

    it('should read nothing again for a comment on notes.md that changed state', () => {
      const page = pageShowing(['work/notes.md'])
      followedOn(page).commentsChangedOn(['notes.md'])
      expect(page.readsAgain).toBe(0)
    })

    it('should not show an edit of a node held in notes.md', () => {
      expect(followedOn(pageShowing(['work/notes.md'])).shows(changedIn('notes.md'))).toBe(false)
    })

    it('should show an edit of a node held in work/notes.md', () => {
      expect(followedOn(pageShowing(['work/notes.md'])).shows(changedIn('work/notes.md'))).toBe(true)
    })
  })

  // Card db4eb3ba1918: after the cdd server started again, the change log could not say which nodes changed, and the
  // Content Viewer kept an epic renamed in the Story UI under its old name.
  describe('with the change log unable to say which nodes changed', () => {
    it('should follow the chosen nodes through the edits it still named, each looked for where it stands, then read again', async () => {
      const page = pageShowing([])
      const renamed: ChangedNodeData = { practice: 'stories', path: 'browse-books', path_after: 'browse-many-books', files: [] }
      followedOn(page).readAgain(-1, null, [renamed])
      await new Promise(settled => setTimeout(settled, 0))
      expect([page.followings, page.readsAgain]).toEqual([[{ changed: [renamed], placesUnsure: true }], 1])
    })
  })
})
