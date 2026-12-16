import { ChatToldFailures } from '@cdd/cdd-page-failures';
import type { CddApi } from '@cdd/cdd-shared';

type FailuresListener = (failures: string[]) => void;

// Every failure the guidance page meets outside its files: shown in the page's failure pane until the person takes it
// off, and sent to the chat chosen for messages, which shows it on its chat bar as it shows its own, so the person can
// have the chat fix it. Each failure is shown and sent once, however often the progress read every few hundred
// milliseconds meets it again.
export class GraphFailures extends ChatToldFailures {
  private readonly shownOnce = new Set<string>();
  private failures: string[] = [];
  private readonly listeners = new Set<FailuresListener>();

  // api is the page's way to its server, which the chat is told through.
  constructor(
    api: CddApi,
    chat: string,
  ) {
    super(chat, () => api);
  }

  get shown(): string[] {
    return this.failures;
  }

  // Calls listener with the failures shown each time they change; answers what stops it.
  onChange(listener: FailuresListener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  // The person took failure off the failure pane.
  dismiss(failure: string): void {
    this.change(this.failures.filter((shown) => shown !== failure));
  }

  // A failure already shown once is not shown again, as it is not sent again.
  protected show(failure: string): void {
    if (this.shownOnce.has(failure)) return;
    this.shownOnce.add(failure);
    this.change([...this.failures, failure]);
  }

  // A failure that cannot reach the chat stays on the page, since telling the chat again would fail the same way.
  protected notTold(reason: string): void {
    this.show(`The chat was not told: ${reason}`);
  }

  private change(failures: string[]): void {
    this.failures = failures;
    this.listeners.forEach((listener) => listener(failures));
  }
}
