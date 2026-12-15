// (S) Claude Code --> Read The Board After A CDD Tool Call
// The chat bar's board reads fold: a read asked for while one is under way waits for it and starts once, for every ask
// made meanwhile. A read under way that fails must not keep the reads after it from starting, or the bar would never
// read the board again until the mod is reloaded. The engine's state writes retry until they succeed, so no read fails
// through the engine; these examples fail one directly.
import { expect, test } from 'claude-code/testing'

import { FoldedReads } from './folded-reads'

// A read that waits until the test settles it, and how many were started.
function heldReads() {
  const settled: { answer: () => void; fail: () => void }[] = []
  const started = { count: 0 }
  const read = () => {
    started.count += 1
    return new Promise<void>((answer, fail) => settled.push({ answer, fail: () => fail(new Error('the board read failed')) }))
  }
  return { read, settled, started }
}

// Lets every promise already settled run what follows it.
async function settledReads(): Promise<void> {
  for (let turn = 0; turn < 10; turn += 1) await Promise.resolve()
}

test('a read asked for after a failed read that others waited on starts', async () => {
  const reads = new FoldedReads()
  const { read, settled, started } = heldReads()
  void reads.asked(read).catch(() => undefined)
  void reads.asked(read).catch(() => undefined)
  settled[0]?.fail()
  await settledReads()
  settled[1]?.answer()
  await settledReads()

  void reads.asked(read).catch(() => undefined)

  expect(started.count).toBe(3)
})

test('the reads waiting on a read that failed start once it fails', async () => {
  const reads = new FoldedReads()
  const { read, settled, started } = heldReads()
  void reads.asked(read).catch(() => undefined)
  void reads.asked(read).catch(() => undefined)

  settled[0]?.fail()
  await settledReads()

  expect(started.count).toBe(2)
})
