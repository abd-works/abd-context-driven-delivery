import { loader } from '@monaco-editor/react'

import { reasonOf } from '@cdd/cdd-page-failures'
import { wearCursorLooks } from './files/files-theme'

// The looks a page wears: the dark engineering one and the light one.
export type Look = 'engineering' | 'light'

// The look of the whole page, kept in this browser under a name of the page's own. Every pane reads it here, so a look
// chosen in one shows in all of them; the styles and the source view read it from the page's data-theme.
export class PageLook {
  private readonly listeners = new Set<() => void>()

  constructor(
    private readonly storedAs: string,
    private readonly usual: Look,
    private readonly failed: (failure: string) => void,
  ) {}

  get worn(): Look {
    return document.documentElement.dataset.theme === 'engineering' ? 'engineering' : 'light'
  }

  // The look kept in this browser, worn as the page opens; the usual one when none was kept, or when the browser's
  // storage refuses to be read, which is told.
  wearKept(): void {
    this.show(this.kept())
  }

  // Wears look and keeps it for the next visit. One the browser does not keep shows until the page reloads.
  wear(look: Look): void {
    this.show(look)
    try {
      window.localStorage.setItem(this.storedAs, look)
    } catch (failure) {
      this.failed(`The page's look was not kept in this browser, so it shows only until the page reloads: ${reasonOf(failure)}`)
    }
    for (const listener of this.listeners) listener()
  }

  onChanged(listener: () => void): () => void {
    this.listeners.add(listener)
    return () => {
      this.listeners.delete(listener)
    }
  }

  private kept(): Look {
    try {
      const kept = window.localStorage.getItem(this.storedAs)
      return kept === null ? this.usual : kept === 'engineering' ? 'engineering' : 'light'
    } catch (failure) {
      this.failed(`The page could not read its look from this browser's storage: ${reasonOf(failure)}`)
      return this.usual
    }
  }

  // The source view's editors take the look with the page, since an editor reads it only as its file opens.
  private show(look: Look): void {
    if (look === 'engineering') document.documentElement.dataset.theme = 'engineering'
    else delete document.documentElement.dataset.theme
    loader
      .init()
      .then(monaco => {
        wearCursorLooks(monaco)
        monaco.editor.setTheme(look === 'engineering' ? 'vs-dark' : 'vs')
      })
      .catch(failure => this.failed(`The source view did not change its look: ${reasonOf(failure)}`))
  }
}
