import { FixSendingClientGenerated } from '@cdd/space/session/fix-sending';

import type { PageApi } from './page-api';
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

  // Reads where messages go every interval while the page is open, so a chat that checks in, starts or ends a turn, or is
  // chosen in the CDD Kanban shows in the panel; answers how to stop.
  watch(interval: number = FIX_SENDING_READ_MILLISECONDS): () => void {
    const timer = setInterval(() => void this.client.show().catch(() => undefined), interval);
    return () => clearInterval(timer);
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
