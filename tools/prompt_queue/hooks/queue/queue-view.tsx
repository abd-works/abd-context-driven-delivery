import type { EngineInterface, RenderChildren, RenderInput, RenderSurface } from 'claude-code'

import {
  flushQueue,
  flushRobot,
  editPrompt,
  movePrompt,
  removePrompt,
  sendNow,
  queueDraft,
  togglePlaying,
  toggleQueueOn,
  toggleExpanded,
  toggleSubAgentMode,
  toggleAgentQueue,
  robotPromptsOf,
  agentNameOf,
  addStep,
  moveStep,
  removeStep,
  pointerOf,
  sendStepNow,
  editStep,
  editTopic,
  editRobotName,
  typeEdit,
  saveEdit,
  cancelEdit,
  EDIT_BOX,
  movePointerUp,
  cardBeforePointer,
  movePointerDown,
  moveStepPointerUp,
  moveStepPointerDown,
  reviewStepDone,
  copyQuestion,
  answerDecision,
  splitGoal,
  hasInterruptionsToDo,
  toggleDoneSteps,
  toggleSelected,
  toggleChatChoices,
  sendSelectedToChat,
  toggleFullRunForm,
  toggleFullRunTier,
  askFullRun,
  toggleCardOpen,
  toggleDecisionOpen,
  toggleOutstandingDecisionOpen,
  chooseToolbarLine,
  toggleOutstandingDecisions,
  decisionKey,
  FULL_RUN_TIERS,
  type QueueState,
} from './prompt-queue'
import type { InPlaceEdit, PromptStep, QueuedPrompt, SubAgentTask, WaitingDecision } from '../../types'
import { progressOf } from './plan-steps'
import { canvasHowTo, questionParts, titleEndIn, type QuestionPart } from './decision-links'
import { StepToolView } from './step-tool-view'
import { RobotBriefView } from './brief-view'
import type { RobotBriefClient } from './brief-client'
import {
  ADD_SVG,
  FLUSH_SVG,
  FULL_RUN_SVG,
  IconButtonView,
  PENCIL_SVG,
  TipView,
  TipLabelView,
  LOOK,
  PAUSE_SVG,
  PLAY_SVG,
  POWER_SVG,
  SEND_TO_CHAT_SVG,
  stackSvgOf,
  SUB_AGENTS_SVG,
  type Icon,
  type RobotKind,
  robotOfKindSvgOf,
  IDLE_GREY,
  type RobotStanding,
} from './icon-button-view'

type AbovePromptEvent = RenderInput<'AbovePrompt'>

/**
 * The columns kept for + while it is hidden, so revealing it changes no size and the stack image stays where it is:
 * a revealed Box that resized the row made the stack image vanish on the desktop.
 */
const ADD_COLUMNS = 3

/** The one grid every line of the band follows: a marker column, ▸ or ▾, then the text column. A line's children are
 * indented by the marker column, so a child's marker sits in its parent's text column: robot, card and decision at three
 * fixed indents, in the Outstanding decisions box too. */
const MARKER_COLUMNS = 2

/** The width of a card's step count, 3/4 or 10/12, or its + while it has no steps: fixed, so every title starts at one x. */
const COUNT_COLUMNS = 5

/** A card's lead, before its title: its ▸ or ▾, the gap, and its step count. */
const LEAD_COLUMNS = MARKER_COLUMNS + 1 + COUNT_COLUMNS

/** How far what an opened title shows under it, a card's text, steps and decisions or a decision's question, stands in
 * from the title's first letter: a little, so the title reads as the head of what is under it. */
const BODY_INDENT = 2

/** The width of the controls box that ends every card and decision line, in cells: its … at the box's left edge, then
 * a decision's ⧉ and ✓, or a card's ☑ and 📎. Each line's title box grows to fill the line up to it, so every … stands
 * at the line's right edge less this width, one x for every card and decision however deep it stands. */
const CONTROLS_COLUMNS = 10

/** The most columns of a title the band keeps, cut at a word with one … past it; the title box cuts it again where the
 * band is narrower. */
const TITLE_SHOWN_COLUMNS = 120

/** The faint tint a line takes while the pointer is over it: the band's only feedback on a line, no box around it. */
const HOVER_TINT = '#2A2A30'

/** The columns the card's ☐ ↵ ✎ ↑ ↓ ✕ bar takes: it floats over the card's right end, this far left of its right edge. */
const CARD_BAR_COLUMNS = 27

/** The columns split adds to the card's bar, on a card whose goal holds an interruption still to do. */
const SPLIT_BUTTON_COLUMNS = 4

/** How many finished steps a card holds before they fold into one line, so a goal that gathered many shows its work to do. */
const FOLD_DONE_STEPS_FROM = 3

/** The mark before a step for where it stands: done, being worked, or not started. */
const STEP_MARK = { done: '✓', in_progress: '●', pending: '○' } as const



/**
 * Its own box above the chat bar. At rest it shows only the stack image, the count drawn on it, and the pointer over
 * the box reveals + beside it; the stack image opens the queue as a stack of task cards with the other controls. The
 * controls sit at the bottom, next to the chat bar, and the cards open above them, so no button moves as it opens.
 */
export function QueueView($: EngineInterface, e: AbovePromptEvent, queueState: QueueState, brief: RobotBriefClient) {
  const elements = $.ui.resolve(e)
  const { Box, Text } = elements
  const state: DrawnQueue = { ...queueState, corner: new CornerToolbar(queueState.toolbarLine) }
  const { queue } = state
  if (!state.isOn) {
    return (
      <Box key="prompt-queue" flexDirection="row" alignSelf="flex-start" paddingX={1}>
        {IconButtonView(elements, powerIcon(state), () => toggleQueueOn($))}
      </Box>
    )
  }

  return (
    <Box key="prompt-queue" position="relative" flexDirection="column" rowGap="sm" alignSelf="flex-start"
      paddingX={1} width={state.isExpanded ? '100%' : undefined}>
      {state.isExpanded && state.waitingDecisions.length > 0 && OutstandingDecisionsView($, e, state)}
      {state.isExpanded && (state.isSubAgentMode && state.tasks.length > 0 ? AgentColumnsView($, e, state) : QueueListView($, e, state))}
      {state.isExpanded && AnsweredDecisionsView($, e, state)}
      {state.notice !== '' && <Text color="warning">{state.notice}</Text>}
      {state.isExpanded && state.chatChoices !== null && ChatChoicesView($, e, state)}
      {state.isExpanded && state.fullRunTiers !== null && FullRunFormView($, e, state.fullRunTiers)}
      <Box key="queue-buttons" flexDirection="row" gap={1}>
        {IconButtonView(elements, powerIcon(state), () => toggleQueueOn($))}
        {IconButtonView(elements, stackIcon(state), () => toggleExpanded($))}
        <Box width={ADD_COLUMNS}>
          {state.isExpanded
            ? IconButtonView(elements, ADD_ICON, () => queueDraft($))
            : <Box position="absolute" bottom={0} left={0} display="none" hover={{ display: 'flex' }}>{IconButtonView(elements, ADD_ICON, () => queueDraft($))}</Box>}
        </Box>
        {state.isExpanded && IconButtonView(elements, playIcon(state), () => togglePlaying($))}
        {state.isExpanded && IconButtonView(elements, subAgentsIcon(state), () => toggleSubAgentMode($))}
        {state.isExpanded && state.selected.length > 0 && IconButtonView(elements, sendToChatIcon(state), () => toggleChatChoices($))}
        {state.isExpanded && IconButtonView(elements, fullRunIcon(state), () => toggleFullRunForm($))}
        {state.isExpanded && IconButtonView(elements, FLUSH_ICON, () => flushQueue($))}
        {state.isExpanded && RobotBriefView($, e, brief)}
      </Box>
      {state.isExpanded && CornerToolbarView($, e, state.corner)}
    </Box>
  )
}

