---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Generate Fidelity Artifacts <!-- id:ep-g6kbrf -->

Story map: [Generate Fidelity Artifacts](../../../../.context/story-map.md#e-generate-fidelity-artifacts). Session release-1-2-fixes.

**Evidence mode.** Every scenario here is *Observed*: it holds for the Generate and Render actions today (`cdd_guidance/actions/generate`, `cdd_guidance/actions/render`, `harness/guidance_actions/guidance_actions.py`). They were written after exploratory testing round 1 (defects widget-01, 02, 06, 07, 09) showed the behaviour had no scenario.

### Domain terms

- ++slug++ — the word a call names a practice or a fidelity by, such as `stories` or `stories-story-map` (`PracticeSet.slugs`).
- ++guidance mapping++ — guidance sent as `{toolset, fidelity}`; its toolset names the practice by slug or by a `module:Class` ref (`GuidanceArgument`).
- ++saved file++ — the file a render to drawio, whiteboard or markdown saves beside its source (`RenderedFile`).
- ++session's root++ — the folder the session works in; a path a call names is read under it (`SessionFiles.from_root`).

> In steps: the bookshop project and its files are the examples below.

## Examples

### guidance a call names

| guidance | read as |
| --- | --- |
| ++stories-story-map++ | the story map fidelity of Stories |
| ++stories_story_map++ | no slug: underscores where the slug has hyphens |
| ++wibble-wobble++ | no slug |
| ++write the story map++ | prose, run once as text |
| ++{toolset: stories, fidelity: story_map}++ | the story map fidelity of Stories |
| ++{foo: bar}++ | a mapping that names no toolset |

### files of the bookshop project

| file | holds |
| --- | --- |
| ++.context/story-map.md++ | the story map: Sell Books, Take Orders, Place Order |
| ++.context/story-map.drawio++ | the story map's drawing, with Place Order moved by a person |
| ++.context/story-map.whiteboard++ | the story map's whiteboard |
| ++.context/returns.md++ | another story map: Manage Returns, Accept Return, Return Damaged Book |
| ++.context/empty.md++ | nothing |
| ++../outside/story-map.md++ | a story map in a folder beside the project |

## Story: Generate Fidelity Artifact <!-- id:st-jmvgla -->

### Evidence

| Source | Note |
|--------|------|
| `harness/guidance_actions/guidance_actions.py` `GUIDANCE_PARAMETER` | "Any other string is text this action runs once" |
| `harness/guidance_actions/guidance_actions.py` `UnknownGuidance` | a listed word that is no slug is refused, listing the slugs there are |
| Defects widget-01, widget-02 | a misspelt slug sent alone ran as text with no rules; a mapping whose toolset was a slug was refused as an unknown slug |

#### Scenario: Refuse a misspelt slug sent alone <!-- id:sc-0xqrk7 -->

Observed.

*Given* the bookshop session works on Stories <!-- id:st-xmwjpz -->
*When* Claude Code generates with guidance ++stories_story_map++ <!-- id:st-mijzrn -->
*Then* the call is refused, saying no practice or fidelity has the slug ++stories_story_map++ <!-- id:st-zr3usr -->
  *And* the refusal lists ++stories-story-map++ among the slugs there are <!-- id:st-h0bn3r -->

#### Scenario: Run prose once as text <!-- id:sc-9hhqqd -->

Observed.

*Given* the bookshop session works on Stories <!-- id:st-saoptt -->
*When* Claude Code generates with guidance ++write the story map++ <!-- id:st-txqt08 -->
*Then* the answer holds ++write the story map++ <!-- id:st-8z4klv -->

#### Scenario: Work on the practice a mapping names by its slug <!-- id:sc-w92eop -->

Observed.

*Given* the bookshop session works on Stories <!-- id:st-1ml4bt -->
*When* Claude Code generates with the guidance mapping ++{toolset: stories, fidelity: story_map}++ <!-- id:st-9uw7bi -->
*Then* the answer holds the rules of ++stories-story-map++ <!-- id:st-du7tv0 -->

#### Scenario: Refuse a mapping that names no toolset <!-- id:sc-pqt124 -->

Observed.

*Given* the bookshop session works on Stories <!-- id:st-b1xue4 -->
*When* Claude Code generates with the guidance mapping ++{foo: bar}++ <!-- id:st-jqhkxn -->
*Then* ++{foo: bar}++ is refused, saying a mapping names its practice in toolset <!-- id:st-l87q1z -->
  *And* the refusal lists ++stories-story-map++ among the slugs there are <!-- id:st-u8ncnr -->
