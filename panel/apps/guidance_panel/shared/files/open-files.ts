import { partKeyOf } from '@cdd/harness/graph/chosen-nodes'

import type { FilesStore } from './files-state'

// What the Content Viewer shows, the whole files open or the nodes chosen, one below another: each collapses to its name
// and expands again on its own, and all of them at once. Keeps which are
// collapsed in the page's store (`collapsedFiles`), so a file read again stays as the person left it.
export class OpenFiles {
  constructor(private readonly store: FilesStore) {}

  // The key of each part shown, the first first: a chosen node's own, or the path of a file open whole.
  get keys(): string[] {
    const { nodes, openPath, moreFiles } = this.store.state
    if (nodes.length) return nodes.map(partKeyOf)
    return [openPath, ...moreFiles.map(file => file.path)].filter(Boolean)
  }

  isCollapsed(key: string): boolean {
    return this.store.state.collapsedFiles.includes(key)
  }

  toggle(key: string): void {
    this.store.change(({ collapsedFiles }) => ({ collapsedFiles: collapsedFiles.includes(key) ? collapsedFiles.filter(held => held !== key) : [...collapsedFiles, key] }))
  }

  collapseAll(): void {
    this.store.change(() => ({ collapsedFiles: this.keys }))
  }

  expandAll(): void {
    this.store.change(() => ({ collapsedFiles: [] }))
  }
}
