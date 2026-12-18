import { ChatToldFailures, type FailureFixData } from '@cdd/cdd-page-failures';
import type { CddApi } from '@cdd/cdd-shared';

import { MOST_FAILURES_SHOWN, MOST_REPEATS_COUNTED, metNext } from './files/failure-fixes';

// One failure the failure pane shows, how many times the page met it while it showed, when the page first met it among
// every failure of the page (metNext), and the stage the chat reports of its fix: '' until the chat reports one, then
// fixing, fixed, reload or reinstall.
export type ShownPageFailure = { failure: string; count: number; met: number; fixStage: string };

type FailuresListener = (failures: ShownPageFailure[]) => void;

// Every failure the guidance page meets outside its files: shown on the guidance panel's error icon, and in the failure
// list the icon opens, until the person takes it off, and sent to the chat chosen for messages, which shows it on its chat bar as it shows its own, so the person can
// have the chat fix it. A failure met again while it shows, as the progress read every few hundred milliseconds meets
// it, is counted on its line and not sent again; once the person takes it off, meeting it again shows it and sends it
// again, since a fault that comes back is still broken. The pane keeps the latest MOST_FAILURES_SHOWN.
export class GraphFailures extends ChatToldFailures {
  private failures: ShownPageFailure[] = [];
  // The failures taken off the pane after the chat was told of them, which the chat is told of again when they recur.
  private readonly toTellAgain = new Set<string>();
  private readonly listeners = new Set<FailuresListener>();
  private readonly dismissedFollowers = new Set<(failure: string) => void>();
  // Whether the person opened the failure list from the error icon; it opens only when they press the icon, never when
  // a failure comes (the person, 2026-12-17: "you need to notify the icon on the panel and hover to see details, and
  // click to see error list").
  private listOpen = false;

  // api is the page's way to its server, which the chat is told through.
  constructor(
    api: CddApi,
    chat: string,
  ) {
    super(chat, () => api);
  }

  get shown(): ShownPageFailure[] {
    return this.failures;
  }

  get isListOpen(): boolean {
    return this.listOpen;
  }

  // The person pressed the error icon: the failure list opens, or closes when it was open.
  toggleList(): void {
    this.listOpen = !this.listOpen;
    this.change(this.failures);
  }

  // The person closed the failure list; the icon stays while a failure is shown.
  closeList(): void {
    if (!this.listOpen) return;
    this.listOpen = false;
    this.change(this.failures);
  }

  // Calls listener with the failures shown each time they or the list's opening change; answers what stops it.
  onChange(listener: FailuresListener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  // Shows on the error icon what a pane has to say to the person alone, such as why the graph refused an edit ("Not
  // saved: ..."), and tells no chat: it is theirs to read, and the list's Fix sends it when they want it fixed (the
  // person, 2026-12-17: "why are errors showing up in ther KG or Striu UI put at top on panelt").
  readonly say = (said: string): void => this.show(said);

  // The person took failure off the failure pane.
  dismiss(failure: string): void {
    this.toTellAgain.add(failure);
    this.change(this.failures.filter((shown) => shown.failure !== failure));
    this.dismissedFollowers.forEach((follower) => follower(failure));
  }

  // follower is told each failure the person takes off the failure pane, such as a pane framed on the page whose own
  // edits it refused, until the answer is called.
  onDismissed(follower: (failure: string) => void): () => void {
    this.dismissedFollowers.add(follower);
    return () => void this.dismissedFollowers.delete(follower);
  }

  protected show(failure: string): void {
    const met = this.failures.find((shown) => shown.failure === failure);
    if (met) {
      if (met.count >= MOST_REPEATS_COUNTED) return;
      this.change(this.failures.map((shown) => (shown.failure === failure ? { ...shown, count: shown.count + 1 } : shown)));
      return;
    }
    const kept = [...this.failures, { failure, count: 1, met: metNext(), fixStage: '' }];
    kept.slice(0, -MOST_FAILURES_SHOWN).forEach((dropped) => this.toTellAgain.add(dropped.failure));
    this.change(kept.slice(-MOST_FAILURES_SHOWN));
  }

  // The base class tells the chat of each failure once; one the person took off since is told again.
  protected tellChat(failure: string, context: string): void {
    if (!this.toTellAgain.delete(failure)) return super.tellChat(failure, context);
    void this.sendToChat(failure, context);
  }

  // Each stage the chat reports of its fix of a failure the page shows, drawn on its line and, while it is the newest
  // failure, on the error icon.
  protected fixReported(fix: FailureFixData): void {
    if (!this.failures.some((shown) => shown.failure === fix.failure)) return;
    this.change(this.failures.map((shown) => (shown.failure === fix.failure ? { ...shown, fixStage: fix.state } : shown)));
  }

  // A failure that cannot reach the chat stays on the page, since telling the chat again would fail the same way.
  protected notTold(reason: string): void {
    this.show(`The chat was not told: ${reason}`);
  }

  private change(failures: ShownPageFailure[]): void {
    this.failures = failures;
    this.listeners.forEach((listener) => listener(failures));
  }
}
