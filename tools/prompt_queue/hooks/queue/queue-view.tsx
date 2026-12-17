import type { EngineInterface, RenderChildren, RenderInput, RenderSurface } from 'claude-code'

import {
  flushQueue,
  flushRobot,
  acceptRobotReviews,
  pauseRobot,
  startRobot,
  acceptAllReviews,
  editPrompt,
  movePrompt,
  removePrompt,
  sendNow,
  queueDraft,
  togglePlaying,
  toggleQueueOn,
  toggleExpanded,
  toggleSubAgentMode,
  toggleSessionPerRobot,
  askRobotSession,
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
  toggleOutstandingDecisions,
  decisionKey,
  FULL_RUN_TIERS,
  type QueueState,
} from './prompt-queue'
import type { InPlaceEdit, PromptStep, QueuedPrompt, RobotSessionJson, SubAgentTask, WaitingDecision } from '../../types'
import { progressOf } from './plan-steps'
import { canvasHowTo, firstSentence, laidOutText, questionParts, readableLines, titleEndIn, type QuestionPart } from './decision-links'
import { DirectionMarksView } from './direction-marks-view'
import { RobotBriefView } from './brief-view'
import type { RobotBriefClient } from './brief-client'
import {
  ADD_SVG,
  FLUSH_SVG,
  FULL_RUN_SVG,
  IconButtonView,
  PENCIL_SVG,
  LOOK,
  PAUSE_SVG,
  PLAY_SVG,
  POWER_SVG,
  SEND_TO_CHAT_SVG,
  stackSvgOf,
  SUB_AGENTS_SVG,
  SESSION_PER_ROBOT_SVG,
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

/** The width of the controls box that ends every card, step and decision line, in cells: plain single-cell glyphs one
 * space apart, dim until the pointer is over them: a card's or step's ✕ ↵ ↑ ↓, a decision's ⧉ ✓. Each line's title or
 * text box grows to fill the line up to it, so the controls never move or cover a title or text, and stand at one x on
 * every line however deep it stands. Kept narrow, so the titles keep the room. */
export const CONTROLS_COLUMNS = 8

/** The cells each glyph of a controls box stands in: its own box of this width, so the four of a card's or step's line
 * fill the controls box exactly and none is pushed out of it, whatever width the desktop draws the glyph itself. */
const GLYPH_COLUMNS = 2

/** The most columns of a title the band keeps, cut at a word with one … past it; the title box cuts it again where the
 * band is narrower. */
const TITLE_SHOWN_COLUMNS = 120

/** The faint tint a line takes while the pointer is over it: the band's only feedback on a line, no box around it. */
const HOVER_TINT = '#2A2A30'

/** How many finished steps a card holds before they fold into one line, so a goal that gathered many shows its work to do. */
const FOLD_DONE_STEPS_FROM = 3

/** The mark before a step for where it stands: done, being worked, or not started. */
const STEP_MARK = { done: '✓', in_progress: '●', pending: '○' } as const



/** The most characters of a failed read's reason the band shows; the failure line above the chat bar has it whole. */
const UNREAD_REASON_SHOWN = 160

/** What the band says while it cannot read the queue: that what it draws is the queue as last read, or that it has none. */
function unreadTextOf(state: DrawnQueue): string {
  const reason = state.unreadReason.slice(0, UNREAD_REASON_SHOWN)
  return state.isUnread
    ? `The queue could not be read: ${reason}`
    : `This is the queue as last read, which may be out of date. Reading it again failed: ${reason}`
}

/**
 * Its own box above the chat bar. At rest it shows only the stack image, the count drawn on it, and the pointer over
 * the box reveals + beside it; the stack image opens the queue as a stack of task cards with the other controls. The
 * controls sit at the bottom, next to the chat bar, and the cards open above them, so no button moves as it opens.
 */
export function QueueView($: EngineInterface, e: AbovePromptEvent, queueState: QueueState, brief: RobotBriefClient) {
  const elements = $.ui.resolve(e)
  const { Box, Text } = elements
  const state: DrawnQueue = queueState
  const { queue } = state
  if (!state.isOn) {
    return (
      <Box key="prompt-queue" flexDirection="row" alignSelf="flex-start" paddingX={1}>
        {IconButtonView(elements, powerIcon(state), () => toggleQueueOn($))}
        {state.unreadReason !== '' && <Text color="warning">{unreadTextOf(state)}</Text>}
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
      {state.unreadReason !== '' && <Text color="warning">{unreadTextOf(state)}</Text>}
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
        {state.isExpanded && state.isSubAgentMode && IconButtonView(elements, sessionPerRobotIcon(state), () => toggleSessionPerRobot($))}
        {state.isExpanded && state.selected.length > 0 && IconButtonView(elements, sendToChatIcon(state), () => toggleChatChoices($))}
        {state.isExpanded && IconButtonView(elements, fullRunIcon(state), () => toggleFullRunForm($))}
        {state.isExpanded && IconButtonView(elements, FLUSH_ICON, () => flushQueue($))}
        {state.isExpanded && RobotBriefView($, e, brief)}
      </Box>
    </Box>
  )
}

/** On while the queue is on: the icon says what a press does next. */
function powerIcon(state: DrawnQueue): Icon {
  return state.isOn
    ? { key: 'queue-power', svg: POWER_SVG, glyph: '⏻', alt: 'Stop', isOn: true }
    : { key: 'queue-power', svg: POWER_SVG, glyph: '⏻', alt: 'Start' }
}

function stackIcon(state: DrawnQueue): Icon {
  const alt = state.isExpanded ? 'Collapse' : 'Open'
  return { key: 'queue-stack', svg: stackSvgOf(state.queue.size), glyph: `≡${state.queue.size}`, alt, isOn: state.isExpanded }
}

/** Play while paused, pause while playing: the icon shows what a press does next. */
function playIcon(state: DrawnQueue): Icon {
  return state.isPlaying
    ? { key: 'queue-play', svg: PAUSE_SVG, glyph: '‖', alt: 'Pause', isOn: true }
    : { key: 'queue-play', svg: PLAY_SVG, glyph: '▶', alt: 'Play' }
}

/** On while each robot works in a session of its own: a press switches it off, or opens the chat bar's close choices,
 * which switch it on. */
function sessionPerRobotIcon(state: DrawnQueue): Icon {
  return { key: 'queue-session-per-robot', svg: SESSION_PER_ROBOT_SVG, glyph: '⎇', alt: 'Session per robot', isOn: state.isSessionPerRobot }
}

function subAgentsIcon(state: DrawnQueue): Icon {
  return { key: 'queue-sub-agents', svg: SUB_AGENTS_SVG, glyph: '⑂', alt: 'Robots', isOn: state.isSubAgentMode }
}

function sendToChatIcon(state: DrawnQueue): Icon {
  const count = state.selected.length
  return { key: 'queue-send-to-chat', svg: SEND_TO_CHAT_SVG, glyph: `⇢${count}`, alt: 'Send', isOn: state.chatChoices !== null }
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
  const isFormOpen = state.fullRunTiers !== null
  const alt = isFormOpen ? 'Close the full-run form' : 'Choose suites for a full test run'
  return { key: 'queue-full-run', svg: FULL_RUN_SVG, glyph: '☰', alt, isOn: isFormOpen }
}


/** The full-run form: a toggle for each tier, on until pressed off, and Ask, which asks the lead for the tiers on; with
 * every tier off there is nothing to ask, so Ask is not shown. No control carries a tip (the person, 2026-12-11: "kill
 * tooltips"). */
function FullRunFormView($: EngineInterface, e: AbovePromptEvent, tiers: string[]) {
  const elements = $.ui.resolve(e)
  const { Box, Button, Text } = elements

  return (
    <Box key="full-run-form" flexDirection="row" flexWrap="wrap" gap={1} alignItems="center">
      <Text color={LOOK.muted}>Full run of:</Text>
      {FULL_RUN_TIERS.map(tier =>
        <Button key={`full-run-tier-${tier}`} label={`${tiers.includes(tier) ? '☑' : '☐'} ${tier}`} onPress={() => toggleFullRunTier($, tier)} />)}
      {tiers.length > 0 && <Button key="full-run-ask" label="Ask the lead" onPress={() => askFullRun($)} />}
    </Box>
  )
}

const ADD_ICON: Icon = { key: 'queue-add', svg: ADD_SVG, glyph: '+', alt: 'Add' }
const FLUSH_ICON: Icon = { key: 'queue-flush', svg: FLUSH_SVG, glyph: '⇣', alt: 'Flush' }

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
  const before = cardBeforePointer(prompts) ? (isAllDone ? prompts.length - 1 : pointer - 1) : -1
  const roleOf = (place: number): PointerRole => (place === before ? 'before' : place === current && !isAllDone ? 'current' : null)
  const pointerOn: CardPointer = { up: () => movePointerUp($, prompts), down: () => movePointerDown($, prompts) }

  return (
    <Box flexDirection="column" rowGap="sm" width="100%">
      {prompts.map((prompt, place) =>
        CardView($, e, state, prompt, all.indexOf(prompt), neighboursOf(all, prompts, place), place === current, roleOf(place), pointerOn))}
    </Box>
  )
}

/** The pointer's moves among a stack of cards: up opens the card before it again, down marks its card done. */
type CardPointer = { up: () => void; down: () => void }

/** What the pointer does from a card or step line: ▼ marks the line it stands on done and goes on to the next; ↺
 * opens the line just before it again, done, so it is worked again. */
type PointerRole = 'current' | 'before' | null

/** The state a draw of the band reads. */
type DrawnQueue = QueueState

/** Where a card's ↑ and ↓ move it in the whole queue: to the place of the card above or below it among the cards
 * shown with it, so in a robot's queue it passes over another robot's cards between; -1 where there is none. */
type Neighbours = { above: number; below: number }

function neighboursOf(all: QueuedPrompt[], shown: QueuedPrompt[], place: number): Neighbours {
  const placeOf = (other: QueuedPrompt | undefined) => (other ? all.indexOf(other) : -1)
  return { above: placeOf(shown[place - 1]), below: placeOf(shown[place + 1]) }
}

/** One card, the same in the single queue and in a robot's queue: its lead, ▸ and its steps' count, 3/5, or + to add
 * one, then a column holding its title line and, under the title, what it shows. The title line holds the title, bold,
 * then its controls box, ✕ ↵ ↑ ↓, dim until the pointer is over them; the card worked next, where the queue's pointer
 * stands, has its title in the band's orange; a done card is dim; a selected card's line stays tinted. Its text and
 * steps stand in that same column, BODY_INDENT past the title's first letter, and its decisions at the title's own left
 * edge, so they line up with the title however wide the lead draws. ▸, the count and the title open or fold the card;
 * a press on its opened text edits it. Opened, its last line holds what it does beyond its line: select it to send to
 * another chat, the pointer's ▼ or ↺, split its interruptions, and its attachments. */
function CardView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue, prompt: QueuedPrompt, index: number, neighbours: Neighbours, isNext: boolean, role: PointerRole, pointer: CardPointer) {
  const elements = $.ui.resolve(e)
  const { Box, Text } = elements
  const isEditing = state.editing?.target === 'card' && state.editing.item === prompt.id
  const title = shownTitleOf(titleOf(prompt))
  const isSelected = state.selected.includes(prompt.id)
  const tint = isSelected ? HOVER_TINT : undefined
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
                  <Text bold wrap="truncate-end" color={isNext ? LOOK.accent : undefined} dimColor={Boolean(prompt.is_done)}>{title}</Text>,
                  () => toggleCardOpen($, prompt))}
              </Box>}
          {!isEditing && ControlsView($, e, `card-controls-${prompt.id}`, [
            GlyphButtonView(elements, `remove-${prompt.id}`, '✕', 'Remove card', () => removePrompt($, prompt.id)),
            GlyphButtonView(elements, `send-now-${prompt.id}`, '↵', 'Send to the chat', () => sendNow($, prompt)),
            GlyphButtonView(elements, `up-${prompt.id}`, '↑', 'Move card up', () => movePrompt($, index, neighbours.above)),
            GlyphButtonView(elements, `down-${prompt.id}`, '↓', 'Move card down', () => movePrompt($, index, neighbours.below)),
          ])}
        </Box>
        {(prompt.is_open || isShowingSteps || decisions.length > 0) && (
          <Box key={`card-body-${prompt.id}`} flexDirection="column" width="100%" rowGap="sm">
            {(prompt.is_open || isShowingSteps) && (
              <Box key={`card-words-${prompt.id}`} flexDirection="column" width="100%" rowGap="sm" paddingLeft={BODY_INDENT}>
                {prompt.is_open && CardTextView($, e, state, prompt)}
                {isShowingSteps && StepsView($, e, state, prompt)}
                {prompt.is_open && !isEditing && CardActionsView($, e, prompt, isSelected, role, pointer)}
              </Box>
            )}
            {decisions.map(decision => DecisionView($, e, state, decision, 'card'))}
          </Box>
        )}
      </Box>
    </Box>
  )
}

