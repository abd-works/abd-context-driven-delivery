import { HeldCall } from '@cdd/cdd-browser-api';
import { FixSendingClientGenerated } from '../../../space/session/web/generated/fix-sending';

import type { PageApi } from '@cdd/cdd-page-api';
import type { PanelCalls } from './panel-calls';

const WAITING = 'Waiting on where messages go';

/**
 * Where every window's messages go, as the panel reads and changes it: the chat chosen and Send directly.
 */
export class PanelFixSending {
  // Where every window's messages go: the chat chosen and Send directly, which the panes send through too.
  readonly client: FixSendingClientGenerated;
  // While watched, the one call held open on where messages go (fix-sending.show_after), answered as soon as it changes.
  private waits: HeldCall | null = null;

  constructor(
    api: PageApi,
    private readonly calls: PanelCalls,
  ) {
    this.client = new FixSendingClientGenerated(api);
  }

  // Where every window's messages go; the chat that opened the page, the one its address names, is chosen for them while
  // no chat is chosen yet (FixSending.open_from).
  async read(openedFrom: string = ''): Promise<boolean> {
    const isRead = await this.calls.attempt('Reading where messages go', async () => void (openedFrom ? await this.client.openFrom(openedFrom) : await this.client.show()));
    this.waits?.hold();
    return isRead;
  }

  // Holds one call open on where messages go while the page is open and has read it, so a chat that checks in, starts or
  // ends a turn, or is chosen in another window or the CDD Kanban shows in the panel as soon as the server answers it:
  // the next is held once each answers, after longer waits when one fails, and none while the page is hidden (HeldCall);
  // never a read on a timer. Answers how to stop, which lets go of the call held.
  watch(): () => void {
    const waits = (this.waits = new HeldCall((signal) => this.client.showAfter(this.client.version, undefined, signal), () => this.client.isRead, {
      failed: (cause) => this.calls.fail(WAITING, cause),
      missing: () => this.calls.fail(WAITING, new Error('the cdd server answered it with nothing, as one without that wait does, so a chat chosen in another window shows here only once the page opens again')),
    }));
    waits.hold();
    return () => {
      waits.stop();
      if (this.waits === waits) this.waits = null;
    };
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
