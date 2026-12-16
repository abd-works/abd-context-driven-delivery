import type { NodeSourceData } from '@cdd/harness/graph/graph'
import type { FileViolationData, RangeData, SessionFileData } from '@cdd/space/session/session'
import type { SourceRule } from '../source/SourceView'
import type { SourceCallout } from '../source/source-callouts'
import type { SourceLines } from '../source/source-folding'
import type { ViolationFocus } from '../graph/graph-selection'
import { saidBy } from './reason'

// The node type the source view is handed for a whole file, which it opens with every fold open.
const FILE_NODE = 'File'
const VIOLATING = 'violating'

const fileNameOf = (path: string): string => path.split('/').at(-1) ?? path

// The file session.file answered, as the page draws it: none is no file, a file missing a list it holds, as a cdd server
// lane older than the page answers it (one without callouts, say), holds none of that list, and anything that is not a
// file, such as the text or error a lane answers for a call it cannot run, is that call's failure, so the page shows it
// rather than drawing it as a file.
export function fileAnswered(answer: unknown): SessionFileData | null {
  if (answer === null || answer === undefined) return null
  const file = answer as Record<string, unknown>
  if (typeof answer !== 'object' || typeof file.path !== 'string' || typeof file.text !== 'string') throw new Error(`session.file answered no file: ${saidBy(answer)}`)
  const steps = listOf<Record<string, unknown>>(file.steps).map(step => ({ ...step, callouts: listOf(step.callouts) }))
  return {
    ...(file as SessionFileData),
    language: typeof file.language === 'string' ? file.language : '',
    rendered_form: typeof file.rendered_form === 'string' ? file.rendered_form : '',
    comments: listOf(file.comments),
    changes: listOf(file.changes),
    folds: listOf(file.folds),
    steps: steps as SessionFileData['steps'],
    callouts: listOf(file.callouts),
    reaches: listOf(file.reaches),
    violations: listOf(file.violations),
  }
}

const listOf = <Item>(list: unknown): Item[] => (Array.isArray(list) ? (list as Item[]) : [])

// How the graph explorer's source view reads a session's file: the whole file as one source, from its first line, so
// each line the editor shows is that line of the file, with what the session answered its lines open (reaches) and the
// members of the session's graph each opens as, in this file or another, none until the graph view read them; and the
// heading folds the session answered for a markdown file, by which the source view folds it.
export function sourceOf(file: SessionFileData, members: NodeSourceData[] = []): NodeSourceData {
  const lines = file.text.split('\n').length
  const headingFolds = file.folds.filter(fold => fold.kind === 'section').map(fold => ({ anchor: fold.name, start_line: fold.range.start_line, end_line: fold.range.end_line }))
  const node = { node_id: file.path, name: fileNameOf(file.path), type: FILE_NODE, type_label: FILE_NODE, practice: '', path: '', file_named_by_tools: '', source: { file: file.path, start_line: 1, end_line: lines } }
  return { node, owner: '', files: [file.path], text: file.text, members, heading_folds: headingFolds, reaches: file.reaches }
}