/** An opened card's last line: what the card does beyond its own line, each a few dim words that brighten under the
 * pointer: select it to send to another chat (☑ Selected once it is), ▼ Done, next card on the card the pointer stands
 * on, ↺ Work again on the done card just before it, ⑂ Split on a card whose goal holds interruptions still to do, and
 * 📎 with how many files it has attached. */
function CardActionsView($: EngineInterface, e: AbovePromptEvent, prompt: QueuedPrompt, isSelected: boolean, role: PointerRole, pointer: CardPointer) {
  const elements = $.ui.resolve(e)
  const { Box, Text } = elements
  return (
    <Box key={`card-actions-${prompt.id}`} flexDirection="row" flexWrap="wrap" alignItems="center" gap={2} width="100%">
      {QuietButtonView(elements, `select-${prompt.id}`, isSelected ? '☑ Selected' : '☐ Select', () => toggleSelected($, prompt.id))}
      {role === 'current' && QuietButtonView(elements, `pointer-down-${prompt.id}`, '▼ Done, next card', pointer.down)}
      {role === 'before' && QuietButtonView(elements, `pointer-up-${prompt.id}`, '↺ Work again', pointer.up)}
      {hasInterruptionsToDo(prompt) && QuietButtonView(elements, `split-${prompt.id}`, '⑂ Split', () => splitGoal($, prompt))}
      {(prompt.attachments ?? []).length > 0 && <Text key={`attached-${prompt.id}`} dimColor>{`📎${prompt.attachments!.length}`}</Text>}
    </Box>
  )
}


