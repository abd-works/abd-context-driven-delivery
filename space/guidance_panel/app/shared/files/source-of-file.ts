import type { NodeSourceData } from '@cdd/harness/graph/graph'
import type { FileViolationData, SessionFileData } from '@cdd/space/session/session'
import type { SourceRule } from '../source/SourceView'
import type { SourceCallout } from '../source/source-callouts'
import type { SourceLines } from '../source/source-folding'
import type { ViolationFocus } from '../graph/graph-selection'

// The node type the source view is handed for a whole file, which it opens with every fold open.
const FILE_NODE = 'File'
const VIOLATING = 'violating'

const fileNameOf = (path: string): string => path.split('/').at(-1) ?? path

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

// The whole part of its markdown file a node is written in: where the graph names an epic, a sub-epic or a story by its
// heading alone, everything below that heading up to the next as high or higher, as the session reads each heading's
// section (SessionFile.sections). A node whose lines start at no heading,
// or whose file changed since the graph read it, keeps the lines the graph names.
export function wholePartOf(source: NodeSourceData, file: SessionFileData | null): NodeSourceData {
  const lines = source.node.source
  if (!lines || file?.rendered_form !== 'markdown') return source
  const sections = file.sections.map(section => ({ anchor: section.name, start_line: section.range.start_line, end_line: section.range.end_line }))
  const own = sections.find(section => section.start_line === lines.start_line)
  if (!own || own.end_line <= lines.end_line) return source
  const part = file.text.split(/\r?\n/).slice(own.start_line - 1, own.end_line)
  if (part[0]?.trim() !== source.text?.split(/\r?\n/)[0]?.trim()) return source
  const folds = sections.filter(section => section.start_line >= own.start_line && section.end_line <= own.end_line && section.end_line > section.start_line)
  return { ...source, node: { ...source.node, source: { ...lines, end_line: own.end_line } }, text: part.join('\n'), heading_folds: folds }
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
