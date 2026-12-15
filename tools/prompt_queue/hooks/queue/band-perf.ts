import type { EngineInterface } from 'claude-code'

/**
 * How long the band takes, as the person sees it on the desktop: each press from the moment the engine raises it to the
 * moment its handler returns, with every engine call timed on the way (a state write, a cdd server call, a view switch),
 * and each draw after it, with how long it read its state, how long it built its tree, how many elements the tree holds,
 * and how long after the press it finished. The test kit draws without the desktop's own work, so only this log shows
 * where a slow press spends its time. Kept in memory and written whole to queue-band-perf.log in the cdd folder of the
 * person's home, a second after the last line, as the engine gives a mod no way to append to a file.
 *
 * Off unless the chat starts with CDD_QUEUE_BAND_PERF=1 in its environment: switched off, no press, write or draw is
 * timed and no file is written, so the band does no work for a log nobody reads.
 */


/** The file the timings go to, under the person's home. */
export const PERF_LOG = '.cdd/queue-band-perf.log'
/** How many lines the log keeps: the newest, so it stays small however long the chat runs. */
const KEPT_LINES = 600
/** How long after the last line the log is written, so a burst of draws writes the file once. */
const WRITE_AFTER_MS = 1_000
/** How long after a press its draws are still counted as that press's. */
const PRESS_WINDOW_MS = 30_000

type Press = { element: string; at: number; marks: string[]; draws: number }

/** One timed stretch: a name and the milliseconds it took. */
export type Timing = { name: string; ms: number }

/** The presses and draws timed so far, and the log's lines not yet written; one for the process, as presses and draws
 * come from one module. Its operations take no engine: the plain functions below make the engine's calls. */
class BandTimings {
  private press: Press | undefined
  private lines: string[] = []
  private draws = 0
  private writes: Record<string, number> = {}
  isWriteDue = false
  /** Whether the timing log is on: set from CDD_QUEUE_BAND_PERF as the chat starts, and off until then. */
  isOn = false

  /** A state write: counted by its value until the next draw, which names the writes that drew it again. */
  wrote(key: string): void {
    if (!this.isOn) return
    this.writes[key] = (this.writes[key] ?? 0) + 1
  }

  /** A press the engine raised on element: its time starts now, and the marks and draws after it are counted as its. */
  pressStarted(element: string): void {
    if (!this.isOn) return
    this.press = { element, at: Date.now(), marks: [], draws: 0 }
  }

  /** The line for the press on element whose handler just returned: how long it took and every engine call on the way. */
  pressLine(element: string): string | undefined {
    const press = this.press
    if (press?.element !== element) return undefined
    return `press ${element} handler=${Date.now() - press.at}ms${press.marks.length > 0 ? ` | ${press.marks.join(', ')}` : ''}`
  }

  /** One engine call of the press under way, such as a state write or a cdd server call, and how long it took. */
  mark(name: string, ms: number): void {
    if (this.press === undefined || Date.now() - this.press.at > PRESS_WINDOW_MS) return
    this.press.marks.push(`${name} ${ms}ms`)
  }

  /** Time work as one mark of the press under way. */
  async timed<T>(name: string, work: () => Promise<T>): Promise<T> {
    if (!this.isOn) return work()
    const at = Date.now()
    try {
      return await work()
    } finally {
      this.mark(name, Date.now() - at)
    }
  }

  /** The line for a draw that finished: how long it read and built, its elements, and how long after the press. */
  drawLine(timings: Timing[], tree: unknown): string {
    this.draws += 1
    const press = this.press
    const isAfterPress = press !== undefined && Date.now() - press.at <= PRESS_WINDOW_MS
    if (isAfterPress) press.draws += 1
    const since = isAfterPress ? ` | ${press.element} +${Date.now() - press.at}ms draw ${press.draws}` : ''
    const writes = Object.entries(this.writes).map(([key, count]) => (count > 1 ? `${key}x${count}` : key)).join(',')
    this.writes = {}
    return `draw ${this.draws} ${timings.map(timing => `${timing.name}=${timing.ms}ms`).join(' ')} elements=${elementsIn(tree)} after=${writes || 'none'}${since}`
  }

  /** Keep line, the newest KEPT_LINES only; answers whether the log is to be written, once for a burst of lines. */
  add(line: string): boolean {
    this.lines.push(`${new Date().toISOString()} ${line}`)
    if (this.lines.length > KEPT_LINES) this.lines.splice(0, this.lines.length - KEPT_LINES)
    if (this.isWriteDue) return false
    this.isWriteDue = true
    return true
  }

  /** The whole log as it is to be written. */
  text(): string {
    this.isWriteDue = false
    return `${this.lines.join('\n')}\n`
  }
}

/** The band's timings. */
export const BAND_PERF = new BandTimings()

/** Switch the timing log on when the chat's environment sets CDD_QUEUE_BAND_PERF to 1, and off otherwise; the engine
 * takes the variable's name only as written in the call. */
export async function switchPerfLog($: EngineInterface): Promise<void> {
  try {
    BAND_PERF.isOn = (await $.env.get('CDD_QUEUE_BAND_PERF')) === '1'
  } catch {
    BAND_PERF.isOn = false
  }
}

/** The press on element ended: its line goes into the log. */
export function notePressEnded($: EngineInterface, element: string): void {
  if (!BAND_PERF.isOn) return
  const line = BAND_PERF.pressLine(element)
  if (line !== undefined) keepLine($, line)
}

/** A move of the band's window or of its focus ring, as line: it goes into the log, so one run on the desktop shows which
 * of them the desktop's own scrolling raises. */
export function noteBandMove($: EngineInterface, line: string): void {
  if (!BAND_PERF.isOn) return
  keepLine($, line)
}

/** A draw finished: its line goes into the log. */
export function noteDrawn($: EngineInterface, timings: Timing[], tree: unknown): void {
  if (!BAND_PERF.isOn) return
  keepLine($, BAND_PERF.drawLine(timings, tree))
}

function keepLine($: EngineInterface, line: string): void {
  if (!BAND_PERF.add(line)) return
  try {
    $.clock.after(WRITE_AFTER_MS, () => void writeLog($))
  } catch {
    // A test's engine that keeps no clock writes no log; the band draws the same.
    BAND_PERF.isWriteDue = false
  }
}

async function writeLog($: EngineInterface): Promise<void> {
  const text = BAND_PERF.text()
  try {
    const home = (await $.env.get('USERPROFILE')) ?? (await $.env.get('HOME'))
    if (home === undefined) return
    await $.fs.write(`${home.split('\\').join('/')}/${PERF_LOG}`, text)
  } catch {
    // A log that cannot be written leaves the band as it is: timing never stops a press or a draw.
  }
}

/** How many elements a drawn tree holds, each Box, Text and Button one. */
export function elementsIn(node: unknown): number {
  if (node === null || typeof node !== 'object') return 0
  if (Array.isArray(node)) return node.reduce((count: number, child) => count + elementsIn(child), 0)
  const element = node as { children?: unknown; props?: { children?: unknown } }
  return 1 + elementsIn(element.children ?? element.props?.children)
}