/** A card's step count in its lead, in a box of one width, so every title starts at one x: 3/4, dim, a press on it
 * opening or folding the card's steps; + to add a step while the card has none. */
function StepCountView($: EngineInterface, e: AbovePromptEvent, prompt: QueuedPrompt) {
  const elements = $.ui.resolve(e)
  const { Box } = elements
  const steps = prompt.steps ?? []
  return (
    <Box key={`steps-box-${prompt.id}`} width={COUNT_COLUMNS} flexShrink={0}>
      {steps.length > 0
        ? QuietButtonView(elements, `steps-${prompt.id}`, progressOf(steps), () => toggleCardOpen($, prompt))
        : QuietButtonView(elements, `steps-${prompt.id}`, '+', () => addStep($, prompt))}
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

/** A line's controls, in a box of one width at the line's right end, in one order on every line: a card's or step's ✕ ↵
 * ↑ ↓, a decision's ⧉ ✓, so they stand at one x. In the Outstanding box, which is narrower by its border, the box is
 * that width at least and grows to its controls, taking the room from the title, so the last control stays inside the
 * border: staying inside it comes before lining up with the cards. */
function ControlsView($: EngineInterface, e: AbovePromptEvent, key: string, controls: RenderChildren[], isFixed = true) {
  const { Box } = $.ui.resolve(e)
  return (
    <Box key={key} width={isFixed ? CONTROLS_COLUMNS : undefined} minWidth={isFixed ? undefined : CONTROLS_COLUMNS} flexShrink={0} flexDirection="row" alignItems="center">
      {controls}
    </Box>
  )
}

/** One glyph of a controls box, such as ✕ or ↵: dim, in a box of its own GLYPH_COLUMNS wide that the press lands on,
 * held in a plain Button as a pressed title is, so the desktop draws no native button around it, whose padding made ✕ and
 * ↵ fill an 8-cell controls box and pushed ↑ and ↓ out of sight. The pointer over it lights its box; words names what
 * it does for a reader of the button, and no tip shows (the person, 2026-12-11: "kill tooltips"). */
function GlyphButtonView(elements: ReturnType<EngineInterface['ui']['resolve']>, key: string, glyph: string, words: string, onPress: (press: { surface: RenderSurface }) => unknown) {
  const { Box, Button, Text } = elements
  return (
    <Button key={key} plain label={words} onPress={onPress}>
      <Box key={`${key}-glyph`} width={GLYPH_COLUMNS} flexShrink={0} justifyContent="center" hover={{ backgroundColor: GLYPH_HOVER_TINT }}>
        <Text dimColor>{glyph}</Text>
      </Box>
    </Button>
  )
}

/** The tint behind a controls glyph under the pointer: lighter than a line's own hover tint, which it stands on. */
const GLYPH_HOVER_TINT = '#45454D'

/** One control of a line: plain words, dim until the pointer is over its line, with no tip. */
function QuietButtonView(elements: ReturnType<EngineInterface['ui']['resolve']>, key: string, label: string, onPress: (press: { surface: RenderSurface }) => unknown) {
  const { Button } = elements
  return <Button key={key} plain dimColor hover={{ dimColor: false }} label={label} onPress={onPress} />
}

/** A title as the band draws it: on one line, without a mark such as [decision required] or a number before it, and cut
 * at a word with one … when it runs past its title box, never inside a word. */
function shownTitleOf(title: string): string {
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
function titleOf(prompt: QueuedPrompt): string {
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
        LaidOutTextView($, e, `card-text-words-${prompt.id}`, prompt.text, Boolean(prompt.is_done)), () => editPrompt($, prompt))}
    </Box>
  )
}

