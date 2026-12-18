import type { CddApi } from './cdd-shared'
import { ReadInTurn } from './cdd-browser-api'
import { FixSendingClientGenerated } from '__FIX_SENDING__'
import { FailureFixClientGenerated, type FailureFixData } from '__FAILURE_FIX__'

export type { FailureFixData }

// A thrown failure in its own words.
export const reasonOf = (failure: unknown): string => (failure instanceof Error ? failure.message : String(failure))

// How often a page reads how far the chat's fix of a failure has come.
export const FIX_READ_MS = 2_000
// The stages after which the chat has nothing more to report: the fix is served, or waits on the person.
const FINAL_STAGES = ['fixed', 'reload', 'reinstall']

// What a page says of each stage the chat reports, the same on every page.
export const FIX_STAGES_SAID: Record<string, string> = {
  fixing: 'The chat is fixing this.',
  fixed: 'Fixed by the chat.',
  reload: 'Fixed by the chat: reload the page to get the fix.',
  reinstall: 'Fixed by the chat: install CDD again to get the fix.',
}

// How far the chat's fix of one failure the page showed has come (failure-fix.of), read every FIX_READ_MS once the
// chat has the failure, and handed to the page at each stage the chat reports: fixing, with the root cause once found;
// then fixed, reload or reinstall, after which it stops reading. Read in turn (ReadInTurn): after longer waits while the
// cdd server does not answer, and not on its timer while the page is hidden. A read the api answers with nothing, because
// the server did not answer, stops it too: the api has already said why on the page.
export class FailureFixWatch {
  private reads: ReadInTurn | null = null

  constructor(
    private readonly api: CddApi,
    private readonly reported: (fix: FailureFixData) => void,
  ) {}

  watch(failure: string): void {
    this.stop()
    const reads: ReadInTurn = new ReadInTurn(() => this.read(failure, reads), FIX_READ_MS)
    this.reads = reads
    reads.later()
  }

  stop(): void {
    this.reads?.stop()
    this.reads = null
  }

  // One read of how far the fix of failure has come; answers whether the server answered it.
  private async read(failure: string, reads: ReadInTurn): Promise<boolean> {
    let fix: FailureFixData | null
    try {
      fix = await FailureFixClientGenerated.of(this.api, failure)
    } catch {
      return false
    }
    if (!fix) {
      reads.stop()
      return false
    }
    if (fix.state) this.reported(fix)
    if (FINAL_STAGES.includes(fix.state)) reads.stop()
    return true
  }
}

// What failed on a page: shown on the page, and sent to the chat chosen for messages (FixSending.tell_failure), which
// shows it on its chat bar so the person can have that chat fix it. The chat whose ?chat= link opened the page is chosen
// first while no chat is, so it hears of the page's failures until a person chooses another. A failure the page meets
// again, as a read every two seconds does, goes to the chat once. Each page says how it shows a failure.
export abstract class ChatToldFailures {
  // The failures already sent to the chosen chat.
  private readonly toldChat = new Set<string>()

  // Telling the chat goes through an api of its own, whose failures are only said on the page: sending them to the chat
  // again would fail the same way.
  private readonly chatApi: CddApi

  // How far the chat's fix of the failure it was last told has come.
  private readonly fixWatch: FailureFixWatch

  // openedFrom is the chat whose ?chat= link opened the page, none for a page opened otherwise; apiTelling makes the
  // api the chat is told through, handed what the page says when the chat could not be told.
  constructor(
    readonly openedFrom: string,
    apiTelling: (notTold: (reason: string) => void) => CddApi,
  ) {
    this.chatApi = apiTelling(reason => this.notTold(reason))
    this.fixWatch = new FailureFixWatch(this.chatApi, fix => this.fixReported(fix))
  }

  // The page no longer shows the failure, so it stops reading how its fix has come along.
  stopWatchingFix(): void {
    this.fixWatch.stop()
  }

  // An arrow, so an api and the window's listeners can be handed it as it is.
  readonly fail = (failure: string, context: string): void => {
    this.show(failure, context)
    this.tellChat(failure, context)
  }

  // A thrown failure, said in its own words.
  readonly failWith = (failure: unknown, context: string): void => this.fail(reasonOf(failure), context)

  // Show failure on the page; context says what the page was doing when it failed.
  protected abstract show(failure: string, context: string): void

  // What the page says when the chosen chat could not be told.
  protected abstract notTold(reason: string): void

  // Each stage the chat reports of its fix of the failure the page shows; a page that draws none ignores them.
  protected fixReported(_fix: FailureFixData): void {}

  protected tellChat(failure: string, context: string): void {
    if (this.toldChat.has(failure)) return
    this.toldChat.add(failure)
    void this.sendToChat(failure, context)
  }

  // Send failure to the chat chosen for messages, even one it was told already, as the person asks from the page;
  // whether the chat has it. A failure the chat did not get is sent again the next time the page meets it, and its fix
  // is read only once the chat has it.
  protected async sendToChat(failure: string, context: string): Promise<boolean> {
    try {
      const told = await new FixSendingClientGenerated(this.chatApi).tellFailure(failure, context, this.openedFrom)
      if (told === null) {
        this.toldChat.delete(failure)
        return false
      }
      this.toldChat.add(failure)
      this.fixWatch.watch(failure)
      return true
    } catch (reason) {
      this.toldChat.delete(failure)
      this.notTold(reasonOf(reason))
      return false
    }
  }
}
