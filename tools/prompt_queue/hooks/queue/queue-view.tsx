import type { EngineInterface, RenderChildren, RenderInput } from 'claude-code'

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
  toggleSteps,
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
  isHumanStep,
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
  toggleOutstandingDecisions,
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
} from './icon-button-view'

type AbovePromptEvent = RenderInput<'AbovePrompt'>

/**
 * The columns kept for + while it is hidden, so revealing it changes no size and the stack image stays where it is:
 * a revealed Box that resized the row made the stack image vanish on the desktop.
 */
const ADD_COLUMNS = 3

/** The columns kept before a card's text for its task button, 3/3 or +, so every card's text starts in one place. */
const TASK_BUTTON_COLUMNS = 6

/** A space the desktop never collapses: a label of ordinary spaces shrinks to nothing, so its button takes no press. */
const NO_BREAK_SPACE = ' '

/** The invisible button's label over a card: blank and wider than any card, so its press area covers the whole card. */
const CARD_PRESS_AREA = NO_BREAK_SPACE.repeat(200)

/** The invisible button's label over a task box: blank and as wide as the box. */
const TASK_PRESS_AREA = NO_BREAK_SPACE.repeat(TASK_BUTTON_COLUMNS)

/** The columns the card's ☐ ↵ ✎ ↑ ↓ ✕ bar takes: it floats over the card's right end, this far left of its right edge. */
const CARD_BAR_COLUMNS = 27

/** The columns split adds to the card's bar, on a card whose goal holds an interruption still to do. */
const SPLIT_BUTTON_COLUMNS = 4

/** How many finished steps a card holds before they fold into one line, so a goal that gathered many shows its work to do. */
const FOLD_DONE_STEPS_FROM = 3

/** The mark before a step for where it stands: done, being worked, or not started. */
const STEP_MARK = { done: '✓', in_progress: '▸', pending: '○' } as const

/** The mark before a human step not done yet, the person's to look at or decide, drawn in its own colour to stand out. */
const HUMAN_STEP_MARK = '◆'


/**
 * Its own box above the chat bar. At rest it shows only the stack image, the count drawn on it, and the pointer over
 * the box reveals + beside it; the stack image opens the queue as a stack of task cards with the other controls. The
 * controls sit at the bottom, next to the chat bar, and the cards open above them, so no button moves as it opens.
 */
export function QueueView($: EngineInterface, e: AbovePromptEvent, state: QueueState, brief: RobotBriefClient) {
  const elements = $.ui.resolve(e)
  const { Box, Text } = elements
  const { queue } = state
  if (!state.isOn) {
    return (
      <Box key="prompt-queue" flexDirection="row" alignSelf="flex-start" paddingX={1}>
        {IconButtonView(elements, powerIcon(state), () => toggleQueueOn($))}
      </Box>
    )
  }

  return (
    <Box key="prompt-queue" flexDirection="column" rowGap="sm" alignSelf="flex-start"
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
            : <Box display="none" hover={{ display: 'flex' }}>{IconButtonView(elements, ADD_ICON, () => queueDraft($))}</Box>}
        </Box>
        {state.isExpanded && IconButtonView(elements, playIcon(state), () => togglePlaying($))}
        {state.isExpanded && IconButtonView(elements, subAgentsIcon(state), () => toggleSubAgentMode($))}
        {state.isExpanded && state.selected.length > 0 && IconButtonView(elements, sendToChatIcon(state), () => toggleChatChoices($))}
        {state.isExpanded && IconButtonView(elements, fullRunIcon(state), () => toggleFullRunForm($))}
        {state.isExpanded && IconButtonView(elements, FLUSH_ICON, () => flushQueue($))}
        {state.isExpanded && RobotBriefView($, e, brief)}
      </Box>
    </Box>
  )
}

/** On while the queue is on: the icon says what a press does next. */
function powerIcon(state: QueueState): Icon {
  return state.isOn
    ? { key: 'queue-power', svg: POWER_SVG, glyph: '⏻', tip: 'Stop', isOn: true }
    : { key: 'queue-power', svg: POWER_SVG, glyph: '⏻', tip: 'Start' }
}

function stackIcon(state: QueueState): Icon {
  const tip = state.isExpanded ? 'Collapse' : 'Open'
  return { key: 'queue-stack', svg: stackSvgOf(state.queue.size), glyph: `≡${state.queue.size}`, tip, isOn: state.isExpanded }
}

/** Play while paused, pause while playing: the icon shows what a press does next. */
function playIcon(state: QueueState): Icon {
  return state.isPlaying
    ? { key: 'queue-play', svg: PAUSE_SVG, glyph: '‖', tip: 'Pause', isOn: true }
    : { key: 'queue-play', svg: PLAY_SVG, glyph: '▶', tip: 'Play' }
}