/** A card's or a step's words as the person reads them: a title line, then each section and point on a line of its
 * own, and its references last on a line of their own, dim, as `laidOutText` lays them out. */
function LaidOutTextView($: EngineInterface, e: AbovePromptEvent, key: string, words: string, isDim: boolean) {
  const { Box, Text } = $.ui.resolve(e)
  const { lines, references } = laidOutText(words)
  return (
    <Box key={`${key}-laid-out`} flexDirection="column" flexShrink={1} minWidth={0}>
      <Text key={key} wrap="wrap" dimColor={isDim}>{lines}</Text>
      {references && <Box key={`${key}-references`}><Text wrap="wrap" dimColor>{references}</Text></Box>}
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
      <Button key="queue-edit-cancel" label="✕" onPress={() => cancelEdit($)} />
    </Box>
  )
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
  const reviewed = reviewedCardsOf(state, items)
  const picture = 'Svg' in elements
    ? <elements.Svg key={`robot-${number}`} source={robotOfKindSvgOf(kind, place, standing)} alt={`${name}, a ${kind ? `${kind} ` : ''}robot`} width={ROBOT_PIXELS} height={ROBOT_PIXELS} />
    : <Text key={`robot-${number}`} color={colour}>🤖</Text>
  const count = `${items.filter(item => item.is_done).length}/${items.length}`
  const theme = byRobotName(state.themes, name)
  const topic = topicOf(theme)
  const isEditingTopic = state.editing?.target === 'topic' && state.editing.robot === name
  const isEditingName = state.editing?.target === 'robot' && state.editing.robot === name
  const isPaused = state.pausedRobots.some(paused => paused.trim().toLowerCase() === name.trim().toLowerCase())

  // The picture, the count, the name and the topic are each a Button holding what it draws, so a press lands on that
  // alone. The name's and the topic's boxes open on a line of their own under the robot's line, as wide as the chat: on
  // the line itself they had only the room the name and the count left, and wrapped a theme onto many short lines.
  return (
    <Box key={`agent-robot-${number}`} flexDirection="column" width="100%">
      <Box key={`agent-robot-row-${number}`} flexDirection="row" alignItems="center" gap={1} width="100%" hover={{ backgroundColor: HOVER_TINT }}>
        <Box key={`robot-box-${number}`} flexShrink={0}>
          <Button key={`collapse-agent-${number}`} plain label={name} onPress={() => toggleAgentQueue($, place)}>{picture}</Button>
        </Box>
        <Box key={`agent-progress-box-${number}`} flexShrink={0}>
          {QuietButtonView(elements, `agent-progress-${number}`, count, () => toggleAgentQueue($, place))}
        </Box>
        <Box key={`agent-name-box-${number}`} flexShrink={0}>
          {PressedWordsView($, e, `agent-name-${number}`, name, <Text bold color={colour}>{name}</Text>, () => editRobotName($, name))}
        </Box>
        {isPaused && <Box key={`agent-paused-box-${number}`} flexShrink={0}>{GlyphButtonView(elements, `start-agent-${number}`, '▶', 'Start it', () => startRobot($, name))}</Box>}
        {isPaused && <Box key={`agent-paused-${number}`} flexShrink={0}><Text color={LOOK.human}>paused</Text></Box>}
        {state.isSessionPerRobot && <Box key={`agent-session-box-${number}`} flexShrink={0}>{RobotSessionView(elements, number, ofRobotNamed(state.robotSessions, name))}</Box>}
        <Box key={`agent-theme-box-${number}`} flexGrow={1} flexShrink={1} minWidth={0}>
          {PressedWordsView($, e, `agent-theme-${number}`, topic || 'add a topic',
            <Text wrap="truncate-end" dimColor>{shownTopicOf(topic) || 'add a topic'}</Text>, () => editTopic($, name, theme))}
        </Box>
        {ControlsView($, e, `agent-controls-${number}`, [
          reviewed.length > 0
            ? GlyphButtonView(elements, `accept-agent-${number}`, '✓', 'Accept all its reviews', () => acceptRobotReviews($, name, reviewed))
            : null,
          isPaused ? null : GlyphButtonView(elements, `pause-agent-${number}`, '⏸', 'Pause it', () => pauseRobot($, name)),
          IconButtonView(elements, { key: `flush-agent-${number}`, svg: FLUSH_SVG, glyph: '⇣', alt: 'Clear its done cards' }, () => flushRobot($, name)),
          state.isSessionPerRobot ? GlyphButtonView(elements, `session-agent-${number}`, '+', 'Give it a session', () => askRobotSession($, name)) : null,
        ])}
      </Box>
      {(isEditingName || isEditingTopic) && (
        <Box key={`agent-edit-line-${number}`} flexDirection="row" width="100%">{EditBoxView($, e, state.editing!)}</Box>
      )}
    </Box>
  )
}

