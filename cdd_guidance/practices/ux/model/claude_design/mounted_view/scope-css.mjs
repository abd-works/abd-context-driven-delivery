// Keep a product's stylesheet inside the screen it draws on the design canvas. A canvas screen is a frame inside the
// canvas page, beside the story explorer's own panel, so the product's rules must neither read the browser window nor
// reach the page around the frame:
//
// - every selector is scoped to the mounted view's own wrapper (`.canvas-mount`, inside the frame); `:root`, `html`
//   and `body` become that wrapper, so the product's design tokens and base rules land on the mounted view and nowhere
//   else, not even on a ported prototype screen drawn in the same kind of frame with its own theme; a `body` or `html`
//   written after the page element (`html:has(.open) body`) is that same wrapper, so it is left out;
// - an `@media` rule that asks only about width or height becomes an `@container` rule on the frame, so the screen
//   draws its phone layout in a phone-wide frame inside a wide window: `not all and (...)` becomes `not (...)`, and a
//   query asked of `screen` is put inside an `@media screen` rule, so the screen type still holds; any other media rule
//   stays as it is;
// - each length in the window's width (`vw`, `dvw`, `svw`, `lvw`) becomes `cqw`, the frame's width, and `vmin` and
//   `vmax` become `cqmin` and `cqmax`;
// - the frame contains its fixed and absolute children (`contain: layout paint`), so a sheet or a backdrop the
//   product fixes to the window covers the screen, not the explorer.
//
// A stylesheet that must keep its own selectors, such as a ported prototype's design system whose tokens answer to
// `:root` and `[data-theme="dark"]` on the page, takes only the size conversion (`containerCss`): its width and height
// media rules become container rules on the frame and window widths become `cqw`, and every selector stays as written.
import { pathToFileURL } from 'node:url';

