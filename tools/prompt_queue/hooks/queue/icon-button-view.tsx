import type { ElementTable } from 'claude-code'

/** The desktop's own greys, sampled from its prompt box: the card, its placeholder text, and a key cap's grey behind buttons. */
export const LOOK = { muted: '#9B9BA8', accent: '#E5531A', card: '#303030', placeholder: '#8C8C8C', keyCap: '#3F3F3F', popover: '#1C1C1E', raised: '#1B1B20', text: '#E8E8ED', human: '#E5B81A', path: '#4FD1C5' }

/** About one line of text tall, in the desktop's pixels. */
const ICON_PIXELS = 16

export type Icon = { key: string; svg: (colour: string) => string; glyph: string; tip: string; isOn?: boolean }

/**
 * An image the person clicks; its words are the image's alt text. A Button holds only text, so a see-through
 * Button lies over the image; a surface with no Svg draws the glyph instead.
 */
export function IconButtonView(elements: ElementTable, icon: Icon, onPress: () => unknown) {
  const { Box, Button, Text } = elements
  const colour = icon.isOn ? LOOK.accent : LOOK.muted
  const image = 'Svg' in elements
    ? <elements.Svg source={icon.svg(colour)} alt={icon.tip} width={ICON_PIXELS} height={ICON_PIXELS} />
    : <Text color={colour}>{icon.glyph}</Text>

  return (
    <Box key={`${icon.key}-box`}>
      {image}
      <Box position="absolute" top={0} left={0}>
        <Button key={icon.key} plain label=" " onPress={onPress} />
      </Box>
      {TipLabelView(elements, icon.tip)}
    </Box>
  )
}

/**
 * A control with its tip, which shows just above it while the pointer is over it, as the board's own buttons show
 * theirs: a Button takes no tooltip, so the tip is a hidden Box in the control's own keyed Box, which the hover reveals.
 */
export function TipView(elements: ElementTable, key: string, word: string, control: ReturnType<ElementTable['Button']>) {
  const { Box } = elements

  return (
    <Box key={`${key}-tip`}>
      {control}
      {TipLabelView(elements, word)}
    </Box>
  )
}

/** The edge of its control a tip lines up with: the left for a control at a line's start, the right for one at its end,
 * so a long tip stays over the band rather than running off its edge. */
export type TipEdge = 'left' | 'right'

/** A tip as the board draws one: one word naming what the control does, in white on a dark raised label just above. */
export function TipLabelView(elements: ElementTable, word: string, edge: TipEdge = 'left') {
  const { Box, Text } = elements

  return (
    <Box position="absolute" bottom={1} left={edge === 'left' ? 0 : undefined} right={edge === 'right' ? 0 : undefined} paddingX={1} backgroundColor={LOOK.raised} display="none" hover={{ display: 'flex' }}>
      <Text color={LOOK.text}>{word}</Text>
    </Box>
  )
}

const svgOf = (colour: string, body: string) =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" fill="none" stroke="${colour}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">${body}</svg>`

/**
 * Two cards behind a front card that carries the count, so the stack says how many are queued. The count is drawn
 * as line segments, not `<text>`: drawn with `<text>`, the stack never showed in the desktop chat bar.
 */
export const stackSvgOf = (count: number) => (colour: string) =>
  svgOf(colour, '<path d="M4.5 2h7M3 4.5h10"/><rect x="1.5" y="6.5" width="13" height="8" rx="1.5"/>'
    + `<path stroke-width="1.1" d="${countPath(Math.min(count, 99))}"/>`)

/** The segments each digit lights, as on a seven-segment display: a top, b-c right, d bottom, e-f left, g middle. */
const DIGIT_SEGMENTS = ['abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgedc', 'abc', 'abcdefg', 'abcdfg']

const DIGIT_WIDTH = 2.4
const DIGIT_GAP = 1.4
const DIGIT_TOP = 8.5
const DIGIT_HEIGHT = 4.4

function countPath(count: number): string {
  const digits = String(count)
  const span = digits.length * DIGIT_WIDTH + (digits.length - 1) * DIGIT_GAP
  const left = 8 - span / 2

  return [...digits].map((digit, index) => digitPath(Number(digit), left + index * (DIGIT_WIDTH + DIGIT_GAP))).join('')
}