/** With session per robot on, the session a robot works in, after its name; one with none is not started, and asks for
 * one with the + at its line's end, in the person's colour. */
function RobotSessionView(elements: ReturnType<EngineInterface['ui']['resolve']>, number: number, session: RobotSessionJson | undefined) {
  const { Text } = elements
  return session
    ? <Text key={`agent-session-${number}`} dimColor>{`⎇ ${session.session}`}</Text>
    : <Text key={`agent-session-${number}`} color={LOOK.human}>give it a session with its +</Text>
}

/** Where a robot stands, as its picture and name are coloured: asking while one of its cards has a decision waiting,
 * whatever else is so; working while its sub-agent is in a turn; idle otherwise, cards under way or not. */
function robotStandingOf(progress: string, isAsking: boolean): RobotStanding {
  if (isAsking) return 'asking'
  return progress === WORKING ? 'working' : 'idle'
}

/** The colour of a robot's name for where it stands, the same as its picture's. */
const STANDING_COLOURS: Record<RobotStanding, string> = { working: LOOK.accent, asking: LOOK.human, idle: IDLE_GREY }

/** What the cdd server answers for a robot by its name, such as its theme or what it waits on the person for, matched to
 * its name with no regard to case or outer spaces, as the queue matches robots; empty for a robot it names nothing for. */
