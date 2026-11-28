import type { EngineInterface } from 'claude-code'

// Resolves to answer once milliseconds have passed on the engine's clock.
export function after<T>($: EngineInterface, milliseconds: number, answer: T): Promise<T> {
  return new Promise(resolve => $.clock.after(milliseconds, () => resolve(answer)))
}