function digitPath(digit: number, x: number): string {
  const right = x + DIGIT_WIDTH
  const middle = DIGIT_TOP + DIGIT_HEIGHT / 2
  const bottom = DIGIT_TOP + DIGIT_HEIGHT
  const segments: Record<string, string> = {
    a: `M${x} ${DIGIT_TOP}H${right}`,
    b: `M${right} ${DIGIT_TOP}V${middle}`,
    c: `M${right} ${middle}V${bottom}`,
    d: `M${x} ${bottom}H${right}`,
    e: `M${x} ${middle}V${bottom}`,
    f: `M${x} ${DIGIT_TOP}V${middle}`,
    g: `M${x} ${middle}H${right}`,
  }

  return [...(DIGIT_SEGMENTS[digit] ?? '')].map(segment => segments[segment]).join('')
}

export const ADD_SVG = (colour: string) => svgOf(colour, '<circle cx="8" cy="8" r="6"/><path d="M8 5v6M5 8h6"/>')

/** The on/off switch: a power mark, a circle open at the top with a bar through the gap. */
export const POWER_SVG = (colour: string) => svgOf(colour, '<path d="M8 2v6M4.8 4.2a5 5 0 1 0 6.4 0"/>')

export const PLAY_SVG = (colour: string) => svgOf(colour, '<path d="M5 3.5v9l7.5-4.5z"/>')

export const PAUSE_SVG = (colour: string) => svgOf(colour, '<path d="M5.5 3.5v9M10.5 3.5v9"/>')

export const SUB_AGENTS_SVG = (colour: string) =>
  svgOf(colour, '<circle cx="8" cy="3" r="1.6"/><circle cx="3" cy="13" r="1.6"/><circle cx="8" cy="13" r="1.6"/>'
    + '<circle cx="13" cy="13" r="1.6"/><path d="M8 4.6v6.8M8 7.5 3 11.4M8 7.5l5 3.9"/>')

/** An arrow down into a tray: the finished cards go into the queue archive. */
export const FLUSH_SVG = (colour: string) =>
  svgOf(colour, '<path d="M8 2v7M5 6.5 8 9.5l3-3M2.5 10v3.5h11V10"/>')

/** Edit: a pencil, drawn as every band button is, so the robot line's edit reads as one of the band's buttons. */
export const PENCIL_SVG = (colour: string) =>
  svgOf(colour, '<path d="M10.5 2.5l3 3-8 8H2.5v-3zM9 4l3 3"/>')

/** Send to chat: an arrow leaving a card for another chat. */
export const SEND_TO_CHAT_SVG = (colour: string) =>
  svgOf(colour, '<path d="M2.5 3.5h7v9h-7zM9.5 8h5M12 5.5 14.5 8 12 10.5"/>')

/** Full run: three stacked bars, the unit, heavy and e2e tiers, run whole. */
export const FULL_RUN_SVG = (colour: string) =>
  svgOf(colour, '<path d="M2.5 3.5h11M2.5 8h11M2.5 12.5h11"/><circle cx="13.5" cy="3.5" r="1"/><circle cx="13.5" cy="8" r="1"/><circle cx="13.5" cy="12.5" r="1"/>')

/** Claude-orange shades, one for each sub-agent's robot in turn. */
const ROBOT_ORANGES = ['#D97757', '#E5531A', '#F0883E', '#C2410C', '#FB923C', '#EA580C']
/** Robot eyes, one look for each sub-agent in turn: round, square, a visor, winking. */
const ROBOT_EYES = [
  '<circle cx="6" cy="8" r="1" fill="#1F1F1F"/><circle cx="10" cy="8" r="1" fill="#1F1F1F"/>',
  '<rect x="5" y="7" width="2" height="2" fill="#1F1F1F"/><rect x="9" y="7" width="2" height="2" fill="#1F1F1F"/>',
  '<rect x="4.5" y="7.2" width="7" height="1.6" rx="0.8" fill="#1F1F1F"/>',
  '<circle cx="6" cy="8" r="1" fill="#1F1F1F"/><path d="M9 8h2" stroke="#1F1F1F" stroke-width="1"/>',
]
/** Robot antennas, one for each sub-agent in turn: a ball, two prongs, a bolt. */
const ROBOT_ANTENNAS = [
  '<path d="M8 4V2" stroke="ORANGE"/><circle cx="8" cy="1.6" r="1" fill="ORANGE"/>',
  '<path d="M6 4L5 1.5M10 4l1-2.5" stroke="ORANGE"/>',
  '<path d="M8.5 1L7 3h2l-1.5 2" stroke="ORANGE"/>',
]

/** Where a robot stands, as its picture and name are coloured: working a card, orange; asking the person for a decision
 * or a review, yellow, the person's colour, whatever else is so; idle, grey: paused, stopped, done or not started. */
export type RobotStanding = 'working' | 'asking' | 'idle'

/** The grey of an idle robot's picture and name. */
export const IDLE_GREY = '#6B6B75'

/** The robot on top of a sub-agent's column: Claude orange, with its own shade, eyes and antenna for its place, while it
 * works; yellow while it asks the person; grey while it is idle. */
