/**
 * What only the page knows about one {object}. A person acts on this class; it holds the {object}'s generated client,
 * which the views read the {object}'s fields from, and never extends it: each operation calls that client, which posts
 * to the {object}'s route, then brings the other page clients up to date. It adds no call, route, or parsing of its
 * own, and what a page would add, such as which {object} is selected, is a field and an operation of the Python object,
 * generated into the client.
 *
 * ```
 * file: src/{context}/{object}/{object}-client.tsx
 * ```
 */
import type { {Object}ClientGenerated } from '@cdd/{source folders}/{object}'

import type { {Page} } from '../{page}/{page}'

export class {Object}Client {
  constructor(
    readonly client: {Object}ClientGenerated,
    private readonly page: {Page},
  ) {
    client.onChanged(() => void page.{refresh}())
  }

  async {operation}(): Promise<{Object}ClientGenerated | null> {
    return this.client.{operation}()
  }
}