/** On while the queue is on: the icon says what a press does next. */
function powerIcon(state: DrawnQueue): Icon {
  return state.isOn
    ? { key: 'queue-power', svg: POWER_SVG, glyph: '⏻', tip: 'Stop', isOn: true }
    : { key: 'queue-power', svg: POWER_SVG, glyph: '⏻', tip: 'Start' }
}

function stackIcon(state: DrawnQueue): Icon {
  const tip = state.isExpanded ? 'Collapse' : 'Open'
  return { key: 'queue-stack', svg: stackSvgOf(state.queue.size), glyph: `≡${state.queue.size}`, tip, isOn: state.isExpanded }
}

/** Play while paused, pause while playing: the icon shows what a press does next. */
function playIcon(state: DrawnQueue): Icon {
  return state.isPlaying
    ? { key: 'queue-play', svg: PAUSE_SVG, glyph: '‖', tip: 'Pause', isOn: true }
    : { key: 'queue-play', svg: PLAY_SVG, glyph: '▶', tip: 'Play' }
}

function subAgentsIcon(state: DrawnQueue): Icon {
  return { key: 'queue-sub-agents', svg: SUB_AGENTS_SVG, glyph: '⑂', tip: 'Robots', isOn: state.isSubAgentMode }
}

function sendToChatIcon(state: DrawnQueue): Icon {
  const count = state.selected.length
  return { key: 'queue-send-to-chat', svg: SEND_TO_CHAT_SVG, glyph: `⇢${count}`, tip: 'Send', isOn: state.chatChoices !== null }
}

/** The chats the selected cards may go to, one button each by the name the app shows for it; picking one sends them. */
function ChatChoicesView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue) {
  const { Box, Button, Text } = $.ui.resolve(e)
  const chats = state.chatChoices ?? []

  return (
    <Box key="chat-choices" flexDirection="row" flexWrap="wrap" gap={1} alignItems="center">
      <Text color={LOOK.muted}>{chats.length > 0 ? `Send ${state.selected.length} cards to:` : 'No other chat is connected to send the cards to'}</Text>
      {chats.map(chat => <Button key={`send-to-chat-${chat.id}`} label={chat.name} onPress={() => sendSelectedToChat($, chat.id)} />)}
    </Box>
  )
}

function fullRunIcon(state: DrawnQueue): Icon {
  return { key: 'queue-full-run', svg: FULL_RUN_SVG, glyph: '☰', tip: 'Run', isOn: state.fullRunTiers !== null }
}

/** The full-run form: a toggle for each tier, on until pressed off, and Ask, which asks the lead for the tiers on; with
 * every tier off there is nothing to ask, so Ask is not shown. */
function FullRunFormView($: EngineInterface, e: AbovePromptEvent, tiers: string[]) {
  const elements = $.ui.resolve(e)
  const { Box, Button, Text } = elements

  return (
    <Box key="full-run-form" flexDirection="row" flexWrap="wrap" gap={1} alignItems="center">
      <Text color={LOOK.muted}>Full run of:</Text>
      {FULL_RUN_TIERS.map(tier => TipView(elements, `full-run-tier-${tier}`, tiers.includes(tier) ? 'Exclude' : 'Include',
        <Button key={`full-run-tier-${tier}`} label={`${tiers.includes(tier) ? '☑' : '☐'} ${tier}`} onPress={() => toggleFullRunTier($, tier)} />))}
      {tiers.length > 0 && TipView(elements, 'full-run-ask', 'Ask',
        <Button key="full-run-ask" label="Ask the lead" onPress={() => askFullRun($)} />)}
    </Box>
  )
}

const ADD_ICON: Icon = { key: 'queue-add', svg: ADD_SVG, glyph: '+', tip: 'Add' }
const FLUSH_ICON: Icon = { key: 'queue-flush', svg: FLUSH_SVG, glyph: '⇣', tip: 'Flush' }

/**
 * The open queue, one line per task, each drawn as the chat's own rounded buttons are, the session name's among them,
 * so a card is one line tall with round ends. Pressing a card edits it; the pointer over it reveals its edit, move
 * and remove buttons. A card the agent is working on is drawn bright, one whose steps are all done dim, and a card with
 * steps shows how many are done, which opens them under it.
 */
function QueueListView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue) {
  const { Box, Text } = $.ui.resolve(e)
  if (state.queue.isEmpty && state.doneLeftOut === 0) {
    return null
  }

  return (
    <Box key="queue-list" flexDirection="column" rowGap="sm" width="100%">
      {state.doneLeftOut > 0 && <Text key="done-left-out" color={LOOK.muted}>{doneLeftOutLine(state.doneLeftOut)}</Text>}
      {!state.queue.isEmpty && CardsView($, e, state, state.queue.prompts)}
    </Box>
  )
}

/** The line above the cards that counts the older done cards the cdd server left out of its answer. */
export function doneLeftOutLine(count: number): string {
  return `${count} older done ${count === 1 ? 'card' : 'cards'} not shown`
}

/** A stack of the queue's cards, each with its body under it in its text column: once the card is opened, its whole
 * text and its steps, the done ones folded first; and, opened or folded, its decisions last, so a folded card shows its
 * title line and its decisions' title lines alone. A card keeps its place in the
 * whole queue, so its ↑ and ↓ move it there. The current card is the first waiting to be done, or the last when none
 * waits; its ▲ shows only while the card just before the pointer is done, and opens that card again. */
function CardsView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue, prompts: QueuedPrompt[]) {
  const { Box } = $.ui.resolve(e)
  const all = state.queue.prompts
  const pointer = pointerOf(prompts)
  const isAllDone = pointer === prompts.length
  const current = isAllDone ? prompts.length - 1 : pointer
  const arrowsOf = (prompt: QueuedPrompt) =>
    PointerArrowsView($, e, cardBeforePointer(prompts) ? `pointer-up-${prompt.id}` : '', isAllDone ? '' : `pointer-down-${prompt.id}`, () => movePointerUp($, prompts), () => movePointerDown($, prompts))

  return (
    <Box flexDirection="column" rowGap="sm" width="100%">
      {prompts.map((prompt, place) =>
        CardView($, e, state, prompt, all.indexOf(prompt), neighboursOf(all, prompts, place), place === current ? arrowsOf(prompt) : null))}
    </Box>
  )
}

/** The pointer's ▲ and ▼ for the card or step it stands on, as buttons the line's toolbar holds beside its own: none
 * when the pointer can move neither way, so no empty bar is ever drawn. */
function PointerArrowsView($: EngineInterface, e: AbovePromptEvent, upKey: string, downKey: string, onUp: () => void, onDown: () => void = () => {}, tips: ArrowTips = CARD_ARROW_TIPS): RenderChildren[] {
  const elements = $.ui.resolve(e)
  const { Button } = elements

  return [
    ...(upKey !== '' ? [TipView(elements, upKey, tips.up, <Button key={upKey} label="▲" onPress={onUp} />)] : []),
    ...(downKey !== '' ? [TipView(elements, downKey, tips.down, <Button key={downKey} label="▼" onPress={onDown} />)] : []),
  ]
}

