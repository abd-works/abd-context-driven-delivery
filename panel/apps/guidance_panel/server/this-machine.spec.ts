// @vitest-environment node
import { describe, expect, it } from 'vitest'

import { isFromThisMachine } from './this-machine'

const asking = (host: string, remoteAddress: string) => ({ headers: { host }, socket: { remoteAddress } })

describe('a request to the guidance page', () => {
  describe('that this machine makes by its own name', () => {
    it.each([
      ['localhost:5173', '::1'],
      ['127.0.0.1:5173', '127.0.0.1'],
      ['127.0.0.1:3000', '::ffff:127.0.0.1'],
      ['[::1]:5173', '::1'],
    ])('should be taken as %s from %s', (host, address) => {
      expect(isFromThisMachine(asking(host, address))).toBe(true)
    })
  })

  describe('that another machine on the network makes', () => {
    it('should be refused, whatever name it asks by', () => {
      expect(isFromThisMachine(asking('localhost:5173', '192.168.1.20'))).toBe(false)
    })
  })

  describe("that another site makes by pointing its domain at this machine", () => {
    it('should be refused', () => {
      expect(isFromThisMachine(asking('evil.example:5173', '127.0.0.1'))).toBe(false)
    })
  })
})
