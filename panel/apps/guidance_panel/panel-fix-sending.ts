import { ReadInTurn } from '@cdd/cdd-browser-api';
import { FixSendingClientGenerated } from '@cdd/space/session/fix-sending';

import type { PageApi } from '@cdd/cdd-page-api';
import type { PanelCalls } from './panel-calls';

// How often the panel reads where messages go again, as the CDD Kanban reads its chats.
const FIX_SENDING_READ_MILLISECONDS = 2_000;

/**
 * Where every window's messages go, as the panel reads and changes it: the chat chosen and Send directly.
 */
export class PanelFixSending {
  // Where every window's messages go: the chat chosen and Send directly, which the panes send through too.
  readonly client: FixSendingClientGenerated;

  constructor(
    api: PageApi,
    private readonly calls: PanelCalls,
  ) {
    this.client = new FixSendingClientGenerated(api);
  }

  // Where every window's messages go; the chat that opened the page, the one its address names, is chosen for them while
  // no chat is chosen yet (FixSending.open_from).
  read(openedFrom: string = ''): Promise<boolean> {
    return this.calls.attempt('Reading where messages go', async () => void (openedFrom ? await this.client.openFrom(openedFrom) : await this.client.show()));
  }

  // Reads where messages go again interval after each answer while the page is open, so a chat that checks in, starts or
  // ends a turn, or is chosen in the CDD Kanban shows in the panel: one read out at a time, longer waits after each that
  // fails, and none while the page is hidden (ReadInTurn). The first comes after the wait, since the panel read it as it
  // opened (read). Answers how to stop.
  watch(interval: number = FIX_SENDING_READ_MILLISECONDS): () => void {
    const reads = new ReadInTurn(() => this.client.show().then(() => true, () => false), interval);
    reads.later();
    return () => reads.stop();
  }

  // Chooses chat for every window's messages, so the CDD Kanban's picker shows it too.
  async choose(chat: string): Promise<void> {
    await this.calls.attempt(`Choosing the chat ${chat} for messages`, async () => void (await this.client.chooseChat(chat)));
  }

  // Turns Send directly on or off for every window.
  async sendDirectly(isOn: boolean): Promise<void> {
    await this.calls.attempt(`Turning Send directly ${isOn ? 'on' : 'off'}`, async () => void (await this.client.sendDirectly(isOn)));
  }
}
