// The reads of one kind a chat has asked for, such as its chat bar's board reads: the read under way, and the one asked
// for while it ran, which starts once it ends, whether it answered or failed, and answers every ask made in the meantime.
// The agent's cdd tool calls, its robots' and its turns each ask the board to be read, and every read waits its turn on
// the cdd server's one interpreter, so a burst of calls asked for a read each and held the server for seconds (issue
// 208); folded, a burst costs the read under way and one more.
export class FoldedReads {
  private underWay: Promise<void> | null = null
  private following: Promise<void> | null = null

  // A read that starts after this ask, so it shows any change the ask follows: at once when none is under way, else
  // the one following the read under way.
  asked(read: () => Promise<void>): Promise<void> {
    if (this.following) return this.following
    if (!this.underWay) return this.started(read)
    const afterTheOneUnderWay = () => {
      this.following = null
      return this.started(read)
    }
    this.following = this.underWay.then(afterTheOneUnderWay, afterTheOneUnderWay)
    return this.following
  }

  private started(read: () => Promise<void>): Promise<void> {
    const reading = read().finally(() => {
      if (this.underWay === reading) this.underWay = null
    })
    this.underWay = reading
    return reading
  }
}
