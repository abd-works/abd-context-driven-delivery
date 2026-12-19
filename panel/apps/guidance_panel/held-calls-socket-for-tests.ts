import type { HeldCallLetGo, HeldCallSent } from '@cdd/cdd-browser-api';

// The socket a page holds its calls that wait for news on (HeldCallsChannel), as the page's specs give it: each call it
// carries is fetched, as the page's server posts it to its own route, so a spec that answers the page's fetches answers
// its held calls too, and the page reaches them through its real channel.
class SocketThroughFetch {
  onopen: (() => void) | null = null;
  onmessage: ((event: { data: unknown }) => void) | null = null;
  onclose: (() => void) | null = null;
  private readonly out = new Map<number, AbortController>();

  constructor() {
    queueMicrotask(() => this.onopen?.());
  }

  send(text: string): void {
    const message = JSON.parse(text) as HeldCallSent | HeldCallLetGo;
    if ('letGo' in message) {
      this.out.get(message.id)?.abort();
      this.out.delete(message.id);
      return;
    }
    const letGo = new AbortController();
    this.out.set(message.id, letGo);
    void this.answered(message, letGo.signal).then(
      (answer) => {
        if (!letGo.signal.aborted) this.onmessage?.({ data: JSON.stringify(answer) });
      },
      () => undefined,
    );
  }

  close(): void {
    for (const letGo of this.out.values()) letGo.abort();
  }

  private async answered(call: HeldCallSent, signal: AbortSignal): Promise<unknown> {
    const response = await globalThis.fetch(call.path, { method: 'POST', headers: call.headers, body: call.body, signal });
    return { id: call.id, status: response.status, headers: Object.fromEntries(response.headers?.entries?.() ?? []), text: await response.text() };
  }
}

globalThis.WebSocket = SocketThroughFetch as unknown as typeof WebSocket;