function byRobotName(answered: Record<string, string>, name: string): string {
  return ofRobotNamed(answered, name) ?? ''
}

/** What the cdd server answers for the robot called name, matched as byRobotName matches it; none for a robot it names nothing for. */
function ofRobotNamed<T>(answered: Record<string, T>, name: string): T | undefined {
  const named = name.trim().toLowerCase()
  return Object.entries(answered).find(([robot]) => robot.trim().toLowerCase() === named)?.[1]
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
  const elements = $.ui.resolve(e)
  const { Box, Button, Text } = elements
  const count = state.waitingDecisions.length
  const reviewed = reviewedCardsOf(state, state.queue.prompts)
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
        {reviewed.length > 0 && (
          <Box key="outstanding-accept-box" flexGrow={1} flexDirection="row" justifyContent="flex-end">
            <Button key="outstanding-accept-all" plain label="Accept all reviews" onPress={() => acceptAllReviews($, reviewed)}>
              <Text color={LOOK.human}>✓ Accept all</Text>
            </Button>
          </Box>
        )}
      </Box>
      {state.isDecisionsShown && (
        IndentView($, e, 'outstanding-decisions-list', state.waitingDecisions.map(decision => DecisionView($, e, state, decision, 'outstanding')))
      )}
    </Box>
  )
}

