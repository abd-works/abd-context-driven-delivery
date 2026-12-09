import type { EngineInterface, RenderInput } from 'claude-code'

import { editBriefLevel, toggleBriefLevel, toggleRobotBrief, typeBriefLevel, type BriefLevelClient, type RobotBriefClient } from './brief-client'
import { LOOK, TipView } from './icon-button-view'

type AbovePromptEvent = RenderInput<'AbovePrompt'>

/** The lines a level's box is drawn with: one for a short text, more for a long one, so the whole text shows. */
const BOX_LINE_COLUMNS = 60
const BOX_MOST_ROWS = 8

/** What each level holds, said beside its button. */
const LEVEL_WORDS: Record<string, string> = {
  global: 'every robot of every project; kept in the cdd home, which a reinstall keeps',
  project: 'every robot of this repository; committed with it',
  session: "the robots of this chat's open session",
}

/**
 * The robots' instructions in the band: Robot instructions opens the global, project and session levels, each folded
 * until pressed; an open level shows the file it is kept in and a box holding its text, which Enter or Save sends to
 * the cdd server. A robot's brief joins them after the standing rules, in that order.
 */
export function RobotBriefView($: EngineInterface, e: AbovePromptEvent, brief: RobotBriefClient) {
  const elements = $.ui.resolve(e)
  const { Box, Button, Text } = elements

  return (
    <Box key="robot-brief-area" flexDirection="column" rowGap="sm" width="100%">
      {TipView(elements, 'robot-brief', brief.isOpen ? 'Close' : 'Open', "the instructions every robot reads after the queue's standing rules",
        <Button key="robot-brief" label={`${brief.isOpen ? '▾' : '▸'} Robot instructions`} onPress={() => toggleRobotBrief($)} />)}
      {brief.failure !== '' && <Text key="robot-brief-failure" color="#EF4444">{`Robot instructions: ${brief.failure}`}</Text>}
      {brief.isOpen && brief.levels.map(level => BriefLevelView($, e, level))}
    </Box>
  )
}

function BriefLevelView($: EngineInterface, e: AbovePromptEvent, level: BriefLevelClient) {
  const { Box, Button, Text } = $.ui.resolve(e)

  return (
    <Box key={`robot-brief-${level.name}`} flexDirection="column" width="100%" paddingLeft={2}>
      <Box flexDirection="row" gap={1} alignItems="center">
        <Button key={`robot-brief-level-${level.name}`} label={`${level.isOpen ? '▾' : '▸'} ${level.title}`} onPress={() => toggleBriefLevel($, level)} />
        <Text color={LOOK.muted} wrap="wrap">{LEVEL_WORDS[level.name] ?? ''}</Text>
      </Box>
      {level.isOpen && (level.isKept ? BriefBoxView($, e, level) : <Text color={LOOK.muted}>{'Kept nowhere: this chat has no CDD session open, so there is no file to write'}</Text>)}
    </Box>
  )
}

function BriefBoxView($: EngineInterface, e: AbovePromptEvent, level: BriefLevelClient) {
  const { Box, Button, Input, Text } = $.ui.resolve(e)

  return (
    <Box flexDirection="column" width="100%" paddingLeft={2}>
      <Text color={LOOK.muted} wrap="wrap">{level.path}</Text>
      <Box flexDirection="row" gap={1} alignItems="center" width="100%">
        <Box width="100%" flexGrow={1} flexShrink={1} minWidth={0}>
          <Input key={`robot-brief-box-${level.name}`} value={level.boxText} placeholder={`Type the ${level.name} instructions`} submitLabel="save"
            rows={boxRowsOf(level.boxText)}
            onInput={text => typeBriefLevel($, level, text)} onSubmit={text => editBriefLevel($, level, text)} />
        </Box>
        <Button key={`robot-brief-save-${level.name}`} label="Save" onPress={() => editBriefLevel($, level, level.boxText)} />
      </Box>
    </Box>
  )
}

function boxRowsOf(text: string): number {
  const lines = text.split('\n').reduce((rows, line) => rows + Math.max(1, Math.ceil([...line].length / BOX_LINE_COLUMNS)), 0)
  return Math.min(BOX_MOST_ROWS, Math.max(1, lines))
}