/** What the pointer's ▲ and ▼ say they do, on a card and on a step. */
type ArrowTips = { up: string; down: string }
const CARD_ARROW_TIPS: ArrowTips = { up: 'Open the card before again', down: 'Mark done, go to the next card' }
const STEP_ARROW_TIPS: ArrowTips = { up: 'Work the step before again', down: 'Mark done, go to the next step' }

/** The band's one toolbar, fixed in its top-right corner, horizontal: the buttons of the line last chosen by a press on
 * it, after a few words of that line's title, so it says which line it acts on. It stays on that line however the
 * pointer moves, until another line is chosen, and lies over the band, laid out apart from it, so no line ever moves,
 * reflows or changes height. The engine's hover runs no hook and takes no delay, so it follows a press, not the pointer.
 * Each line offers its buttons as it is drawn; the band draws the toolbar last, from what the chosen line offered. */
class CornerToolbar {
  title = ''
  buttons: RenderChildren[] = []

  constructor(readonly line: string) {}

  /** A line's title and buttons, kept when that line is the chosen one; a line may offer more buttons after its own,
   * as a card's steps offer the step pointer's ▲ at their end. */
  offer(line: string, title: string, buttons: RenderChildren[]): void {
    if (line !== this.line) return
    if (title !== '') this.title = title
    this.buttons.push(...buttons)
  }

  isChosen(line: string): boolean {
    return line === this.line
  }
}

/** The state a draw of the band reads: the queue's, and the corner toolbar its lines offer their buttons to. */
type DrawnQueue = QueueState & { readonly corner: CornerToolbar }

/** The words of a chosen line's title the corner toolbar shows before its buttons. */
const CORNER_TITLE_COLUMNS = 28

/** The line a card's toolbar belongs to, and one of its steps', by number. */
function cardLine(id: string): string {
  return `card:${id}`
}

function stepLine(id: string, number: number): string {
  return `step:${id}:${number}`
}

function CornerToolbarView($: EngineInterface, e: AbovePromptEvent, corner: CornerToolbar) {
  const { Box, Text } = $.ui.resolve(e)
  if (corner.buttons.length === 0) return null
  return (
    <Box position="absolute" top={0} right={1}>
      <Box key="corner-toolbar" flexDirection="row" alignItems="center" gap={1}
        backgroundColor={LOOK.popover} borderStyle="round" borderColor={LOOK.popover} paddingX="xs">
        <Text key="corner-toolbar-line" dimColor>{cutAtWord(corner.title, CORNER_TITLE_COLUMNS)}</Text>
        {corner.buttons}
      </Box>
    </Box>
  )
}

/** Where a card's ↑ and ↓ move it in the whole queue: to the place of the card above or below it among the cards
 * shown with it, so in a robot's queue it passes over another robot's cards between; -1 where there is none. */
type Neighbours = { above: number; below: number }

function neighboursOf(all: QueuedPrompt[], shown: QueuedPrompt[], place: number): Neighbours {
  const placeOf = (other: QueuedPrompt | undefined) => (other ? all.indexOf(other) : -1)
  return { above: placeOf(shown[place - 1]), below: placeOf(shown[place + 1]) }
}

/** One card, the same in the single queue and in a robot's queue: its lead, ▸ and its steps' count, 3/5, or + to add
 * one, then a column holding its title line and, under the title, what it shows. The title line holds the title, bold,
 * then …; the card worked next, where the queue's pointer stands, has its title in the band's orange; a done card is
 * dim. Its text and steps stand in that same column, BODY_INDENT past the title's first letter, and its decisions at the
 * title's own left edge, so they line up with the title however wide the lead draws. ▸, the count and the title open or fold the card; a press on the title
 * also chooses it for the band's corner toolbar, which then holds the pointer's ▲ ▼ and the card's own buttons. The
 * pointer over the lead or the title line tints both; the chosen card's stay tinted. */
function CardView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue, prompt: QueuedPrompt, index: number, neighbours: Neighbours, pointer: RenderChildren[] | null) {
  const elements = $.ui.resolve(e)
  const { Box, Text } = elements
  const isEditing = state.editing?.target === 'card' && state.editing.item === prompt.id
  const title = shownTitleOf(titleOf(prompt))
  const line = cardLine(prompt.id)
  if (!isEditing) state.corner.offer(line, title, [...(pointer ?? []), ...CardButtonsView($, e, prompt, index, neighbours, state.selected.includes(prompt.id))])
  const tint = state.corner.isChosen(line) ? HOVER_TINT : undefined
  const lit = { scope: `card-line-${prompt.id}`, backgroundColor: HOVER_TINT }
  const isShowingSteps = (prompt.is_open && (prompt.steps ?? []).length > 0) || isAddingStepTo(state.editing, prompt)
  const decisions = state.waitingDecisions.filter(decision => decision.item === prompt.id)

  return (
    <Box key={`card-${prompt.id}`} flexDirection="row" alignItems="flex-start" gap={1} width="100%" paddingBottom={prompt.is_open ? 1 : 0}>
      <Box key={`card-lead-${prompt.id}`} width={LEAD_COLUMNS} flexShrink={0} flexDirection="row" alignItems="center" gap={1} backgroundColor={tint} hover={lit}>
        {MarkerView($, e, `card-marker-${prompt.id}`, Boolean(prompt.is_open), () => toggleCardOpen($, prompt))}
        {StepCountView($, e, prompt)}
      </Box>
      <Box key={`card-column-${prompt.id}`} flexDirection="column" flexGrow={1} flexShrink={1} minWidth={0} rowGap="sm">
        <Box key={`card-row-${prompt.id}`} flexDirection="row" alignItems="center" gap={1} width="100%" backgroundColor={tint} hover={lit}>
          {isEditing
            ? EditBoxView($, e, state.editing!)
            : <Box key={`card-title-box-${prompt.id}`} flexGrow={1} flexShrink={1} minWidth={0}>
                {PressedWordsView($, e, `card-title-${prompt.id}`, title,
                  <Text bold wrap="truncate-end" color={pointer !== null ? LOOK.accent : undefined} dimColor={Boolean(prompt.is_done)}>{title}</Text>,
                  () => Promise.all([chooseToolbarLine($, line), toggleCardOpen($, prompt)]))}
              </Box>}
          {!isEditing && ControlsView($, e, `card-controls-${prompt.id}`, [
            QuietButtonView(elements, `card-more-${prompt.id}`, '…', 'Edit card', () => editPrompt($, prompt)),
            state.selected.includes(prompt.id) && <Box key={`selected-${prompt.id}`} flexShrink={0}><Text>☑</Text></Box>,
            (prompt.attachments ?? []).length > 0 && <Text key={`attached-${prompt.id}`} dimColor>{`📎${prompt.attachments!.length}`}</Text>,
          ])}
        </Box>
        {(prompt.is_open || isShowingSteps || decisions.length > 0) && (
          <Box key={`card-body-${prompt.id}`} flexDirection="column" width="100%" rowGap="sm">
            {(prompt.is_open || isShowingSteps) && (
              <Box key={`card-words-${prompt.id}`} flexDirection="column" width="100%" rowGap="sm" paddingLeft={BODY_INDENT} paddingRight={CONTROLS_COLUMNS}>
                {prompt.is_open && CardTextView($, e, state, prompt)}
                {isShowingSteps && StepsView($, e, state, prompt)}
              </Box>
            )}
            {decisions.map(decision => DecisionView($, e, state, decision, 'card'))}
          </Box>
        )}
      </Box>
    </Box>
  )
}