export function robotSvgOf(place: number, standing: RobotStanding = 'working'): string {
  const orange = standing === 'asking' ? LOOK.human : standing === 'idle' ? IDLE_GREY : ROBOT_ORANGES[place % ROBOT_ORANGES.length]!
  const eyes = ROBOT_EYES[place % ROBOT_EYES.length]!
  const antenna = ROBOT_ANTENNAS[place % ROBOT_ANTENNAS.length]!.replaceAll('ORANGE', orange)
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16" stroke-width="1.2" stroke-linecap="round">'
    + `${antenna}<rect x="3" y="4" width="10" height="8" rx="2" fill="${orange}"/>${eyes}`
    + `<path d="M6.5 10.5h3" stroke="#1F1F1F" stroke-width="0.9"/><rect x="5" y="12.5" width="6" height="2.5" rx="0.8" fill="${orange}"/></svg>`
}

/** The kind of robot the lead started a sub-agent as: strategic on the strongest model, tactical on a cheaper one. */
export type RobotKind = 'strategic' | 'tactical' | ''

/** A strategic robot's colours, one set for each robot in turn: its body, its armour's edge, its lights. */
const STRATEGIC_PAINTS = [
  { body: '#D97757', edge: '#C2410C', light: '#FB923C' },
  { body: '#E5531A', edge: '#9A3412', light: '#FDBA74' },
  { body: '#F0883E', edge: '#C2410C', light: '#FED7AA' },
  { body: '#EA580C', edge: '#7C2D12', light: '#FB923C' },
]
/** A strategic robot's colours while it asks the person for a decision or a review: yellow, the person's colour. */
const ASKING_PAINT = { body: LOOK.human, edge: '#A16207', light: '#FDE68A' }
/** A strategic robot's colours while it is idle: grey. */
const IDLE_PAINT = { body: IDLE_GREY, edge: '#4A4A52', light: '#9B9BA8' }
/** The glow of a strategic robot's chest, one for each robot in turn: teal, sky, amber. */
const STRATEGIC_GLOWS = ['#5DCAA5', '#7DD3FC', '#FDE68A']
/** The dark of a strategic robot's visor and chest panel. */
const STRATEGIC_DARK = '#2C2C2A'
/** A strategic robot's head, one for each robot in turn: rounded with ears and a grille, armoured with side guards and a
 * brow gem, a dome with side bolts. Each draws its own dark visor, centred where the eyes go. */
const STRATEGIC_HEADS = [
  '<rect x="3.5" y="12" width="2.6" height="6" rx="1.1" fill="EDGE"/><rect x="25.9" y="12" width="2.6" height="6" rx="1.1" fill="EDGE"/>'
    + '<rect x="6" y="7" width="20" height="16" rx="4" fill="BODY" stroke="EDGE" stroke-width="1"/>'
    + '<rect x="8.5" y="10.6" width="15" height="6.6" rx="3.2" fill="DARK"/>'
    + '<circle cx="8.3" cy="9.2" r="0.6" fill="#F5C4B3"/><circle cx="23.7" cy="9.2" r="0.6" fill="#F5C4B3"/>'
    + '<path d="M12 19.8h8M13.5 19.8v1.2M16 19.8v1.2M18.5 19.8v1.2" stroke="#712B13" stroke-width="0.9"/>',
  '<path d="M6 11l-2.5 1.5v5L6 19M26 11l2.5 1.5v5L26 19" fill="none" stroke="EDGE" stroke-width="1.2"/>'
    + '<path d="M8 7h16l3 4v8l-3 4H8l-3-4v-8z" fill="BODY" stroke="EDGE" stroke-width="1"/>'
    + '<path d="M9 11.4h14v5.2H9z" fill="DARK"/>'
    + '<circle cx="16" cy="9.2" r="0.9" fill="#FAEEDA" stroke="EDGE" stroke-width="0.5"/><path d="M11 20h10" stroke="#712B13" stroke-width="1"/>',
  '<circle cx="4.8" cy="17" r="1.7" fill="EDGE"/><circle cx="27.2" cy="17" r="1.7" fill="EDGE"/>'
    + '<path d="M6 23V14a10 8 0 0 1 20 0v9z" fill="BODY" stroke="EDGE" stroke-width="1"/>'
    + '<rect x="8.5" y="11" width="15" height="6" rx="3" fill="DARK"/>'
    + '<path d="M12.5 20.2h1M15.5 20.2h1M18.5 20.2h1" stroke="#712B13" stroke-width="1.1"/>',
]
/** A strategic robot's eyes in its visor, one look for each robot in turn: two round lenses, two bars, one big lens, a
 * scanner line. */
