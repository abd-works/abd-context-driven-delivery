import type { EngineInterface } from 'claude-code'

/** The markdown file beside the mod that holds every word the queue sends, under the mod's folder. */
export const INSTRUCTIONS_FILE = 'hooks/queue/queue-instructions.md'

/** The robot brief beside it under the mod's folder: the standing rules and report form every robot reads once. */
export const ROBOT_BRIEF_FILE = 'hooks/queue/robot-brief.md'

/** What marks a section of the instructions file: its heading, the section's name. */
const SECTION_HEADING = /^## (.+)$/

/** A name in braces in a section's words, which the mod fills in as it sends: {chat}, {most robots at once}. */
const FILLED_NAME = /\{([a-z][a-z -]*)\}/g

/** The instructions file could not give the words the mod sends: it is missing a section, or a section names something
 * the mod does not fill in. The mod sends nothing in its place, since words made up here would drift from the file. */
export class QueueInstructionsUnreadable extends Error {
  constructor(reason: string) {
    super(`${INSTRUCTIONS_FILE}: ${reason}`)
    this.name = 'QueueInstructionsUnreadable'
  }
}

/**
 * The queue's instructions as the file holds them, each section by its heading. `of(name, filled)` answers a
 * section's words with each name in braces filled in, so every message the mod sends is written in the file, never in
 * the code.
 */
export class QueueInstructions {
  private readonly sections: Map<string, string>
  /** What the file held, as one short value, so the mod can tell the rules it gave a chat are still the file's. */
  readonly fingerprint: string

  constructor(markdown: string) {
    this.sections = sectionsOf(markdown)
    this.fingerprint = fingerprintOf([...this.sections].map(([name, words]) => `${name}\n${words}`).join('\n'))
  }

  of(name: string, filled: Record<string, string | number> = {}): string {
    const words = this.sections.get(name)
    if (words === undefined) {
      throw new QueueInstructionsUnreadable(`it has no section "## ${name}"`)
    }
    return words.replace(FILLED_NAME, (_, key: string) => {
      if (!(key in filled)) {
        throw new QueueInstructionsUnreadable(`its section "## ${name}" names {${key}}, which the mod does not fill in there`)
      }
      return String(filled[key])
    })
  }
}

/** A short value that changes whenever text changes (djb2). */
function fingerprintOf(text: string): string {
  let hash = 5381
  for (let place = 0; place < text.length; place++) {
    hash = ((hash << 5) + hash + text.charCodeAt(place)) | 0
  }
  return (hash >>> 0).toString(36)
}

/** Each section's words under its heading, its blank lines at either end taken off. */
function sectionsOf(markdown: string): Map<string, string> {
  const sections = new Map<string, string>()
  let name: string | undefined
  let lines: string[] = []
  for (const line of markdown.replace(/\r\n/g, '\n').split('\n')) {
    const heading = SECTION_HEADING.exec(line)
    if (!heading) {
      lines.push(line)
      continue
    }
    if (name !== undefined) sections.set(name, lines.join('\n').trim())
    name = heading[1]!.trim()
    lines = []
  }
  if (name !== undefined) sections.set(name, lines.join('\n').trim())
  return sections
}

/** The queue's instructions, read from the file beside the mod each time the mod sends, so a change to the file is sent
 * at once, without a reload. */
export async function queueInstructions($: EngineInterface): Promise<QueueInstructions> {
  const read = await $.fs.read(`${$.plugin.root}/${INSTRUCTIONS_FILE}`)
  if (typeof read !== 'string') {
    throw new QueueInstructionsUnreadable('it was read as bytes, not text')
  }
  return new QueueInstructions(read)
}
