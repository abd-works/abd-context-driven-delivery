import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { PageLook } from './page-look'

const monaco = vi.hoisted(() => ({ worn: [] as string[] }))
vi.mock('@monaco-editor/react', () => ({ loader: { init: async () => ({ editor: { defineTheme: () => undefined, setTheme: (name: string) => void monaco.worn.push(name) } }) } }))

describe('the look of a page', () => {
  let told: string[]
  const lookOf = (usual: 'engineering' | 'light' = 'light') => new PageLook('spec-look', usual, failure => void told.push(failure))

  beforeEach(() => {
    told = []
    monaco.worn = []
    window.localStorage.clear()
    delete document.documentElement.dataset.theme
  })
  afterEach(() => void vi.restoreAllMocks())

  it('should be the usual one while nobody chose another', () => {
    const look = lookOf('engineering')
    look.wearKept()
    expect(look.worn).toBe('engineering')
  })

  it('should be the one chosen on the last visit', () => {
    lookOf().wear('engineering')
    delete document.documentElement.dataset.theme
    const next = lookOf()
    next.wearKept()
    expect(next.worn).toBe('engineering')
  })

  it('should tell every pane drawn from it, until the pane is gone', () => {
    const look = lookOf()
    const drawn = vi.fn()
    const stop = look.onChanged(drawn)
    look.wear('engineering')
    stop()
    look.wear('light')
    expect(drawn).toHaveBeenCalledTimes(1)
  })

  it('should dress the source view with it', async () => {
    lookOf().wear('engineering')
    await vi.waitFor(() => expect(monaco.worn).toEqual(['vs-dark']))
  })

  describe("in a browser that keeps nothing", () => {
    it('should still change, and say it lasts only until the page reloads', () => {
      vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
        throw new Error('storage is full')
      })
      const look = lookOf()
      look.wear('engineering')
      expect([look.worn, told]).toEqual(['engineering', [expect.stringContaining('storage is full')]])
    })
  })
})
