import { reasonOf } from '@cdd/cdd-page-failures';

/**
 * How every part of the panel makes a call: each failure told to the panel's error icon, and every view told once the call ends.
 */
export class PanelCalls {
  private readonly listeners = new Set<() => void>();

  // failed is told each failure, so the chat that opened the page hears of it.
  constructor(private readonly failed: (failure: string, context: string) => void) {}

  onChanged(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  // Each failure is told to failed, which puts it on the guidance panel's error icon; no view says it beside what it left
  // missing.
  async attempt(what: string, work: () => Promise<void>): Promise<boolean> {
    try {
      await work();
      return true;
    } catch (cause) {
      this.fail(what, cause);
      return false;
    } finally {
      this.changed();
    }
  }

  // Tells the failure of what was being done, cause, to the panel's error icon.
  fail(what: string, cause: unknown): void {
    this.failed(`${what} failed: ${reasonOf(cause)}`, `${what} in the guidance panel`);
  }

  changed(): void {
    for (const listener of this.listeners) listener();
  }
}