/** A card's step count in its lead, in a box of one width, so every title starts at one x: 3/4, dim, a press on it
 * opening or folding the card's steps, with a tip that says it in words; + to add a step while the card has none. */
function StepCountView($: EngineInterface, e: AbovePromptEvent, prompt: QueuedPrompt) {
  const elements = $.ui.resolve(e)
  const { Box } = elements
  const steps = prompt.steps ?? []
  const shown = prompt.is_open ? 'hide the steps' : 'show the steps'
  return (
    <Box key={`steps-box-${prompt.id}`} width={COUNT_COLUMNS} flexShrink={0}>
      {steps.length > 0
        ? QuietButtonView(elements, `steps-${prompt.id}`, progressOf(steps), `${stepsDoneTipOf(steps)} — ${shown}`, () => toggleCardOpen($, prompt))
        : QuietButtonView(elements, `steps-${prompt.id}`, '+', 'Add a step', () => addStep($, prompt))}
    </Box>
  )
}

/** What sits under a line, in that line's text column: an empty box as wide as the line's marker column, the same gap
 * the line keeps after its marker, then the children, so their first letter, and every wrapped line, stands under the
 * line's title's first letter by the same layout the title line uses. */
function IndentView($: EngineInterface, e: AbovePromptEvent, key: string, children: RenderChildren[], rightMargin = 0) {
  const { Box } = $.ui.resolve(e)
  return (
    <Box key={key} flexDirection="row" width="100%" gap={1}>
      <Box width={MARKER_COLUMNS} flexShrink={0} />
      <Box flexDirection="column" flexGrow={1} flexShrink={1} minWidth={0} rowGap="sm" paddingRight={rightMargin}>{children}</Box>
    </Box>
  )
}

/** A line's ▸, ▾ while open, in the marker column: a press on it folds or unfolds the line as a press on its title does. */
function MarkerView($: EngineInterface, e: AbovePromptEvent, key: string, isOpen: boolean, onPress: () => void) {
  const { Box, Button } = $.ui.resolve(e)
  const marker = isOpen ? '▾' : '▸'
  return (
    <Box key={`${key}-box`} width={MARKER_COLUMNS} flexShrink={0}>
      <Button key={key} plain dimColor label={marker} onPress={onPress} />
    </Box>
  )
}

/** A line's controls, in a box of one width at the line's right end, in one order on every line: …, then ⧉ and ✓ or ☑
 * and 📎, so the … of every line stands at one x. In the Outstanding box, which is narrower by its border, the box is
 * that width at least and grows to its controls, taking the room from the title, so the last control stays inside the
 * border: staying inside it comes before lining up with the cards. */
function ControlsView($: EngineInterface, e: AbovePromptEvent, key: string, controls: RenderChildren[], isFixed = true) {
  const { Box } = $.ui.resolve(e)
  return (
    <Box key={key} width={isFixed ? CONTROLS_COLUMNS : undefined} minWidth={isFixed ? undefined : CONTROLS_COLUMNS} flexShrink={0} flexDirection="row" alignItems="center" gap={1}>
      {controls}
    </Box>
  )
}

/** A card's count in words, such as 3 of 4 steps done. */
function stepsDoneTipOf(steps: PromptStep[]): string {
  return `${steps.filter(step => step.state === 'done').length} of ${steps.length} steps done`
}

/** One control of a line: plain words, dim until the pointer is over its line, with its tip above it. */
function QuietButtonView(elements: ReturnType<EngineInterface['ui']['resolve']>, key: string, label: string, tip: string, onPress: (press: { surface: RenderSurface }) => unknown) {
  const { Button } = elements
  return TipView(elements, key, tip, <Button key={key} plain dimColor hover={{ dimColor: false }} label={label} onPress={onPress} />)
}

/** A title as the band draws it: on one line, without a mark such as [decision required] or a number before it, and cut
 * at a word with one … when it runs past its title box, never inside a word. */
export function shownTitleOf(title: string): string {
  return cutAtWord(title.replace(/\s+/g, ' ').trim().replace(/^(\[[^\]]*\]\s*)+/, '').replace(/^\d+\.\s+/, ''), TITLE_SHOWN_COLUMNS)
}

/** words on one line, cut at the last word that ends within columns, with one … past it; whole when they fit. */
function cutAtWord(words: string, columns: number): string {
  const line = words.replace(/\s+/g, ' ').trim()
  if ([...line].length <= columns) return line
  const cut = line.slice(0, columns)
  const atWord = cut.lastIndexOf(' ')
  return `${(atWord > 0 ? cut.slice(0, atWord) : cut).replace(/[\s,;:(–-]+$/, '')}…`
}

/** A card's own title, as whoever created it wrote it; a card given none shows UNTITLED, so the person notices it,
 * never its text cut short, which read as an abbreviation of the card. */
export function titleOf(prompt: QueuedPrompt): string {
  return prompt.title || UNTITLED
}

/** What the band shows in place of the title of a card or a decision given none. */
export const UNTITLED = '(untitled)'

/** An open card's whole text under its title, in the card's text column, the same left edge as its steps, and as wide
 * as the band; a press on it edits the card. */
function CardTextView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue, prompt: QueuedPrompt) {
  const { Box, Text } = $.ui.resolve(e)
  if (state.editing?.target === 'card' && state.editing.item === prompt.id) return null
  return (
    <Box key={`card-whole-text-${prompt.id}`} flexDirection="row" width="100%">
      {PressedWordsView($, e, `card-text-${prompt.id}`, prompt.text,
        <Box flexShrink={1} minWidth={0}><Text wrap="wrap" dimColor={Boolean(prompt.is_done)}>{prompt.text}</Text></Box>, () => editPrompt($, prompt))}
    </Box>
  )
}

/** Words the person presses: a plain Button holding the words as they are drawn in a Box, so the press lands on the
 * words themselves and the desktop draws no button of its own around them: a Button holding bare Text drew a rounded
 * grey band behind a title under the pointer, apart from its line's tint. A see-through Button with a blank label laid
 * over the words drew an ellipsis where its blank label ran past its box, floating among the lines. */
function PressedWordsView($: EngineInterface, e: AbovePromptEvent, key: string, words: string, drawn: RenderChildren, onPress: () => void) {
  const { Box, Button } = $.ui.resolve(e)
  return <Button key={key} plain label={words.trim() || ' '} onPress={onPress}><Box flexShrink={1} minWidth={0}>{drawn}</Box></Button>
}

/** Whether the text box for a new task is open under this card. */
function isAddingStepTo(editing: InPlaceEdit | null, prompt: QueuedPrompt): boolean {
  return editing?.target === 'new-step' && editing.item === prompt.id
}

/** The lines the edit box is drawn with: one for a short text, more for a long one, so the whole text shows as it is
 * edited; Enter still saves a box of several lines. */
function editRowsOf(text: string): number {
  return Math.min(EDIT_MOST_ROWS, Math.max(1, Math.ceil([...text].length / EDIT_LINE_COLUMNS)))
}

const EDIT_LINE_COLUMNS = 60

/** What an empty box says to type, for the boxes that open empty. */
const EDIT_PLACEHOLDERS: Partial<Record<InPlaceEdit['target'], string>> = { 'new-step': 'Type the task', answer: 'Type your answer' }
const EDIT_MOST_ROWS = 6