/** The cards among cards with a review waiting on the person, a [human review] or [review summary] step, which Accept
 * all approves; a card asking a decision itself is the person's to answer, so it is left out. */
function reviewedCardsOf(state: DrawnQueue, cards: QueuedPrompt[]): QueuedPrompt[] {
  return cards.filter(card => state.waitingDecisions.some(decision => decision.item === card.id && decision.step > 0))
}

/** One decision waiting on the person, drawn the same under its card and in Outstanding decisions (scope keeps their
 * keys and their open states apart): its title, bold in the person's colour, which alone tells it from its card, at the
 * same left edge as its card's title, with no marker; folded until a press on the title opens it to the rest of its
 * question in the text's own colour and its answer box, under its title at the same edge, a press on the question or the
 * answer box opening the box to type in; in the controls box ⧉ to copy the question and, for a human step, ✓ to mark
 * it done. Under its card it stays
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
          GlyphButtonView(elements, `${key}-copy`, '⧉', 'Copy question', press => copyQuestion($, decision.question, press.surface)),
          decision.step > 0 && place !== -1
            ? GlyphButtonView(elements, `${key}-review`, '✓', 'Done', () => reviewStepDone($, prompts[place]!, decision.step - 1))
            : null,
        ], !isOutstanding)}
      </Box>
      {isOpen && (
        <Box key={`${key}-opened`} flexDirection="column" width="100%" rowGap="sm" paddingLeft={BODY_INDENT}>
          {DecisionContextView($, e, key, decision)}
          {rest.length > 0 && (rest.some(part => 'href' in part)
            ? QuestionView($, e, `${key}-question`, rest)
            : PressedWordsView($, e, `${key}-question-press`, 'Answer', QuestionView($, e, `${key}-question`, rest), () => answerDecision($, decision, scope)))}
          {AnswerLineView($, e, state, decision, scope)}
        </Box>
      )}
    </Box>
  )
}

/** How many of the steps done before a decision its context lists, the latest ones, so a long card stays readable. */
const CONTEXT_DONE_SHOWN = 5

/** What the person needs beside an opened decision's question to review it, dim above the question: the goal of its
 * card, the decision it follows with the person's own words for a card their answer opened, and the latest steps done
 * before it. A question alone, such as "Is a 2 s wait right?", cannot be reviewed. Nothing for a decision with none. */