const HEADING = /^(#{1,6})\s/
const FENCE = /^\s*(`{3,}|~{3,})/

// Each heading's section of a markdown text, numbered from 1: from its heading through its last line with text before the
// next heading as high or higher, as Python's markdown reads it (harness/markdown HeadingSection). A # in a fenced block
// is no heading.
function sectionsOf(text: string): { start_line: number; end_line: number }[] {
  const lines = text.split(/\r?\n/)
  let fence = ''
  const headings = lines.flatMap((line, index) => {
    const marks = FENCE.exec(line)?.[1] ?? ''
    if (fence) {
      if (marks.startsWith(fence)) fence = ''
      return []
    }
    if (marks) fence = marks
    const level = HEADING.exec(line)?.[1]?.length
    return level ? [{ index, level }] : []
  })
  return headings.map(({ index, level }, at) => {
    let end = headings.slice(at + 1).find(next => next.level <= level)?.index ?? lines.length
    while (!lines[end - 1]?.trim()) end -= 1
    return { start_line: index + 1, end_line: end }
  })
}

// The whole part of its markdown file a node is written in: where the graph names an epic, a sub-epic or a story by its
// heading alone, everything below that heading up to the next as high or higher. A node whose lines start at no heading,
// or whose file changed since the graph read it, keeps the lines the graph names.
export function wholePartOf(source: NodeSourceData, file: SessionFileData | null): NodeSourceData {
  const lines = source.node.source
  if (!lines || file?.rendered_form !== 'markdown') return source
  const sections = sectionsOf(file.text)
  const own = sections.find(section => section.start_line === lines.start_line)
  if (!own || own.end_line <= lines.end_line) return source
  const part = file.text.split(/\r?\n/).slice(own.start_line - 1, own.end_line)
  if (part[0]?.trim() !== source.text?.split(/\r?\n/)[0]?.trim()) return source
  const folds = sections.filter(section => section.start_line >= own.start_line && section.end_line <= own.end_line && section.end_line > section.start_line)
  return { ...source, node: { ...source.node, source: { ...lines, end_line: own.end_line } }, text: part.join('\n'), heading_folds: folds.map(fold => ({ anchor: '', ...fold })) }
}

// A callout as session.file answers it since links to whole files and missing targets carry one; a cdd server lane
// older than the page answers neither link nor missing.
type LinkCallout = SessionFileData['callouts'][number] & { link?: string; missing?: string }

// What a link opens in place: the section or file it names, or, when that is not there, what is missing.
function linkCallout(callout: LinkCallout): SourceCallout {
  const { path, start_line: startLine, end_line: endLine, content } = callout.section
  const linked = { line: callout.line, title: callout.title, link: callout.link ?? '', path, startLine, endLine }
  return callout.missing ? { ...linked, id: `${path}:missing:${callout.link}`, kind: 'missing', text: callout.missing } : { ...linked, id: `${path}:${startLine}`, kind: 'section', text: content }
}

// What the file opens in place itself: each link to another file, the section or file it names under its line; and in a
// story test, what each step invokes and observes, on the line and under the title the session answered for it, so the
// code it reaches opens where the step reaches it.
export function calloutsOf(file: SessionFileData): SourceCallout[] {
  const sections = file.callouts.map(linkCallout)
  const steps = file.steps.flatMap(step => step.callouts.map(stepCallout))
  return [...sections, ...steps]
}

function stepCallout({ kind, line, title, target }: SessionFileData['steps'][number]['callouts'][number]): SourceCallout {
  const { node_id: id, source } = target.node
  return { id, kind, line, title, path: source?.file ?? '', startLine: source?.start_line ?? line, endLine: source?.end_line ?? line, text: target.text }
}

// The first lines of the members to fold as a code file opens with no node selected, so it reads as an outline of its
// classes: each block the session folds, an operation or property, that sits directly in a class it folds whole. A
// module's own functions, and a block inside another block, stay open; a file the session folds no class in folds none.
export function memberFoldLines(file: SessionFileData): number[] {
  const classes = file.folds.filter(fold => fold.kind === 'class').map(fold => fold.range)
  const blocks = file.folds.filter(fold => fold.kind === 'block').map(fold => fold.range)
  const holds = (outer: RangeData, inner: RangeData) => outer !== inner && outer.start_line <= inner.start_line && inner.end_line <= outer.end_line
  const members = blocks.filter(block => classes.some(holder => holds(holder, block)) && !blocks.some(outer => holds(outer, block)))
  return [...new Set(members.map(member => member.start_line))].sort((first, second) => first - second)
}

// The lines asked to show, such as the nodes selected in the graph view, each with the lines whose folds open to show
// it, read from the folds the session's graph gives the file (SessionFile.folds): its first line, which opens every
// fold around it; and, when the session folds nothing from that line, the first line of the fold that ends where it
// ends, or, with none, its last line. So a scenario of a Python story test, read from its decorator, opens the function
// the session folds below it, and a step, whose function the graph folds not at all, opens the function its last line
// sits in, while a class or a heading's section the session folds from its first line opens alone, its members folded.
export function unfoldedAround(file: SessionFileData, openAround: SourceLines[]): SourceLines[] {
  const ranges = file.folds.map(fold => fold.range)
  return openAround.map(lines => {
    if (lines.end <= lines.start || ranges.some(range => range.start_line === lines.start)) return { ...lines, unfold: [lines.start] }
    const below = ranges.find(range => range.start_line > lines.start && range.start_line <= lines.end && range.end_line === lines.end)
    return { ...lines, unfold: [lines.start, below ? below.start_line : lines.end] }
  })
}

// The line a link opens the file at for anchor, the name a markdown link gives a heading: the first line of the section
// the session folds under that name (session.file folds of kind section); 0, no line, for no anchor or one no section has.
export function headingLineOf(file: SessionFileData, anchor: string): number {
  if (!anchor) return 0
  return file.folds.find(fold => fold.kind === 'section' && fold.name === anchor)?.range.start_line ?? 0
}

// Whether the file is a story test whose steps reach code: its callouts are its steps' own, so a class it names, in a
// docstring or a step's code, opens nothing of its own.
export function isStoryTest(file: SessionFileData): boolean {
  return file.steps.length > 0
}

// Each rule broken in the file once, with every message it gives there.
export function rulesOf(file: SessionFileData): SourceRule[] {
  const names = [...new Set(file.violations.map(found => found.violation.rule))]
  return names.map(name => ({ name, status: VIOLATING, messages: file.violations.filter(found => found.violation.rule === name).map(found => found.violation.message) }))
}

// Every place the chosen rule is broken in the file, which the source view marks and offers Fix this one for, each with
// the comment Python wrote for it.
export function violationFocusOf(file: SessionFileData, rule: string): ViolationFocus | null {
  const found: FileViolationData[] = file.violations.filter(each => each.violation.rule === rule)
  if (!found.length) return null
  return { rule, places: found.map(each => ({ message: each.violation.message, startLine: each.range.start_line, endLine: each.range.end_line, correctionComment: each.correction_comment })) }
}

// The language Monaco colours the file as, from the session's answer.
export function monacoLanguageOf(file: SessionFileData): string {
  return file.language || 'plaintext'
}