/** The one text box the band opens, holding the text typed so far, and its cancel button. It fills the line it opens on,
 * and every line it opens on is as wide as the chat: a card's, a step's, a new task's, a robot's edit line under the
 * robot, and a decision's answer line. Enter saves, Tab off it saves, Escape, the focus leaving the band or the cancel
 * button closes it with nothing changed. */
function EditBoxView($: EngineInterface, e: AbovePromptEvent, edit: InPlaceEdit) {
  const elements = $.ui.resolve(e)
  const { Box, Button, Input } = elements

  return (
    <Box key="queue-edit" width="100%" flexGrow={1} flexShrink={1} minWidth={0} flexDirection="row" alignItems="center" gap={1}>
      <Box key="queue-edit-field" width="100%" flexGrow={1} flexShrink={1} minWidth={0}>
        <Input key={EDIT_BOX} value={edit.text} placeholder={EDIT_PLACEHOLDERS[edit.target] ?? ''} submitLabel="save" autoFocus
          rows={editRowsOf(edit.text)}
          onInput={text => typeEdit($, text)} onSubmit={text => saveEdit($, text)} />
      </Box>
      {TipView(elements, 'queue-edit-cancel', 'Cancel', <Button key="queue-edit-cancel" label="✕" onPress={() => cancelEdit($)} />)}
    </Box>
  )
}

/** A card's own buttons: select to send to another chat, send now, edit, move up and down, and remove. */
function CardButtonsView($: EngineInterface, e: AbovePromptEvent, prompt: QueuedPrompt, index: number, neighbours: Neighbours, isSelected: boolean) {
  const elements = $.ui.resolve(e)
  const { Button } = elements

  return [
    TipView(elements, `select-${prompt.id}`, isSelected ? 'Unselect' : 'Select to send to another chat', <Button key={`select-${prompt.id}`} label={isSelected ? '☑' : '☐'} onPress={() => toggleSelected($, prompt.id)} />),
    TipView(elements, `send-now-${prompt.id}`, 'Send to the chat now', <Button key={`send-now-${prompt.id}`} label="↵" onPress={() => sendNow($, prompt)} />),
    TipView(elements, `up-${prompt.id}`, 'Move card up', <Button key={`up-${prompt.id}`} label="↑" onPress={() => movePrompt($, index, neighbours.above)} />),
    TipView(elements, `down-${prompt.id}`, 'Move card down', <Button key={`down-${prompt.id}`} label="↓" onPress={() => movePrompt($, index, neighbours.below)} />),
    TipView(elements, `remove-${prompt.id}`, 'Remove card', <Button key={`remove-${prompt.id}`} label="✕" onPress={() => removePrompt($, prompt.id)} />),
    ...(hasInterruptionsToDo(prompt)
      ? [TipView(elements, `split-${prompt.id}`, 'Split its interruptions into cards', <Button key={`split-${prompt.id}`} label="⑂" onPress={() => splitGoal($, prompt)} />)]
      : []),
  ]
}

/** Sub-agent mode, in the place of the queue's list: the robots one under another, each open robot's queue right under
 * its own line at the band's full width, so a card's steps push the robots below it down rather than squeezing beside
 * them. The cards no robot has, such as the person's interruptions, show under the robots at the same width. */
function AgentColumnsView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue) {
  const { Box } = $.ui.resolve(e)

  const robotCards = new Set(state.tasks.flatMap((task, place) => robotPromptsOf(state.queue.prompts, task, place).map(prompt => prompt.id)))
  const loose = state.queue.prompts.filter(prompt => !prompt.robot && !robotCards.has(prompt.id))

  return (
    <Box key="agent-mode" flexDirection="column" rowGap="sm" width="100%">
      <Box key="agent-robots" flexDirection="column" rowGap="sm" width="100%">
        {state.tasks.flatMap((task, place) => [AgentRobotView($, e, state, task, place), AgentQueueView($, e, state, task, place)])}
      </Box>
      {loose.length > 0 && <Box key="agent-loose-cards" flexDirection="column" width="100%">{CardsView($, e, state, loose)}</Box>}
    </Box>
  )
}

/** An open robot's queue: its prompts as the queue's cards, indented under the robot's line, each card's decisions
 * indented under the card in turn, so robot, card and decision read as three levels. */
function AgentQueueView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue, task: SubAgentTask, place: number) {
  if (!state.expandedAgents.includes(place)) {
    return null
  }
  const { Box } = $.ui.resolve(e)
  return (
    IndentView($, e, `agent-column-${place + 1}`, [CardsView($, e, state, robotPromptsOf(state.queue.prompts, task, place))])
  )
}

/** One robot on one line, from the band's left edge: its picture, how many of its cards are done, such as 0/8, its
 * name and its topic dim and cut to the line, and in the controls box at the line's end, flush. The picture and the
 * name are coloured by where it stands (robotStandingOf): orange while its sub-agent runs, yellow, the person's colour,
 * while one of its cards has a decision waiting, a question or a review summary, as the decisions listed at the top of
 * the band are, grey while it is idle. A press on the picture or the count opens its queue under its line and closes
 * it again; a press on its name or its topic opens a box to edit it. */
function AgentRobotView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue, task: SubAgentTask, place: number) {
  const elements = $.ui.resolve(e)
  const { Box, Button, Text } = elements
  const number = place + 1
  const name = agentNameOf(task, place)
  const items = robotPromptsOf(state.queue.prompts, task, place)
  const kind = byRobotName(state.kinds, name) as RobotKind
  const progress = robotStateOf(items, state.workingRobots.includes(name))
  const standing = robotStandingOf(progress, state.waitingDecisions.some(decision => items.some(item => item.id === decision.item)))
  const colour = STANDING_COLOURS[standing]
  const standingTip = standingTipOf(standing, items)
  const picture = 'Svg' in elements
    ? <elements.Svg key={`robot-${number}`} source={robotOfKindSvgOf(kind, place, standing)} alt={`${name}, a ${kind ? `${kind} ` : ''}robot`} width={ROBOT_PIXELS} height={ROBOT_PIXELS} />
    : <Text key={`robot-${number}`} color={colour}>🤖</Text>
  const count = `${items.filter(item => item.is_done).length}/${items.length}`
  const theme = byRobotName(state.themes, name)
  const topic = topicOf(theme)
  const isEditingTopic = state.editing?.target === 'topic' && state.editing.robot === name
  const isEditingName = state.editing?.target === 'robot' && state.editing.robot === name

  // The picture, the count, the name and the topic are each a Button holding what it draws, so a press lands on that
  // alone. The name's and the topic's boxes open on a line of their own under the robot's line, as wide as the chat: on
  // the line itself they had only the room the name and the count left, and wrapped a theme onto many short lines.
  return (
    <Box key={`agent-robot-${number}`} flexDirection="column" width="100%">
      <Box key={`agent-robot-row-${number}`} flexDirection="row" alignItems="center" gap={1} width="100%" hover={{ backgroundColor: HOVER_TINT }}>
        <Box key={`robot-box-${number}`} flexShrink={0}>
          {TipView(elements, `collapse-agent-${number}`, standingTip,
            <Button key={`collapse-agent-${number}`} plain label={name} onPress={() => toggleAgentQueue($, place)}>{picture}</Button>)}
        </Box>
        <Box key={`agent-progress-box-${number}`} flexShrink={0}>
          {QuietButtonView(elements, `agent-progress-${number}`, count, robotCountTipOf(items, progress), () => toggleAgentQueue($, place))}
        </Box>
        <Box key={`agent-name-box-${number}`} flexShrink={0}>
          {TipView(elements, `agent-name-${number}`, standingTip,
            PressedWordsView($, e, `agent-name-${number}`, name, <Text bold color={colour}>{name}</Text>, () => editRobotName($, name)))}
        </Box>
        <Box key={`agent-theme-box-${number}`} flexGrow={1} flexShrink={1} minWidth={0}>
          {PressedWordsView($, e, `agent-theme-${number}`, topic || 'add a topic',
            <Text wrap="truncate-end" dimColor>{shownTopicOf(topic) || 'add a topic'}</Text>, () => editTopic($, name, theme))}
        </Box>
        {ControlsView($, e, `agent-controls-${number}`, [
          IconButtonView(elements, { key: `flush-agent-${number}`, svg: FLUSH_SVG, glyph: '⇣', tip: 'Clear its done cards' }, () => flushRobot($, name)),
        ])}
      </Box>
      {(isEditingName || isEditingTopic) && (
        <Box key={`agent-edit-line-${number}`} flexDirection="row" width="100%">{EditBoxView($, e, state.editing!)}</Box>
      )}
    </Box>
  )
}