function subAgentsIcon(state: QueueState): Icon {
  return { key: 'queue-sub-agents', svg: SUB_AGENTS_SVG, glyph: '⑂', tip: 'Robots', isOn: state.isSubAgentMode }
}

function sendToChatIcon(state: QueueState): Icon {
  const count = state.selected.length
  return { key: 'queue-send-to-chat', svg: SEND_TO_CHAT_SVG, glyph: `⇢${count}`, tip: 'Send', isOn: state.chatChoices !== null }
}

/** The chats the selected cards may go to, one button each by the name the app shows for it; picking one sends them. */
function ChatChoicesView($: EngineInterface, e: AbovePromptEvent, state: QueueState) {
  const { Box, Button, Text } = $.ui.resolve(e)
  const chats = state.chatChoices ?? []

  return (
    <Box key="chat-choices" flexDirection="row" flexWrap="wrap" gap={1} alignItems="center">
      <Text color={LOOK.muted}>{chats.length > 0 ? `Send ${state.selected.length} cards to:` : 'No other chat is connected to send the cards to'}</Text>
      {chats.map(chat => <Button key={`send-to-chat-${chat.id}`} label={chat.name} onPress={() => sendSelectedToChat($, chat.id)} />)}
    </Box>
  )
}

function fullRunIcon(state: QueueState): Icon {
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
function QueueListView($: EngineInterface, e: AbovePromptEvent, state: QueueState) {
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

/** A stack of the queue's cards, each with its steps open under it when they are opened. A card keeps its place in the
 * whole queue, so its ↑ and ↓ move it there. The current card is the first waiting to be done, or the last when none
 * waits; its ▲ shows only while the card just before the pointer is done, and opens that card again. */
function CardsView($: EngineInterface, e: AbovePromptEvent, state: QueueState, prompts: QueuedPrompt[]) {
  const { Box } = $.ui.resolve(e)
  const all = state.queue.prompts
  const pointer = pointerOf(prompts)
  const isAllDone = pointer === prompts.length
  const current = isAllDone ? prompts.length - 1 : pointer
  const arrowsOf = (prompt: QueuedPrompt) =>
    PointerArrowsView($, e, cardBeforePointer(prompts) ? `pointer-up-${prompt.id}` : '', isAllDone ? '' : `pointer-down-${prompt.id}`, () => movePointerUp($, prompts), () => movePointerDown($, prompts))

  return (
    <Box flexDirection="column" rowGap="sm" width="100%">
      {prompts.map((prompt, place) => (
        <Box key={`card-${prompt.id}`} flexDirection="column" width="100%">
          {CardView($, e, state, prompt, all.indexOf(prompt), neighboursOf(all, prompts, place), place === current ? arrowsOf(prompt) : null)}
          {prompt.is_open && CardTextView($, e, state, prompt)}
          {state.waitingDecisions.filter(decision => decision.item === prompt.id).map(decision => DecisionView($, e, state, decision, 'card', ''))}
          {state.openSteps.includes(prompt.id) && ((prompt.steps ?? []).length > 0 || isAddingStepTo(state.editing, prompt)) && StepsView($, e, state, prompt)}
        </Box>
      ))}
    </Box>
  )
}

/** The step pointer's ▲ and ▼, lying over the left end of the step it stands on, as a card's pointer lies over the card,
 * so they take no room from the step's text. */
function PointerOverlayView($: EngineInterface, e: AbovePromptEvent, arrows: ReturnType<typeof PointerArrowsView> | null) {
  const { Box } = $.ui.resolve(e)

  // Drawn on every line, with or without the arrows, so every line takes the same gap and the texts line up.
  return (
    <Box position="relative" width={0} height={0} flexShrink={0} alignSelf="center">
      {arrows && <Box position="absolute" top={0} bottom={0} left={0} flexDirection="row" alignItems="center">{arrows}</Box>}
    </Box>
  )
}

/** The pointer's ▲ and ▼ on a solid grey bar, shown while the pointer is over its card or step, as ↵ ✎ ↑ ↓ ✕ are. */
function PointerArrowsView($: EngineInterface, e: AbovePromptEvent, upKey: string, downKey: string, onUp: () => void, onDown: () => void = () => {}) {
  const elements = $.ui.resolve(e)
  const { Box, Button } = elements

  return (
    <Box flexDirection="row" flexShrink={0} gap={1} backgroundColor={LOOK.popover} borderStyle="round" borderColor={LOOK.popover} paddingX="xs" display="none" hover={{ display: 'flex' }}>
      {upKey !== '' && TipView(elements, upKey, 'Previous', <Button key={upKey} label="▲" onPress={onUp} />)}
      {downKey !== '' && TipView(elements, downKey, 'Next', <Button key={downKey} label="▼" onPress={onDown} />)}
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

/** One card, the same in the single queue and in a robot's queue: pressing it edits it, and the pointer over it shows
 * its buttons over its right end. */
function CardView($: EngineInterface, e: AbovePromptEvent, state: QueueState, prompt: QueuedPrompt, index: number, neighbours: Neighbours, pointer: ReturnType<typeof PointerArrowsView> | null) {
  const { Box, Text, Button } = $.ui.resolve(e)
  const isEditing = state.editing?.target === 'card' && state.editing.item === prompt.id
  const isWorking = pointer !== null
  const progress = progressOf(prompt.steps)
  const isFinished = Boolean(prompt.is_done)

  return (
    <Box key={`card-row-${prompt.id}`} flexDirection="row" justifyContent="space-between" alignItems="center" gap={1} width="100%">
      <Box width={TASK_BUTTON_COLUMNS} flexShrink={0}>
        {progress !== ''
          ? TaskButtonView($, e, `steps-${prompt.id}`, progress, '', () => toggleSteps($, prompt.id))
          : TaskButtonView($, e, `steps-${prompt.id}`, '+', 'Add', () => addStep($, prompt))}
      </Box>
      {state.selected.includes(prompt.id) && <Box key={`selected-${prompt.id}`}><Text color={LOOK.accent}>☑</Text></Box>}
      {(prompt.attachments ?? []).length > 0 && <Text key={`attached-${prompt.id}`} color={LOOK.muted}>{`📎${prompt.attachments!.length}`}</Text>}
      <Box position="relative" flexGrow={1} flexShrink={1} minWidth={0} flexDirection="row" alignItems="center" paddingX={1}
        backgroundColor={LOOK.card} borderStyle="round" borderColor={isWorking ? LOOK.accent : LOOK.card}>
        {isEditing
          ? EditBoxView($, e, state.editing!)
          : <Box flexGrow={1} flexShrink={1} minWidth={0}>
              <Text wrap="wrap" color={isWorking ? LOOK.accent : undefined} bold={isWorking} underline={isWorking} dimColor={isFinished}>
                {`${prompt.is_open ? '▾' : '▸'} ${index + 1}. ${titleOf(prompt)}`}
              </Text>
            </Box>}
        {!isEditing && PressAreaView($, e, `card-title-${prompt.id}`, CARD_PRESS_AREA, () => toggleCardOpen($, prompt), isFinished)}
        {pointer && (
          <Box position="absolute" top={0} bottom={0} left={1} flexDirection="row" alignItems="center">{pointer}</Box>
        )}
        {!isEditing && (
          <Box position="relative" width={0} height={0} flexShrink={0} alignSelf="center">
            <Box position="absolute" top={0} bottom={0} left={-(CARD_BAR_COLUMNS + (hasInterruptionsToDo(prompt) ? SPLIT_BUTTON_COLUMNS : 0))} flexDirection="row" alignItems="center">
              <Box flexDirection="row" alignItems="center" gap={1}
                display="none" hover={{ display: 'flex' }} backgroundColor={LOOK.popover} borderStyle="round" borderColor={LOOK.popover} paddingX="xs">
                {CardButtonsView($, e, prompt, index, neighbours, state.selected.includes(prompt.id))}
              </Box>
            </Box>
          </Box>
        )}
      </Box>
    </Box>
  )
}

/** A card's one-sentence title, as the cdd server gives it; a card the server has not titled shows its text's first
 * sentence, so every card reads as one short line. */
export function titleOf(prompt: QueuedPrompt): string {
  return prompt.title || prompt.text.replace(/\s+/g, ' ').split(/(?<=[.?!])\s/)[0]!.slice(0, TITLE_COLUMNS)
}

/** The most columns a title takes, as the cdd server cuts them (TITLE_COLUMNS in prompt_queue.py). */
const TITLE_COLUMNS = 80

/** An open card's whole text under its title, from the same left edge as its steps and as wide as the band, so it no
 * longer wraps in a narrow column; a press on it, or on the … beside it, edits the card. */
function CardTextView($: EngineInterface, e: AbovePromptEvent, state: QueueState, prompt: QueuedPrompt) {
  const { Box, Text } = $.ui.resolve(e)
  if (state.editing?.target === 'card' && state.editing.item === prompt.id) return null
  return (
    <Box key={`card-whole-text-${prompt.id}`} position="relative" flexDirection="row" width="100%">
      <Box flexGrow={1} flexShrink={1} minWidth={0}>
        <Text wrap="wrap" dimColor={Boolean(prompt.is_done)}>{prompt.text}</Text>
      </Box>
      {PressAreaView($, e, `card-text-${prompt.id}`, CARD_PRESS_AREA, () => editPrompt($, prompt))}
    </Box>
  )
}

/** A card's task button, 3/5 or +, centred on a solid grey box the task column's width, so every card's task button
 * is one width whatever its label; a tip only when one is given, since the count needs none. */
function TaskButtonView($: EngineInterface, e: AbovePromptEvent, key: string, label: string, tip: string, onPress: () => void) {
  const elements = $.ui.resolve(e)
  const { Box, Text } = elements

  return (
    <Box key={`${key}-box`} position="relative" width={TASK_BUTTON_COLUMNS} flexDirection="row" justifyContent="center" alignItems="center"
      backgroundColor={LOOK.keyCap} borderStyle="round" borderColor={LOOK.keyCap}>
      <Text>{label}</Text>
      {PressAreaView($, e, key, TASK_PRESS_AREA, onPress)}
      {tip !== '' && TipLabelView(elements, tip)}
    </Box>
  )
}

/** An invisible button over the whole of a rounded box, so a press anywhere on the box lands: the box draws the shape
 * and the text, the button only takes the press. */
function PressAreaView($: EngineInterface, e: AbovePromptEvent, key: string, area: string, onPress: () => void, dimColor = false) {
  const { Box, Button } = $.ui.resolve(e)

  return (
    <Box position="absolute" top={0} bottom={0} left={0} right={0}>
      <Button key={key} plain label={area} dimColor={dimColor} onPress={onPress} />
    </Box>
  )
}

/** What a box shows with a see-through press over the whole of it, cut off at the box's own edge, so a press there lands
 * on it and on nothing beside it. */
function ClippedPressView($: EngineInterface, e: AbovePromptEvent, boxKey: string, key: string, shown: RenderChildren, onPress: () => void) {
  const { Box } = $.ui.resolve(e)

  return (
    <Box key={boxKey} position="relative" overflow="hidden" flexShrink={0}>
      {shown}
      {PressAreaView($, e, key, CARD_PRESS_AREA, onPress)}
    </Box>
  )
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
    TipView(elements, `select-${prompt.id}`, isSelected ? 'Unselect' : 'Select', <Button key={`select-${prompt.id}`} label={isSelected ? '☑' : '☐'} onPress={() => toggleSelected($, prompt.id)} />),
    TipView(elements, `send-now-${prompt.id}`, 'Send', <Button key={`send-now-${prompt.id}`} label="↵" onPress={() => sendNow($, prompt)} />),
    TipView(elements, `up-${prompt.id}`, 'Up', <Button key={`up-${prompt.id}`} label="↑" onPress={() => movePrompt($, index, neighbours.above)} />),
    TipView(elements, `down-${prompt.id}`, 'Down', <Button key={`down-${prompt.id}`} label="↓" onPress={() => movePrompt($, index, neighbours.below)} />),
    TipView(elements, `remove-${prompt.id}`, 'Remove', <Button key={`remove-${prompt.id}`} label="✕" onPress={() => removePrompt($, prompt.id)} />),
    ...(hasInterruptionsToDo(prompt)
      ? [TipView(elements, `split-${prompt.id}`, 'Split', <Button key={`split-${prompt.id}`} label="⑂" onPress={() => splitGoal($, prompt)} />)]
      : []),
  ]
}

/** Sub-agent mode, in the place of the queue's list: the robots one under another, each open robot's queue right under
 * its own line at the band's full width, so a card's steps push the robots below it down rather than squeezing beside
 * them. The cards no robot has, such as the person's interruptions, show under the robots at the same width. */
function AgentColumnsView($: EngineInterface, e: AbovePromptEvent, state: QueueState) {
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
function AgentQueueView($: EngineInterface, e: AbovePromptEvent, state: QueueState, task: SubAgentTask, place: number) {
  if (!state.expandedAgents.includes(place)) {
    return null
  }
  const { Box } = $.ui.resolve(e)
  return (
    <Box key={`agent-column-${place + 1}`} flexDirection="column" width="100%" rowGap="sm" paddingLeft={NESTED_INDENT}>
      {CardsView($, e, state, robotPromptsOf(state.queue.prompts, task, place))}
    </Box>
  )
}

/** One robot on its own line, read as ▸ name - topic - progress, folded until opened: ▸, ▾ while open, and the robot
 * each open its queue under its line and close it again, its name and its topic in full, each of which a press opens a box to edit, how many of its items are
 * done, such as 3/5, which opens and closes its queue as the robot does, and where it stands, done, working or not
 * started, read from its cards (robotStateOf). While one of its cards has a decision waiting, a question or a review
 * summary, as the decisions listed at the top of the band are, its name and its robot turn yellow, the person's colour,
 * and the line says nothing more; otherwise the name's colour
 * shows whether the robot's cards are open or closed. */
function AgentRobotView($: EngineInterface, e: AbovePromptEvent, state: QueueState, task: SubAgentTask, place: number) {
  const elements = $.ui.resolve(e)
  const { Box, Button, Text } = elements
  const number = place + 1
  const name = agentNameOf(task, place)
  const isOpen = state.expandedAgents.includes(place)
  const items = robotPromptsOf(state.queue.prompts, task, place)
  const kind = byRobotName(state.kinds, name) as RobotKind
  const isAsking = state.waitingDecisions.some(decision => items.some(item => item.id === decision.item))
  const picture = 'Svg' in elements
    ? <elements.Svg key={`robot-${number}`} source={robotOfKindSvgOf(kind, place, isAsking)} alt={`${name}, a ${kind ? `${kind} ` : ''}robot`} width={ROBOT_PIXELS} height={ROBOT_PIXELS} />
    : <Text key={`robot-${number}`} color={isAsking ? LOOK.human : LOOK.accent}>🤖</Text>

  const progress = `${items.filter(item => item.is_done).length}/${items.length} ${robotStateOf(items, state.startedRobots.includes(name))}`
  const theme = byRobotName(state.themes, name)
  const topic = topicOf(theme)
  const isEditingTopic = state.editing?.target === 'topic' && state.editing.robot === name
  const isEditingName = state.editing?.target === 'robot' && state.editing.robot === name

  // The robot's picture and its name each take their presses through a see-through press cut off at their own edge: a
  // press laid over the whole line reached past the picture on the desktop, as a native button does, and took the
  // name's press. The picture and the count open the robot's queue; the name and the topic open a box to edit them.
  // The name's and the topic's boxes open on a line of their own under the robot's line, as wide as the chat: on the
  // line itself they had only the room the name and the count left, and wrapped a theme onto many short lines.
  return (
    <Box key={`agent-robot-${number}`} flexDirection="column" width="100%">
      <Box key={`agent-robot-row-${number}`} flexDirection="row" alignItems="center" gap={1} width="100%">
        <Button key={`agent-fold-${number}`} plain label={isOpen ? '▾' : '▸'} onPress={() => toggleAgentQueue($, place)} />
        {ClippedPressView($, e, `robot-box-${number}`, `collapse-agent-${number}`, picture, () => toggleAgentQueue($, place))}
        {ClippedPressView($, e, `agent-name-box-${number}`, `agent-name-${number}`,
          <Text bold color={isAsking ? LOOK.human : isOpen ? LOOK.accent : LOOK.muted}>{name}</Text>, () => editRobotName($, name))}
        <Text color={LOOK.muted}>-</Text>
        <Box key={`agent-theme-box-${number}`} position="relative" overflow="hidden" flexGrow={1} flexShrink={1} minWidth={0}>
          <Text wrap="wrap" dimColor>{topic || 'add a topic'}</Text>
          {PressAreaView($, e, `agent-theme-${number}`, CARD_PRESS_AREA, () => editTopic($, name, theme))}
        </Box>
        <Text color={LOOK.muted}>-</Text>
        <Button key={`agent-progress-${number}`} plain dimColor label={progress} onPress={() => toggleAgentQueue($, place)} />
        {IconButtonView(elements, { key: `flush-agent-${number}`, svg: FLUSH_SVG, glyph: '⇣', tip: 'Flush' }, () => flushRobot($, name))}
      </Box>
      {(isEditingName || isEditingTopic) && (
        <Box key={`agent-edit-line-${number}`} flexDirection="row" width="100%">{EditBoxView($, e, state.editing!)}</Box>
      )}
    </Box>
  )
}

/** What the cdd server answers for a robot by its name, such as its theme or what it waits on the person for, matched to
 * its name with no regard to case or outer spaces, as the queue matches robots; empty for a robot it names nothing for. */
function byRobotName(answered: Record<string, string>, name: string): string {
  const named = name.trim().toLowerCase()
  return Object.entries(answered).find(([robot]) => robot.trim().toLowerCase() === named)?.[1] ?? ''
}

/** A robot's theme as the band shows it, whole, without its outer spaces. */
function topicOf(theme: string): string {
  return theme.trim()
}

/** Where a robot stands, read from its own cards: done once every card is done; working while the queue saw its
 * sub-agent launched or one of its open cards has a step done or under way, since a robot launched before the queue
 * could see it still moves its cards; not started only when none of that is so. */
function robotStateOf(items: { is_done?: boolean; steps?: { state: string }[] }[], isLaunched: boolean): string {
  if (items.length > 0 && items.every(item => item.is_done)) return DONE
  const hasBegun = items.some(item => !item.is_done && (item.steps ?? []).some(step => step.state !== 'pending'))
  return isLaunched || hasBegun ? WORKING : NOT_STARTED
}

/** Beside a robot whose cards are all done. */
const DONE = 'done'
/** Beside a robot that is working its cards. */
const WORKING = 'working'
/** Beside a robot with cards to do that nothing has begun: a name on a card is not a robot that runs. */
const NOT_STARTED = 'not started'

/** About two lines tall, in the desktop's pixels: a robot stands out over its column. */
const ROBOT_PIXELS = 28

/** Every decision waiting on the person, in one section at the top of the band: one box holding its heading, ▸
 * Outstanding decisions (3), with no ◆, and, once opened as a robot's section opens to its cards, each decision indented
 * under the heading inside the same box, marked ◆ as under its card, with its card's number before its title. Folded,
 * the box holds the heading alone. */
function OutstandingDecisionsView($: EngineInterface, e: AbovePromptEvent, state: QueueState) {
  const { Box, Button, Text } = $.ui.resolve(e)
  const prompts = state.queue.prompts
  const label = `${state.isDecisionsShown ? '▾' : '▸'} Outstanding decisions (${state.waitingDecisions.length})`

  return (
    <Box key="outstanding-decisions" flexDirection="column" width="100%" rowGap="sm" paddingX={1}
      backgroundColor={LOOK.raised} borderStyle="round" borderColor={LOOK.human}>
      <Box key="outstanding-decisions-heading" flexDirection="row" width="100%">
        <Button key="outstanding-decisions-fold" plain label={label} onPress={() => toggleOutstandingDecisions($)}>
          <Text bold color={LOOK.human}>{label}</Text>
        </Button>
      </Box>
      {state.isDecisionsShown && (
        <Box key="outstanding-decisions-list" flexDirection="column" width="100%" rowGap="sm" paddingLeft={NESTED_INDENT}>
          {state.waitingDecisions.map(decision => {
            const place = prompts.findIndex(prompt => prompt.id === decision.item)
            return DecisionView($, e, state, decision, 'outstanding', place === -1 ? '' : `${place + 1}. `)
          })}
        </Box>
      )}
    </Box>
  )
}

/** One decision waiting on the person, drawn the same under its card and in Outstanding decisions (scope keeps their
 * keys apart): ▸ ◆ and its title, folded until a press on the title opens it, ▾, to the rest of its question, indented
 * under the title, and its answer box, and a press folds it again; then ⧉ to copy the question and, for a human step, ✓ to tick the review, kept on the decision's
 * own line. It stays open or closed as the person left it, in both places. */
function DecisionView($: EngineInterface, e: AbovePromptEvent, state: QueueState, decision: WaitingDecision, scope: string, where: string) {
  const elements = $.ui.resolve(e)
  const { Box, Button, Text } = elements
  const prompts = state.queue.prompts
  const place = prompts.findIndex(prompt => prompt.id === decision.item)
  const key = `${scope}-decision-${decision.item}-${decision.step}`
  const title = decisionTitleOf(decision)
  const rest = questionParts(decision.question, titleEndIn(decision.question, title))

  return (
    <Box key={key} flexDirection="column" width="100%" paddingLeft={scope === 'card' ? TASK_BUTTON_COLUMNS + 2 : 0}>
      <Box key={`${key}-line`} flexDirection="row" gap={1} alignItems="flex-start" width="100%">
        <Box position="relative" flexGrow={1} flexShrink={1} minWidth={0}>
          <Text wrap="wrap" color={LOOK.human} bold={Boolean(decision.is_open)}>{`${decision.is_open ? '▾' : '▸'} ${HUMAN_STEP_MARK} ${where}${title}`}</Text>
          {PressAreaView($, e, `${key}-fold`, CARD_PRESS_AREA, () => toggleDecisionOpen($, decision))}
        </Box>
        <Box flexDirection="row" gap={1} flexShrink={0}>
          {TipView(elements, `${key}-copy`, 'Copy',
            <Button key={`${key}-copy`} label="⧉" onPress={press => copyQuestion($, decision.question, press.surface)} />)}
          {decision.step > 0 && place !== -1 && TipView(elements, `${key}-review`, 'Reviewed',
            <Button key={`${key}-review`} label="✓" onPress={() => reviewStepDone($, prompts[place]!, decision.step - 1)} />)}
        </Box>
      </Box>
      {decision.is_open && (
        <Box key={`${key}-opened`} flexDirection="column" width="100%" rowGap="sm" paddingLeft={DECISION_TEXT_INDENT} paddingRight={1}>
          {rest.length > 0 && QuestionView($, e, `${key}-question`, rest)}
          {AnswerLineView($, e, state, decision, scope)}
        </Box>
      )}
    </Box>
  )
}

/** How far the cards under a robot and the decisions under Outstanding decisions are indented under their heading. */
const NESTED_INDENT = 4

/** How far an opened decision's question and answer box are indented: under its title, past its ◆. */
const DECISION_TEXT_INDENT = 2

/** A decision's one-sentence title, as the cdd server gives it; one the server has not titled shows its question's
 * first sentence. */
export function decisionTitleOf(decision: WaitingDecision): string {
  return decision.title || decision.question.replace(/\s+/g, ' ').trim().split(/(?<=[.?!])\s/)[0]!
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
function AnsweredDecisionsView($: EngineInterface, e: AbovePromptEvent, state: QueueState) {
  const { Box, Button, Text } = $.ui.resolve(e)
  const answered = state.queue.prompts.flatMap((prompt, place) =>
    (prompt.steps ?? []).map((step, index) => ({ step, place, index, item: prompt.id })).filter(({ step }) => isAnswered(step)))
  if (answered.length === 0) return null
  const isOpen = state.shownDoneSteps.includes(ANSWERED_FOLD)
  const shown = answered.slice(-ANSWERED_SHOWN)
  return (
    <Box key="answered-decisions" flexDirection="column" width="100%">
      <Button key="answered-decisions-fold" label={`${isOpen ? '▾' : '▸'} ✓ ${answered.length} answered`} onPress={() => toggleDoneSteps($, ANSWERED_FOLD)} />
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
 * colour of its own: drawn in the question's colour, the person could not find the path among the words. */
const STORY_PATH = /[A-Z][\w'’-]*(?: [A-Z0-9][\w'’-]*)*(?: › [A-Z0-9][\w'’-]*(?: [A-Z0-9][\w'’-]*)*)+/g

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
      <Text wrap="wrap" color={LOOK.human}>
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

/** The answer box under a waiting decision, on a line of its own as wide as the chat: at rest a dim box saying to
 * type an answer, which a press opens as the band's one text box; Enter saves the answer through item.answer and sends it to the card's robot, or to the lead for its own card. */
function AnswerLineView($: EngineInterface, e: AbovePromptEvent, state: QueueState, decision: WaitingDecision, scope: string) {
  const { Box, Text } = $.ui.resolve(e)
  const where = `${scope}-${decision.item}-${decision.step}`
  const isAnswering = state.editing?.target === 'answer' && state.editing.item === decision.item && state.editing.step === decision.step
    && (state.editing.place ?? scope) === scope

  return (
    <Box key={`decision-answer-line-${where}`} flexDirection="row" width="100%">
      {isAnswering
        ? EditBoxView($, e, state.editing!)
        : <Box position="relative" overflow="hidden" flexGrow={1} flexShrink={1} minWidth={0} paddingX={1} borderStyle="round" borderColor={LOOK.card}>
            <Text dimColor>Type your answer, sent to the lead</Text>
            {PressAreaView($, e, `decision-answer-${where}`, CARD_PRESS_AREA, () => answerDecision($, decision, scope))}
          </Box>}
    </Box>
  )
}

/** A card's steps under it, in order: done ones ticked and dim, the one being worked marked and bright. Once three or
 * more are finished, the finished ones, every step above the step pointer, fold into one line that shows them again. */
function StepsView($: EngineInterface, e: AbovePromptEvent, state: QueueState, prompt: QueuedPrompt) {
  const elements = $.ui.resolve(e)
  const { Box, Button } = elements
  const isDoneShown = state.shownDoneSteps.includes(prompt.id)
  const steps = prompt.steps ?? []
  // Where the cdd server says the card's step pointer stands: its first step not done.
  const pointer = prompt.step_pointer ?? steps.length
  const up = () => moveStepPointerUp($, prompt)
  const down = () => moveStepPointerDown($, prompt)
  const isFolding = pointer >= FOLD_DONE_STEPS_FROM

  return (
    <Box key={`steps-of-${prompt.id}`} flexDirection="column" width="100%">
      {isFolding && DoneStepsLineView($, e, prompt, pointer, isDoneShown)}
      {steps.map((step, index) => (isFolding && !isDoneShown && index < pointer ? null : StepView($, e, state, prompt, step, index,
        index === pointer ? PointerArrowsView($, e, `step-pointer-up-${prompt.id}`, `step-pointer-down-${prompt.id}`, up, down) : null)))}
      <Box key={`add-step-line-${prompt.id}`} flexDirection="row" gap={1} width="100%">
        {PointerOverlayView($, e, pointer === steps.length ? PointerArrowsView($, e, `step-pointer-up-${prompt.id}`, '', up) : null)}
        {isAddingStepTo(state.editing, prompt)
          ? EditBoxView($, e, state.editing!)
          : TipView(elements, `add-step-${prompt.id}`, 'Add', <Button key={`add-step-${prompt.id}`} label="+" onPress={() => addStep($, prompt)} />)}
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
      {TipView(elements, `done-steps-${prompt.id}`, isShown ? 'Fold' : 'Show',
        <Button key={`done-steps-${prompt.id}`} label={label} onPress={() => toggleDoneSteps($, prompt.id)} />)}
    </Box>
  )
}

/** One task under its card: its mark and text, the CDD tool it names beside the text, and, with the pointer on it, the card's own buttons for it: ↵ to do it
 * now, ✎ to change it, ↑ ↓ to move it and ✕ to take it off. */
function StepView($: EngineInterface, e: AbovePromptEvent, state: QueueState, prompt: QueuedPrompt, step: PromptStep, index: number, pointer: ReturnType<typeof PointerArrowsView> | null) {
  const elements = $.ui.resolve(e)
  const { Box, Button, Text } = elements
  const number = index + 1
  const isEditing = state.editing?.target === 'step' && state.editing.item === prompt.id && state.editing.step === number
  const isPersons = isHumanStep(prompt, number) && step.state !== 'done'

  return (
    <Box key={`step-row-${prompt.id}-${number}`} flexDirection="row" justifyContent="space-between" alignItems="center" gap={1} width="100%">
      {PointerOverlayView($, e, pointer)}
      {isEditing
        ? EditBoxView($, e, state.editing!)
        : <Box position="relative" flexGrow={1} flexShrink={1} minWidth={0}>
            {PressAreaView($, e, `step-text-${prompt.id}-${number}`, CARD_PRESS_AREA, () => editStep($, prompt, index))}
            <Box flexDirection="row" gap={1}>
              <Box flexShrink={0}>
                <Text dimColor={step.state === 'done'} color={isPersons ? LOOK.human : step.state === 'in_progress' ? LOOK.accent : undefined}>
                  {isPersons ? HUMAN_STEP_MARK : STEP_MARK[step.state]}
                </Text>
              </Box>
              <Box flexGrow={1} flexShrink={1} minWidth={0}>
                <Text key={`step-${prompt.id}-${number}`} wrap="wrap" dimColor={step.state === 'done'}
                  color={isPersons ? LOOK.human : step.state === 'in_progress' ? LOOK.accent : undefined}>
                  {step.text}
                </Text>
              </Box>
              {StepToolView(elements, `step-tool-${prompt.id}-${number}`, step.tool, step.state === 'done')}
            </Box>
          </Box>}
      {!isEditing && isPersons && TipView(elements, `review-step-${prompt.id}-${number}`, 'Reviewed',
        <Button key={`review-step-${prompt.id}-${number}`} label="✓" onPress={() => reviewStepDone($, prompt, index)} />)}
      {!isEditing && <Box flexDirection="row" gap={1} display="none" hover={{ display: 'flex' }} backgroundColor={LOOK.popover} borderStyle="round" borderColor={LOOK.popover} paddingX="xs">
        {TipView(elements, `send-now-step-${prompt.id}-${number}`, 'Send', <Button key={`send-now-step-${prompt.id}-${number}`} label="↵" onPress={() => sendStepNow($, prompt, index)} />)}
        {TipView(elements, `up-step-${prompt.id}-${number}`, 'Up', <Button key={`up-step-${prompt.id}-${number}`} label="↑" onPress={() => moveStep($, prompt, index, index - 1)} />)}
        {TipView(elements, `down-step-${prompt.id}-${number}`, 'Down', <Button key={`down-step-${prompt.id}-${number}`} label="↓" onPress={() => moveStep($, prompt, index, index + 1)} />)}
        {TipView(elements, `remove-step-${prompt.id}-${number}`, 'Remove', <Button key={`remove-step-${prompt.id}-${number}`} label="✕" onPress={() => removeStep($, prompt, index)} />)}
      </Box>}
    </Box>
  )
}
