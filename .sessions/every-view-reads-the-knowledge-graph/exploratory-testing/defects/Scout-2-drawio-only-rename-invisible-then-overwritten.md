# Scout-2: A rename made in story-map.drawio only is never read, is shown as the markdown's name even when the drawio is opened, and the next save from markdown overwrites it without a word

- **Charter:** 1, Story map edits (card 3791cf4f28ab)
- **Tester:** Scout
- **Story:** Move Work Forward From Chat Bar > Edit Story Map Files In Story UI > Save Story Map Edit Through Domain ("An edit is saved in the story map file and rendered to the chosen formats"); module context: "A story map drawn in draw.io and read back draws the map the graph read from the drawing (`graph_reads_drawings`)". No scenario covers an edit made in the drawing while the markdown is beside it.
- **Module and class:** `cdd_guidance/practices/stories/model/story_map_files.py` (`STORY_MAP_SUFFIXES`, one file per map, markdown before drawio: the drawio beside a markdown map is never read), `OpenedStoryMap.shown` / `_write_beside` (`opened_story_map.py`), `StoryMap.load`.
- **Severity:** wrong result (a person's edit is lost silently; the tool shows a drawing's file with names the drawing does not hold). Could be read as intended ("markdown is the source"); if so, it is still a misleading message, since nothing warns.

## Steps

Server 48101, build 834b670f4, project `C:\dev\_hardening\every-view\story-map-edits\small`, session `scout-map`, story-map fidelity with markdown and drawio chosen, `.context/story-map.md` and `.context/story-map.drawio` both written by an earlier save.

1. By hand, in story-map.drawio change `label="Cancel Order"` (the cell with `cdd_id="st-aaaa04"`) to `label="Abort Order"`.
2. `story-map.show {"file":".context/story-map.md"}` - shows Cancel Order.
3. `story-map.show {"file":".context/story-map.drawio"}` - answers `"file": ".context/story-map.drawio"` and still names st-aaaa04 Cancel Order.
4. `graph.return_nodes {"filter":{"name":"Abort Order"}}` - `[]`.
5. `story.rename {"file":".context/story-map.drawio","identity":"st-aaaa03","name":"Submit Order"}` - refused: "saving would rewrite .context/story-map.drawio beyond the edit" (file left alone - fine, but it gives no hint that the drawing differs from the map).
6. `story.rename {"file":".context/story-map.md","identity":"st-aaaa07","name":"Pay By Card Now"}` - an unrelated edit.

## Expected

Either the drawing's rename is read (the module context says the graph reads drawings back, and both formats carry the same identity), or at least the conflict is reported: show/save says the drawing names st-aaaa04 differently from the markdown, and a save does not silently replace a person's edit ("edits that overwrite another edit").

## Actual

Step 6 rewrites story-map.drawio with `label="Cancel Order"`; "Abort Order" is gone and no answer or log mentions it. Step 3 presents the drawio file as holding the markdown's names, so a Story UI opened on `?file=.context/story-map.drawio` shows a map the file does not hold.

## Tier that should catch it

Heavy (`story_map_edits_spec.py` runs a real cdd server): an example that edits the drawing by hand, saves from markdown, and checks the drawing's edit is either kept or reported. None edits the drawing between saves.

## Triage (Quill, card da5f776ccd61)

- **Status:** confirmed (wrong result, major: a person's edit in the drawing is overwritten without a word).
- **Cause:** one file is read for each story map, its markdown before its drawio (`preferred_maps`, `story_map_files.py`), so the graph never reads a drawing that sits beside its markdown; the model the graph gives for `story-map.drawio` is the markdown's (step 3). A save from markdown then draws the drawing again from the markdown's names (`OpenedStoryMap._write_beside`), over the person's rename. Same cause as Prism-3 (card fff549acdb7c).
- **Fix in hand:** waiting on the lead, since `opened_story_map.py` is on the markdown save path (Dash's area): a save refuses to draw over a drawing whose cells name an identity otherwise than the map as read before the edit, names those cells, and says to render the drawing back to markdown first (which Prism-3's fix makes take the drawing's edits).

## Triage and fix (Dash, card e605f0e0bcc3: story map edits go through the knowledge graph)

- **Status:** confirmed, fixed. A save from the markdown drew the map over the drawing, taking a rename made in the drawing alone away.
- **Fix:** `OpenedStoryMap._refuse_drawn_otherwise` (`cdd_guidance/practices/stories/model/opened_story_map.py`): before a save draws a chosen diagram format, it reads the drawing and compares each epic and story it names, by identity, with the names the map was shown with. A drawing that names one otherwise refuses the save, every file written so far put back: "story-map.drawio names X as Y: render the drawing back to markdown first, which takes its edits, then repeat the edit".
- **Test:** `story_map_edits_spec.py`, context "whose drawing renamed a story by hand, saved from its markdown" (red before: the drawing was drawn over).