/** Where a robot stands, as its picture and name are coloured: asking while one of its cards has a decision waiting,
 * whatever else is so; working while its sub-agent is in a turn; idle otherwise, cards under way or not. */
function robotStandingOf(progress: string, isAsking: boolean): RobotStanding {
  if (isAsking) return 'asking'
  return progress === WORKING ? 'working' : 'idle'
}

/** The tip on a robot's picture and name, naming where it stands in the words of its colour: Working on the card it
 * works, its first card not done, by its title cut to a short line; Waiting for your decision; or Not working. */
function standingTipOf(standing: RobotStanding, items: QueuedPrompt[]): string {
  if (standing === 'asking') return 'Waiting for your decision'
  if (standing === 'idle') return 'Not working'
  const card = items.find(item => !item.is_done && (item.steps ?? []).some(step => step.state === 'in_progress')) ?? items.find(item => !item.is_done)
  return card ? `Working on ${cutAtWord(shownTitleOf(titleOf(card)), STANDING_TIP_COLUMNS)}` : 'Working'
}

/** The most columns of a card's title a robot's tip names, so the tip stays one short line over the band. */
const STANDING_TIP_COLUMNS = 50

/** The colour of a robot's name for where it stands, the same as its picture's. */
const STANDING_COLOURS: Record<RobotStanding, string> = { working: LOOK.accent, asking: LOOK.human, idle: IDLE_GREY }

/** A robot's count in words, such as 1 of 3 cards done, working — show its cards. */
function robotCountTipOf(items: { is_done?: boolean }[], progress: string): string {
  return `${items.filter(item => item.is_done).length} of ${items.length} cards done, ${progress} — show its cards`
}

/** What the cdd server answers for a robot by its name, such as its theme or what it waits on the person for, matched to
 * its name with no regard to case or outer spaces, as the queue matches robots; empty for a robot it names nothing for. */
function byRobotName(answered: Record<string, string>, name: string): string {
  const named = name.trim().toLowerCase()
  return Object.entries(answered).find(([robot]) => robot.trim().toLowerCase() === named)?.[1] ?? ''
}

/** A robot's theme, whole, without its outer spaces, as its edit box opens on it. */
function topicOf(theme: string): string {
  return theme.trim()
}

/** The most columns of a robot's topic its line draws, cut at a word with one …, so the line stays one line. */
const TOPIC_SHOWN_COLUMNS = 60

/** A robot's topic as its line draws it: cut at a word to TOPIC_SHOWN_COLUMNS with one …. */
function shownTopicOf(topic: string): string {
  return cutAtWord(topic, TOPIC_SHOWN_COLUMNS)
}

/** Where a robot stands: working only while its sub-agent is in a turn, a live run, since nothing else moves its
 * cards; otherwise done once every card is done, paused while one of its open cards has a step done or under way, and
 * not started when none has. A card in progress with no sub-agent running is a robot stopped, not one at work. */
function robotStateOf(items: { is_done?: boolean; steps?: { state: string }[] }[], isRunning: boolean): string {
  if (isRunning) return WORKING
  if (items.length > 0 && items.every(item => item.is_done)) return DONE
  const hasBegun = items.some(item => !item.is_done && (item.steps ?? []).some(step => step.state !== 'pending'))
  return hasBegun ? PAUSED : NOT_STARTED
}

/** Beside a robot whose cards are all done. */
const DONE = 'done'
/** Beside a robot whose sub-agent is in a turn now. */
const WORKING = 'working'
/** Beside a robot with a card under way and no sub-agent running: it was stopped, or ended its turn short. */
const PAUSED = 'paused'
/** Beside a robot with cards to do that nothing has begun: a name on a card is not a robot that runs. */
const NOT_STARTED = 'not started'

/** About two lines tall, in the desktop's pixels: a robot stands out over its column. */
const ROBOT_PIXELS = 28

/** The cells left empty between the Outstanding box's last control and its right border, so ✓ never meets the border. */
const OUTSTANDING_RIGHT_SPACE = 1

/** Every decision waiting on the person, in one section at the top of the band: one box, outlined in the person's
 * colour, holding its heading, ▸ Outstanding decisions (3), and, once opened, each decision under the heading in its
 * text column, as under its card. Folded, the box holds the heading alone. A decision opened here opens here alone. */
function OutstandingDecisionsView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue) {
  const { Box, Button, Text } = $.ui.resolve(e)
  const count = state.waitingDecisions.length
  const label = `Outstanding decisions (${count})`

  return (
    <Box key="outstanding-decisions" flexDirection="column" rowGap="sm" paddingLeft={1} paddingRight={OUTSTANDING_RIGHT_SPACE}
      borderStyle="round" borderColor={LOOK.human}>
      <Box key="outstanding-decisions-heading" flexDirection="row" alignItems="center" gap={1} width="100%">
        {MarkerView($, e, 'outstanding-decisions-marker', state.isDecisionsShown, () => toggleOutstandingDecisions($))}
        <Button key="outstanding-decisions-fold" plain label={label} onPress={() => toggleOutstandingDecisions($)}>
          <Text bold>Outstanding decisions</Text>
          <Text dimColor>{` (${count})`}</Text>
        </Button>
      </Box>
      {state.isDecisionsShown && (
        IndentView($, e, 'outstanding-decisions-list', state.waitingDecisions.map(decision => DecisionView($, e, state, decision, 'outstanding')))
      )}
    </Box>
  )
}

/** One decision waiting on the person, drawn the same under its card and in Outstanding decisions (scope keeps their
 * keys and their open states apart): its title, bold in the person's colour, which alone tells it from its card, at the
 * same left edge as its card's title, with no marker; folded until a press on the title opens it to the rest of its
 * question in the text's own colour and its answer box, under its title at the same edge; in the controls column … to
 * answer it, which opens it with its answer box open, ⧉ to copy the question and, for a human step, ✓ to mark it done. Under its card it stays
 * open as the person left it there, kept by the cdd server; in Outstanding decisions the band keeps it. */
