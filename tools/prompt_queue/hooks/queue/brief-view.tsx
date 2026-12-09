import type { EngineInterface, RenderInput } from 'claude-code'

import { joinBrief, openBriefLevel, toggleRobotBrief, type BriefLevelClient, type RobotBriefClient } from './brief-client'
import { IconButtonView, LOOK, TipLabelView, type Icon } from './icon-button-view'

type AbovePromptEvent = RenderInput<'AbovePrompt'>

const iconSvgOf = (body: string) => (colour: string) =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="none" stroke="${colour}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">${body}</svg>`

/** A page with lines of writing: the instructions every robot reads. */
const BRIEF_SVG = iconSvgOf('<path d="M4 1.5h5.5l3 3v10h-8.5z"/><path d="M9.5 1.5v3h3M6 8h4.5M6 10.5h4.5M6 13h3"/>')

/** Two arrows round a circle: join the robots' brief again. */
const JOIN_SVG = iconSvgOf('<path d="M13 8a5 5 0 0 1-8.6 3.5M3 8a5 5 0 0 1 8.6-3.5"/><path d="M11.8 1.8v2.9h-2.9M4.2 14.2v-2.9h2.9"/>')

/** What each level holds, said in its tip. */
const LEVEL_WORDS: Record<string, string> = {
  global: "every robot of every project; kept in the .cdd folder of the CDD the server runs from, versioned and shipped with it",
  project: 'every robot of this repository; committed with it',
  session: "the robots of this chat's open session",
}

/**
 * The robots' instructions, the last buttons of the band's button row: Robot instructions shows the global, project and
 * session levels beside it, each a button that opens its file in the chat bar's file viewer, created first when it is
 * not there yet, where the person edits it,
 * and a refresh that joins the robots' brief again. A robot's brief joins them after the standing rules, in that order.
 */
export function RobotBriefView($: EngineInterface, e: AbovePromptEvent, brief: RobotBriefClient) {
  const elements = $.ui.resolve(e)
  const { Box, Text } = elements
  const icon: Icon = { key: 'robot-brief', svg: BRIEF_SVG, glyph: '✎', isOn: brief.isOpen,
    tip: brief.isOpen ? 'Close the robot instructions' : "Robot instructions: open the files every robot reads after the queue's standing rules" }

  return (
    <Box key="robot-brief-area" flexDirection="row" gap={1} alignItems="center">
      {IconButtonView(elements, icon, () => toggleRobotBrief($))}
      {brief.isOpen && brief.levels.map(level => BriefLevelView($, e, level))}
      {brief.isOpen && IconButtonView(elements, { key: 'robot-brief-join', svg: JOIN_SVG, glyph: '↻',
        tip: "Join the robots' brief again, so the next robot started reads the files as they are now" }, () => joinBrief($))}
      {brief.failure !== '' && <Text key="robot-brief-failure" color="#EF4444">{`Robot instructions: ${brief.failure}`}</Text>}
    </Box>
  )
}

function BriefLevelView($: EngineInterface, e: AbovePromptEvent, level: BriefLevelClient) {
  const elements = $.ui.resolve(e)
  const { Box, Button, Text } = elements
  if (!level.isKept) {
    return <Box key={`robot-brief-kept-nowhere-${level.name}`}><Text color={LOOK.muted}>{`${level.title} kept nowhere: no CDD session open`}</Text></Box>
  }

  return (
    <Box key={`robot-brief-level-${level.name}-box`}>
      <Button key={`robot-brief-level-${level.name}`} label={level.title} onPress={() => openBriefLevel($, level)} />
      {TipLabelView(elements, `Open ${level.path}`, LEVEL_WORDS[level.name] ?? '')}
    </Box>
  )
}