const STRATEGIC_EYES = [
  '<circle cx="12.5" cy="13.9" r="1.7" fill="LIGHT"/><circle cx="19.5" cy="13.9" r="1.7" fill="LIGHT"/>'
    + '<circle cx="13.1" cy="13.3" r="0.5" fill="#FAEEDA"/><circle cx="20.1" cy="13.3" r="0.5" fill="#FAEEDA"/>',
  '<path d="M10.8 14h3.8M17.4 14h3.8" stroke="LIGHT" stroke-width="1.6"/>',
  '<circle cx="16" cy="14" r="2.4" fill="LIGHT"/><circle cx="16" cy="14" r="1" fill="DARK"/><circle cx="16.8" cy="13.2" r="0.5" fill="#FAEEDA"/>',
  '<path d="M10.5 14h11" stroke="LIGHT" stroke-width="0.8" opacity="0.6"/><circle cx="18.5" cy="14" r="1.5" fill="LIGHT"/>',
]
/** A strategic robot's antenna, for the first four robots, the next four and the last four: a ball, two prongs, a bolt. */
const STRATEGIC_ANTENNAS = [
  '<path d="M16 7V3.5" stroke="EDGE" stroke-width="1.4"/><circle cx="16" cy="3" r="1.8" fill="LIGHT" stroke="EDGE" stroke-width="0.8"/>',
  '<path d="M11 7.5L8.5 2.5M21 7.5l2.5-5" stroke="EDGE" stroke-width="1.3"/><circle cx="8.3" cy="2.2" r="1.3" fill="LIGHT"/><circle cx="23.7" cy="2.2" r="1.3" fill="LIGHT"/>',
  '<path d="M17.5 1l-3.2 3.8h3l-2.6 3.4" fill="none" stroke="LIGHT" stroke-width="1.4"/>',
]
/** A strategic robot's chest, one for each robot in turn: a panel with lit readouts, an armoured plate with a glowing core. */
const STRATEGIC_CHESTS = [
  '<rect x="9" y="24.5" width="14" height="6" rx="2" fill="BODY" stroke="EDGE" stroke-width="1"/>'
    + '<rect x="13" y="26" width="6" height="3" rx="0.8" fill="DARK"/><path d="M14 27.5h1M16.2 27.5h1.8" stroke="GLOW" stroke-width="0.8"/>',
  '<path d="M6 24h20l-2 6.5H8z" fill="BODY" stroke="EDGE" stroke-width="1"/>'
    + '<circle cx="16" cy="27" r="1.9" fill="DARK"/><circle cx="16" cy="27" r="0.9" fill="GLOW"/>',
]
/** How many looks a strategic robot has before they come round again: each head (3) with each eyes (4). */
export const STRATEGIC_LOOKS = STRATEGIC_HEADS.length * STRATEGIC_EYES.length

/** The robot on top of a strategic robot's column: drawn in more detail than a tactical one, in a 32-unit box, with a
 * visor, ears or armour, and a chest panel or a glowing core; its head, eyes, antenna, chest and colours change with its
 * place, so each of the first twelve strategic robots looks different from the others. */
export function strategicRobotSvgOf(place: number, standing: RobotStanding = 'working'): string {
  const paint = standing === 'asking' ? ASKING_PAINT : standing === 'idle' ? IDLE_PAINT : STRATEGIC_PAINTS[place % STRATEGIC_PAINTS.length]!
  const glow = STRATEGIC_GLOWS[place % STRATEGIC_GLOWS.length]!
  const antenna = STRATEGIC_ANTENNAS[Math.floor(place / STRATEGIC_EYES.length) % STRATEGIC_ANTENNAS.length]!
  const parts = antenna + STRATEGIC_HEADS[place % STRATEGIC_HEADS.length]! + STRATEGIC_EYES[place % STRATEGIC_EYES.length]!
    + STRATEGIC_CHESTS[place % STRATEGIC_CHESTS.length]!
  const painted = parts.replaceAll('BODY', paint.body).replaceAll('EDGE', paint.edge).replaceAll('LIGHT', paint.light)
    .replaceAll('DARK', STRATEGIC_DARK).replaceAll('GLOW', glow)
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" stroke-linecap="round" stroke-linejoin="round">${painted}</svg>`
}

/** The robot drawn for a robot of kind at its place: a strategic robot's own detailed set, else today's plain set,
 * which a tactical robot and one nobody gave a kind are drawn with; coloured by where it stands. */
export function robotOfKindSvgOf(kind: RobotKind, place: number, standing: RobotStanding): string {
  return kind === 'strategic' ? strategicRobotSvgOf(place, standing) : robotSvgOf(place, standing)
}