function DecisionView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue, decision: WaitingDecision, scope: string) {
  const elements = $.ui.resolve(e)
  const { Box, Text } = elements
  const prompts = state.queue.prompts
  const place = prompts.findIndex(prompt => prompt.id === decision.item)
  const key = `${scope}-decision-${decision.item}-${decision.step}`
  const title = decisionTitleOf(decision)
  const shown = shownTitleOf(title)
  const rest = questionParts(decision.question, titleEndIn(decision.question, title))
  const isOutstanding = scope === 'outstanding'
  const isOpen = isOutstanding ? Boolean(state.outstandingOpen[decisionKey(decision.item, decision.step)]) : Boolean(decision.is_open)
  const toggle = () => (isOutstanding ? toggleOutstandingDecisionOpen($, decision) : toggleDecisionOpen($, decision))

  return (
    <Box key={key} flexDirection="column" width="100%">
      <Box key={`${key}-line`} flexDirection="row" gap={1} alignItems="center" width="100%" hover={{ backgroundColor: HOVER_TINT }}>
        <Box key={`${key}-title-box`} flexGrow={1} flexShrink={1} minWidth={0}>
          {PressedWordsView($, e, `${key}-fold`, shown, <Text color={LOOK.human} bold wrap="truncate-end">{shown}</Text>, toggle)}
        </Box>
        {ControlsView($, e, `${key}-controls`, [
          QuietButtonView(elements, `${key}-more`, '…', 'Answer', () => answerOpened($, decision, scope, isOpen, toggle)),
          QuietButtonView(elements, `${key}-copy`, '⧉', 'Copy question', press => copyQuestion($, decision.question, press.surface)),
          decision.step > 0 && place !== -1
            ? QuietButtonView(elements, `${key}-review`, '✓', 'Done', () => reviewStepDone($, prompts[place]!, decision.step - 1))
            : null,
        ], !isOutstanding)}
      </Box>
      {isOpen && (
        <Box key={`${key}-opened`} flexDirection="column" width="100%" rowGap="sm" paddingLeft={BODY_INDENT} paddingRight={CONTROLS_COLUMNS}>
          {rest.length > 0 && QuestionView($, e, `${key}-question`, rest)}
          {AnswerLineView($, e, state, decision, scope)}
        </Box>
      )}
    </Box>
  )
}

/** … on a decision: it opens, where it was folded, and its answer box opens for the person to type. */
async function answerOpened($: EngineInterface, decision: WaitingDecision, scope: string, isOpen: boolean, toggle: () => Promise<void>): Promise<void> {
  if (!isOpen) await toggle()
  await answerDecision($, decision, scope)
}

/** A decision's own title, its question in one line as its step was given it; a decision given none shows UNTITLED,
 * its whole question under it once opened. */
export function decisionTitleOf(decision: WaitingDecision): string {
  return decision.title || UNTITLED
}

/** The folded list of answered decisions shows under the cards; its fold is kept as a done-steps fold of this id. */
const ANSWERED_FOLD = '__answered-decisions__'

/** How many of the latest answered decisions the unfolded list shows. */
const ANSWERED_SHOWN = 15

/** A step the person has already answered: a ticked review, one sent back for more work, or a card's answered question. */
function isAnswered(step: PromptStep): boolean {
  const text = step.text.trimStart()
  return (text.startsWith('[human review]') && step.state === 'done') || text.startsWith('[sent back]') || text.startsWith('[answered]')
}

/** The decisions the person already answered, under the cards and folded into one line until clicked, never among the
 * waiting decisions at the top: an answered decision leaves the top at once, and this line still lets the person check
 * what they have looked at. Each shows ✓ when approved or ↩ when sent back, its card's number and its first sentence. */
function AnsweredDecisionsView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue) {
  const { Box, Button, Text } = $.ui.resolve(e)
  const answered = state.queue.prompts.flatMap((prompt, place) =>
    (prompt.steps ?? []).map((step, index) => ({ step, place, index, item: prompt.id })).filter(({ step }) => isAnswered(step)))
  if (answered.length === 0) return null
  const isOpen = state.shownDoneSteps.includes(ANSWERED_FOLD)
  const shown = answered.slice(-ANSWERED_SHOWN)
  return (
    <Box key="answered-decisions" flexDirection="column" width="100%">
      <Button key="answered-decisions-fold" plain dimColor hover={{ dimColor: false }} label={`${isOpen ? '▾' : '▸'} ✓ ${answered.length} answered`} onPress={() => toggleDoneSteps($, ANSWERED_FOLD)} />
      {isOpen && shown.map(({ step, place, index, item }) => {
        const isSentBack = step.text.trimStart().startsWith('[sent back]')
        const words = step.text.replace(/^\s*\[(human review|sent back|answered)\]\s*/, '')
        const firstSentence = words.split(/(?<=[?.!])\s/)[0]!.slice(0, 160)
        return (
          <Text key={`answered-${item}-${index}`} wrap="truncate" dimColor>
            {`${isSentBack ? '↩' : '✓'} ${place + 1}. step ${index + 1}: ${firstSentence}`}
          </Text>
        )
      })}
    </Box>
  )
}

/** A Story explorer path a question names, such as "Epic › Sub-epic › Story", cut out of words so the band draws it in a
 * colour of its own: drawn in the question's colour, the person could not find the path among the words. It starts at
 * a run of capitalised words just before its first ›; each later segment is any run of words, in any case, up to the
 * next ›, or to where the path ends: a full stop, ? or ! that ends a sentence or the line, a colon or semicolon, a
 * closing quote or bracket, or the line's end. An apostrophe inside a word, such as Cart's, stays in the segment. */
const STORY_PATH_SEGMENT = String.raw`(?:[^\s›:;"“”'’)\]?!.]|['’.](?=\w))(?:(?:[^\n›:;"“”'’)\]?!.]|['’.](?=\w))*(?:[^\s›:;"“”'’)\]?!.]|['’.](?=\w)))?`
const STORY_PATH = new RegExp(String.raw`[A-Z][\w'’-]*(?: [A-Z0-9][\w'’-]*)*(?: › ${STORY_PATH_SEGMENT})+`, 'g')

/** words cut into runs, each a Story explorer path or plain words, in order. */
export function storyPathRuns(words: string): { text: string; isPath: boolean }[] {
  const runs: { text: string; isPath: boolean }[] = []
  let from = 0
  for (const found of words.matchAll(STORY_PATH)) {
    const at = found.index ?? 0
    if (at > from) runs.push({ text: words.slice(from, at), isPath: false })
    runs.push({ text: found[0], isPath: true })
    from = at + found[0].length
  }
  if (from < words.length) runs.push({ text: words.slice(from), isPath: false })
  return runs
}

/** A waiting decision's question as its parts, each web address in it a link the person opens; under a question that
 * links to a design canvas, how to reach the step's story there: play mode and the story explorer, which the link opens at
 * the node the question names by its path. */
function QuestionView($: EngineInterface, e: AbovePromptEvent, key: string, parts: QuestionPart[]) {
  const { Box, Link, Text } = $.ui.resolve(e)
  const howTo = canvasHowTo(parts)

  return (
    <Box key={key} flexDirection="column" width="100%">
      <Text wrap="wrap">
        {parts.flatMap((part, index) => ('href' in part
          ? [<Link key={`${key}-link-${index}`} href={part.href} />]
          : storyPathRuns(part.words).map((run, at) => (run.isPath
            ? <Text key={`${key}-path-${index}-${at}`} color={LOOK.path} bold>{run.text}</Text>
            : run.text))))}
      </Text>
      {howTo && <Text key={`${key}-design-canvas`} wrap="wrap" dimColor>{howTo}</Text>}
    </Box>
  )
}