function DecisionContextView($: EngineInterface, e: AbovePromptEvent, key: string, decision: WaitingDecision) {
  const { Box, Text } = $.ui.resolve(e)
  const context = decision.context
  if (!context) return null
  const done = context.done.slice(-CONTEXT_DONE_SHOWN)
  return (
    <Box key={`${key}-context`} flexDirection="column" width="100%">
      <Text key={`${key}-context-card`} wrap="wrap" dimColor>{`Card: ${context.card}`}</Text>
      {context.follows && <Text key={`${key}-context-follows`} wrap="wrap" dimColor>{`You answered "${context.follows.answer}" to: ${context.follows.question}`}</Text>}
      {done.length > 0 && <Text key={`${key}-context-done`} wrap="wrap" dimColor>{`Done so far:\n${done.map(step => `• ${firstSentence(step)}`).join('\n')}`}</Text>}
    </Box>
  )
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
 * links to a design canvas and names no node by its path, how to reach the step's story in its story explorer. */
function QuestionView($: EngineInterface, e: AbovePromptEvent, key: string, parts: QuestionPart[]) {
  const { Box, Link, Text } = $.ui.resolve(e)
  const howTo = canvasHowTo(parts)

  return (
    <Box key={key} flexDirection="column" width="100%">
      <Text wrap="wrap">
        {parts.flatMap((part, index) => ('href' in part
          ? [<Link key={`${key}-link-${index}`} href={part.href} />]
          : storyPathRuns(readableLines(part.words)).map((run, at) => (run.isPath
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
 * [human review] or [review summary] is no step here once it is the card's decision, drawn after the steps; a question
 * behind work not done is drawn here as a step to come, as it asks the person nothing yet. Once three or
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
  // The step pointer moves from the marks: the mark of the step it stands on marks it done, and the mark of the done
  // step just before it, the last step once every step is done, works that step again.
  const roleOf = (index: number): PointerRole => (index === pointer ? 'current' : index === pointer - 1 ? 'before' : null)

  return (
    <Box key={`steps-of-${prompt.id}`} flexDirection="column" width="100%">
      {isFolding && DoneStepsLineView($, e, prompt, pointer, isDoneShown)}
      {steps.map((step, index) => (isDecisionStep(state, prompt, step, index) || (isFolding && !isDoneShown && index < pointer) ? null : StepView($, e, state, prompt, step, index,
        roleOf(index), roleOf(index) === 'current' ? down : up)))}
      <Box key={`add-step-line-${prompt.id}`} position="relative" flexDirection="row" alignItems="center" gap={1} width="100%">
        {isAddingStepTo(state.editing, prompt)
          ? EditBoxView($, e, state.editing!)
          : QuietButtonView(elements, `add-step-${prompt.id}`, '+', () => addStep($, prompt))}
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
      <Button key={`done-steps-${prompt.id}`} plain dimColor hover={{ dimColor: false }} label={label} onPress={() => toggleDoneSteps($, prompt.id)} />
    </Box>
  )
}

/** One task under its card: its mark and text, the CDD tool it names beside the text, and its controls box at the
 * line's right end, ✕ ↵ ↑ ↓, dim until the pointer is over them. A press on its text changes it. The mark of the step
 * the pointer stands on marks it done and goes on to the next; the mark of the done step just before it works that step
 * again. */
function StepView($: EngineInterface, e: AbovePromptEvent, state: DrawnQueue, prompt: QueuedPrompt, step: PromptStep, index: number, role: PointerRole, onPointer: () => void) {
  const elements = $.ui.resolve(e)
  const { Box, Button, Text } = elements
  const number = index + 1
  const isEditing = state.editing?.target === 'step' && state.editing.item === prompt.id && state.editing.step === number
  const markKey = role === 'current' ? `step-pointer-down-${prompt.id}` : role === 'before' ? `step-pointer-up-${prompt.id}` : `step-mark-${prompt.id}-${number}`
  const mark = <Button key={markKey} plain dimColor={step.state === 'done'} label={STEP_MARK[step.state]} onPress={role !== null ? onPointer : () => {}} />

  return (
    <Box key={`step-row-${prompt.id}-${number}`} flexDirection="row" alignItems="center" gap={1} width="100%" hover={{ backgroundColor: HOVER_TINT }}>
      {isEditing
        ? EditBoxView($, e, state.editing!)
        : <Box position="relative" flexGrow={1} flexShrink={1} minWidth={0} flexDirection="row" gap={1}>
            <Box flexShrink={0}>
              {mark}
            </Box>
            <Box flexShrink={1} minWidth={0}>
              {PressedWordsView($, e, `step-text-${prompt.id}-${number}`, step.text,
                LaidOutTextView($, e, `step-${prompt.id}-${number}`, step.text, step.state === 'done'), () => editStep($, prompt, index))}
            </Box>
            {DirectionMarksView(elements, `step-direction-${prompt.id}-${number}`, step.direction, step.state === 'done')}
          </Box>}
      {!isEditing && ControlsView($, e, `step-controls-${prompt.id}-${number}`, [
        GlyphButtonView(elements, `remove-step-${prompt.id}-${number}`, '✕', 'Remove step', () => removeStep($, prompt, index)),
        GlyphButtonView(elements, `send-now-step-${prompt.id}-${number}`, '↵', 'Send to the chat', () => sendStepNow($, prompt, index)),
        GlyphButtonView(elements, `up-step-${prompt.id}-${number}`, '↑', 'Move step up', () => moveStep($, prompt, index, index - 1)),
        GlyphButtonView(elements, `down-step-${prompt.id}-${number}`, '↓', 'Move step down', () => moveStep($, prompt, index, index + 1)),
      ])}
    </Box>
  )
}

/** Whether a step is the person's, marked [human review] or [review summary], and drawn as its card's decision: a summary
 * always, as a reviewer adds it once the work is done; a question while the cdd server lists it among the decisions
 * waiting, and as an answered decision once done. A question the work has not reached is drawn among the card's steps. */
function isDecisionStep(state: DrawnQueue, prompt: QueuedPrompt, step: PromptStep, index: number): boolean {
  if (/^\s*\[review summary\]/.test(step.text)) return true
  if (!/^\s*\[human review\]/.test(step.text)) return false
  return step.state === 'done' || state.waitingDecisions.some(decision => decision.item === prompt.id && decision.step === index + 1)
}