const FRAME = '.canvas-screen';
const SCOPE = '.canvas-mount';
const CONTAINER = 'canvas-screen';
const UNSCOPED_AT_RULES = /^@(font-face|keyframes|-webkit-keyframes|property|page|counter-style|font-feature-values|import|charset|namespace)\b/i;
const GROUPING_AT_RULES = /^@(media|supports|container|layer|document)\b/i;
const SIZE_FEATURE = /\(\s*(min-|max-)?(width|height|aspect-ratio)\s*[:<>=]/i;
const OTHER_FEATURE = /\(\s*(?!(min-|max-)?(width|height|aspect-ratio)\s*[:<>=])[a-z-]+/i;

const FRAME_RULE = `${FRAME}{container:${CONTAINER} / inline-size;contain:layout paint;position:relative;min-height:100%}`;

// Split at the top level only: commas inside :is(...) or [attr="a,b"] stay where they are.
function splitTopLevel(text, separator) {
  const parts = [];
  let depth = 0;
  let quote = null;
  let start = 0;
  for (let index = 0; index < text.length; index += 1) {
    const character = text[index];
    if (quote) { if (character === quote) quote = null; continue; }
    if (character === '"' || character === "'") quote = character;
    else if (character === '(' || character === '[') depth += 1;
    else if (character === ')' || character === ']') depth -= 1;
    else if (character === separator && depth === 0) { parts.push(text.slice(start, index)); start = index + 1; }
  }
  parts.push(text.slice(start));
  return parts;
}

// Where the compound selector at the start of text ends: at its first space or combinator outside brackets and quotes.
function compoundEnd(text) {
  let depth = 0;
  let quote = null;
  for (let index = 0; index < text.length; index += 1) {
    const character = text[index];
    if (quote) { if (character === quote) quote = null; continue; }
    if (character === '"' || character === "'") quote = character;
    else if (character === '(' || character === '[') depth += 1;
    else if (character === ')' || character === ']') depth -= 1;
    else if (depth === 0 && /[\s>+~]/.test(character)) return index;
  }
  return text.length;
}

export function scopeSelector(selector) {
  const written = selector.trim();
  if (!written) return written;
  if (written.startsWith(FRAME) || written.startsWith(SCOPE)) return written;
  const page = /^(:root|html|body)(?![\w-])/i.exec(written);
  if (page) {
    const rest = written.slice(page[0].length);
    const end = compoundEnd(rest);
    const nested = /^\s*>?\s*(:root|html|body)(?![\w-])/i.exec(rest.slice(end));
    return `${SCOPE}${nested ? rest.slice(0, end) + rest.slice(end + nested[0].length) : rest}`;
  }
  return `${SCOPE} ${written}`;
}

function scopeSelectors(selectors) {
  return splitTopLevel(selectors, ',').map(scopeSelector).join(',');
}

// The rule an @media rule asking only about size becomes, around body: an @container rule on the frame, inside an
// @media screen rule when the query names the screen type; null for any other media query, which stays as written.
function containerRule(prelude, body) {
  const asked = prelude.replace(/^@media\s+/i, '');
  const negated = /^not\s+(screen|all)\s+and\s+/i.exec(asked);
  const typed = /^(only\s+)?(screen|all)\s+and\s+/i.exec(asked);
  const query = asked.slice((negated || typed || [''])[0].length);
  if (!SIZE_FEATURE.test(query) || OTHER_FEATURE.test(query) || /^(only\s+|not\s+)?(print|screen|all)\b/i.test(query)) return null;
  const condition = negated ? `not ${/\)\s+and\s+\(/i.test(query) ? `(${query})` : query}` : query;
  const contained = `@container ${CONTAINER} ${condition}{${body}}`;
  return typed && /screen/i.test(typed[2]) ? `@media screen{${contained}}` : contained;
}

function scopeDeclarations(declarations) {
  return declarations.replace(/(\d*\.?\d+)[dsl]?vw\b/g, '$1cqw').replace(/(\d*\.?\d+)v(min|max)\b/g, '$1cq$2');
}

// The end of the block that opens at text[open] ('{'), past strings and nested blocks.
function blockEnd(text, open) {
  let depth = 0;
  let quote = null;
  for (let index = open; index < text.length; index += 1) {
    const character = text[index];
    if (quote) { if (character === quote && text[index - 1] !== '\\') quote = null; continue; }
    if (character === '"' || character === "'") quote = character;
    else if (character === '{') depth += 1;
    else if (character === '}') { depth -= 1; if (depth === 0) return index; }
  }
  return text.length - 1;
}

function rewriteRules(text, scoped) {
  let out = '';
  let index = 0;
  while (index < text.length) {
    const open = text.indexOf('{', index);
    const semicolon = text.indexOf(';', index);
    if (open < 0) { out += text.slice(index); break; }
    if (semicolon >= 0 && semicolon < open && text.slice(index, semicolon).trim().startsWith('@')) {
      out += text.slice(index, semicolon + 1);
      index = semicolon + 1;
      continue;
    }
    const prelude = text.slice(index, open).trim();
    const close = blockEnd(text, open);
    const body = text.slice(open + 1, close);
    out += rewriteRule(prelude, body, scoped);
    index = close + 1;
  }
  return out;
}

function rewriteRule(prelude, body, scoped) {
  if (UNSCOPED_AT_RULES.test(prelude)) return `${prelude}{${body}}`;
  if (/^@media\b/i.test(prelude)) {
    const inner = rewriteRules(body, scoped);
    return containerRule(prelude, inner) || `${prelude}{${inner}}`;
  }
  if (GROUPING_AT_RULES.test(prelude)) return `${prelude}{${rewriteRules(body, scoped)}}`;
  if (prelude.startsWith('@')) return `${prelude}{${body}}`;
  return `${scoped ? scopeSelectors(prelude) : prelude}{${scopeDeclarations(body)}}`;
}

function withoutComments(css) {
  return css.replace(/\/\*[\s\S]*?\*\//g, '');
}

// The product's stylesheet kept inside the mounted view: selectors scoped to its wrapper, size media rules on the frame, the frame's rule first.
export function scopeCss(css) {
  return `${FRAME_RULE}
${rewriteRules(withoutComments(css), true)}`;
}

// The size conversion alone: width and height media rules on the frame, window widths as `cqw`, selectors as written.
export function containerCss(css) {
  return rewriteRules(withoutComments(css), false);
}

// Run as `node scope-css.mjs --container`: reads a JSON list of stylesheets on standard input and writes the list
// converted by containerCss, in the same order, to standard output.
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href && process.argv.includes('--container')) {
  let input = '';
  process.stdin.setEncoding('utf8');
  process.stdin.on('data', (chunk) => { input += chunk; });
  process.stdin.on('end', () => { process.stdout.write(JSON.stringify(JSON.parse(input).map(containerCss))); });
}