/** What the answer box says at rest. */
const ANSWER_PROMPT = 'Type your answer, sent to the lead'

/** The answer box under a waiting decision, on a line of its own as wide as the chat: at rest a dim box saying to
 * type an answer, which a press opens as the band's one text box; Enter saves the answer through item.answer and sends it to the card's robot, or to the lead for its own card. */
function AnswerLineView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue, decision: WaitingDecision, scope: string) {
  const { Box, Text } = $.ui.resolve(e)
  const where = `${scope}-${decision.item}-${decision.step}`
  const isAnswering = state.editing?.target === 'answer' && state.editing.item === decision.item && state.editing.step === decision.step
    && (state.editing.place ?? scope) === scope

  return (
    <Box key={`decision-answer-line-${where}`} flexDirection="row" width="100%">
      {isAnswering
        ? EditBoxView($, e, state.editing!)
        : PressedWordsView($, e, `decision-answer-${where}`, ANSWER_PROMPT,
            <Box flexGrow={1} paddingX={1} borderStyle="round" borderColor={LOOK.card}><Text dimColor>{ANSWER_PROMPT}</Text></Box>,
            () => answerDecision($, decision, scope))}
    </Box>
  )
}

/** A card's steps under it, in order: done ones ticked and dim, the one being worked marked and bold. A step marked
 * [human review] or [review summary] is no step here: it is the card's decision, drawn after the steps. Once three or
 * more are finished, the finished ones, every step above the step pointer, fold into one line that shows them again. */
function StepsView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue, prompt: QueuedPrompt) {
  const elements = $.ui.resolve(e)
  const { Box, Button } = elements
  const isDoneShown = state.shownDoneSteps.includes(prompt.id)
  const steps = prompt.steps ?? []
  // Where the cdd server says the card's step pointer stands: its first step not done.
  const pointer = prompt.step_pointer ?? steps.length
  const up = () => moveStepPointerUp($, prompt)
  const down = () => moveStepPointerDown($, prompt)
  const isFolding = pointer >= FOLD_DONE_STEPS_FROM
  // With every step done the step pointer stands past the last one, on no step's line: its ▲ joins the card's toolbar.
  if (pointer === steps.length) state.corner.offer(cardLine(prompt.id), '', PointerArrowsView($, e, `step-pointer-up-${prompt.id}`, '', up, () => {}, STEP_ARROW_TIPS))

  return (
    <Box key={`steps-of-${prompt.id}`} flexDirection="column" width="100%">
      {isFolding && DoneStepsLineView($, e, prompt, pointer, isDoneShown)}
      {steps.map((step, index) => (isDecisionStep(step) || (isFolding && !isDoneShown && index < pointer) ? null : StepView($, e, state, prompt, step, index,
        index === pointer ? PointerArrowsView($, e, `step-pointer-up-${prompt.id}`, `step-pointer-down-${prompt.id}`, up, down, STEP_ARROW_TIPS) : null)))}
      <Box key={`add-step-line-${prompt.id}`} position="relative" flexDirection="row" alignItems="center" gap={1} width="100%">
        {isAddingStepTo(state.editing, prompt)
          ? EditBoxView($, e, state.editing!)
          : QuietButtonView(elements, `add-step-${prompt.id}`, '+', 'Add a step', () => addStep($, prompt))}
      </Box>
    </Box>
  )
}

/** The line a card's finished steps fold into, ▸ ✓ 3 done, which shows them under it, ▾ while they show. */
function DoneStepsLineView($: EngineInterface, e: AbovePromptEvent, prompt: QueuedPrompt, finished: number, isShown: boolean) {
  const elements = $.ui.resolve(e)
  const { Box, Button } = elements
  const label = `${isShown ? '▾' : '▸'} ✓ ${finished} done`

  return (
    <Box key={`done-steps-row-${prompt.id}`} flexDirection="row" gap={1}>
      {TipView(elements, `done-steps-${prompt.id}`, isShown ? 'Hide the done steps' : 'Show the done steps',
        <Button key={`done-steps-${prompt.id}`} plain dimColor hover={{ dimColor: false }} label={label} onPress={() => toggleDoneSteps($, prompt.id)} />)}
    </Box>
  )
}

/** One task under its card: its mark and text, and the CDD tool it names beside the text. A press on its mark chooses it
 * for the band's corner toolbar, which then holds its buttons: ↵ to do it now, ↑ ↓ to move it and ✕ to take it off; a
 * press on its text changes it. */
function StepView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue, prompt: QueuedPrompt, step: PromptStep, index: number, pointer: RenderChildren[] | null) {
  const elements = $.ui.resolve(e)
  const { Box, Button, Text } = elements
  const number = index + 1
  const isEditing = state.editing?.target === 'step' && state.editing.item === prompt.id && state.editing.step === number
  const line = stepLine(prompt.id, number)
  if (!isEditing) state.corner.offer(line, step.text, [...(pointer ?? []),
    TipView(elements, `send-now-step-${prompt.id}-${number}`, 'Send this step to the chat now', <Button key={`send-now-step-${prompt.id}-${number}`} label="↵" onPress={() => sendStepNow($, prompt, index)} />),
    TipView(elements, `up-step-${prompt.id}-${number}`, 'Move step up', <Button key={`up-step-${prompt.id}-${number}`} label="↑" onPress={() => moveStep($, prompt, index, index - 1)} />),
    TipView(elements, `down-step-${prompt.id}-${number}`, 'Move step down', <Button key={`down-step-${prompt.id}-${number}`} label="↓" onPress={() => moveStep($, prompt, index, index + 1)} />),
    TipView(elements, `remove-step-${prompt.id}-${number}`, 'Remove step', <Button key={`remove-step-${prompt.id}-${number}`} label="✕" onPress={() => removeStep($, prompt, index)} />),
  ])

  return (
    <Box key={`step-row-${prompt.id}-${number}`} flexDirection="row" alignItems="center" gap={1} width="100%"
      backgroundColor={state.corner.isChosen(line) ? HOVER_TINT : undefined} hover={{ backgroundColor: HOVER_TINT }}>
      {isEditing
        ? EditBoxView($, e, state.editing!)
        : <Box position="relative" flexShrink={1} minWidth={0} flexDirection="row" gap={1}>
            <Box flexShrink={0}>
              {TipView(elements, `step-mark-${prompt.id}-${number}`, 'Choose for the toolbar',
                <Button key={`step-mark-${prompt.id}-${number}`} plain dimColor={step.state === 'done'} label={STEP_MARK[step.state]} onPress={() => chooseToolbarLine($, line)} />)}
            </Box>
            <Box flexShrink={1} minWidth={0}>
              {PressedWordsView($, e, `step-text-${prompt.id}-${number}`, step.text,
                <Box flexShrink={1} minWidth={0}>
                  <Text key={`step-${prompt.id}-${number}`} wrap="wrap" dimColor={step.state === 'done'}>{step.text}</Text>
                </Box>, () => editStep($, prompt, index))}
            </Box>
            {StepToolView(elements, `step-tool-${prompt.id}-${number}`, step.tool, step.state === 'done')}
          </Box>}
      <Box flexGrow={1} />
    </Box>
  )
}

/** Whether a step is the person's, marked [human review] or [review summary], done or not: the band draws it as its card's
 * decision while it waits, and as an answered decision once done, never among the card's steps. */
function isDecisionStep(step: PromptStep): boolean {
  return /^\s*\[(human review|review summary)\]/.test(step.text)
}
