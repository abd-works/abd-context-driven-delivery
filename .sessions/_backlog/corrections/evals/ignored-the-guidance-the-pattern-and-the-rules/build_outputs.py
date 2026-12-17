"""Theme 2 of .context/failure-taxonomy.md, "Ignored the guidance, the pattern and the rules it was given": builds the
re-sort of theme 1's 62 cases, the list of every theme 2 card counted, the open codes and the cases.

Run after collect_cards.py, classify_cards.py, person_words.py, rule_homes.py and violation_cards.py:

    python build_outputs.py <scratch folder holding cards.json, classified.jsonl, person_words.jsonl, hand_commits.json, bodies.txt>
"""
from __future__ import annotations
import json, os, re, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
THEME_1 = os.path.join(HERE, "..", "said-done-without-the-real-outcome", "tasks.jsonl")
AUDIT = r"C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\architecture-audit.md"
SCRATCH = sys.argv[1]

# ---------------------------------------------------------------------------------------------------------------
# 1. Theme 1's 62 cases sorted again by their cause. Every case not named here stays theme 1: its text says the work
#    was called done while the outcome asked for did not work (thin tests, an edge case, part of the ask left out).
RESORT = {
    "0b14034d3d3b": ("both", "the person had to say it four ways ('EVERY NODE', 'FULL STOP'): removal was built per practice, not once in the shared graph edit path the pattern names"),
    "4db98525aafb": ("both", "the person: 'again make sure you are fixing this for ALL it should be common logic'; the move was fixed per tree, not in the common move code"),
    "283f5dc7c4af": ("both", "the person: 'ALL KG need to work like this'; a new node waited for a file read because the tree did not draw the edit at once from the graph's answer (pattern rule node-edits-drawn-at-once)"),
    "36356da691fc": ("theme 2", "the person: 'said this a million times'; each pane drew its own header and actions instead of one shared look on the base pane view"),
    "a3baa9fdbf12": ("both", "every edit started a whole tree read, which the CDD architecture forbids (architecture-audit.md line 39); the race it caused is the theme 1 part"),
    "19c7d566207b": ("both", "format alignment kept a second copy of the leading-format rule (PROSE_GROUP repeating _DOCUMENT_GROUP) and the class model was not updated through the ooad-class node tools"),
    "48f28c2d4c45": ("both", "a duplicate card was chosen by which sat first, not by the story's id; the graph identity rule says join by identity, never by name or order"),
    "4700fe424d01": ("both", "a render dropped a person's shapes; the pattern rules render-keeps-every-line and format-says-what-it-leaves-out say what a render must keep and name"),
    "15cabd7b3499": ("both", "real clocks, locks and threads in unit examples; the TDD supplement's slow-test-split-by-tier rule says fake them and move the real crossing to a heavy spec"),
    "cca7f15a0a3a": ("both", "header tests held several outcomes each; the spec rules say one outcome per it, and the stylesheet guard was too thin to catch nested rules"),
    "fddc80f8032b": ("both", "the parent window was decided in two places (the hub's list and the page's click); the pattern's view-state-lives-in-the-domain says the domain object alone holds it"),
    "b6da9065ee7e": ("both", "the panel kept its own hand list of safe-to-resend reads (READ_ROUTES) beside the server's @idempotent marks, Python facts copied by hand into TypeScript (architecture-audit.md line 27)"),
}

# Cards the word patterns caught that do not fit theme 2 on reading.
NOT_THEME_2 = {
    "43badf4aa4c8": "'again and again' describes the person pressing Fix in the product, not a reminder",
    "cc4c9a772047": "'again and again' describes the person saving an answer in the product, not a reminder",
    "f8e72a7139ba": "names the pattern overlay as a feature of the panel",
    "d1966d5d81a2": "names the Performance overlay chat it blocks",
    "d9d60c085bdd": "new work that says to follow the Performance overlay",
    "5adae06dedd0": "new work that says to follow the Performance overlay",
    "a82199ee94a0": "words matched by chance; a review defect of theme 1",
    "e1935019f1fa": "a thin spec, theme 1",
    "4133fcc16667": "a thin spec, theme 1",
    "40cea6d3398b": "the proof covered too few practices: theme 1",
}

PRIMARY = {  # the sub-pattern a card's cause fits best, where the first word match is not it
    "eb2fa22cbd18": "rule broken: old API kept",
    "58d7af762e6b": "TDD overlay skipped",
    "0b14034d3d3b": "built per practice, not once in the common code",
    "4db98525aafb": "built per practice, not once in the common code",
    "7430b00a4b00": "built per practice, not once in the common code",
    "a8a4d9d9dfb9": "built per practice, not once in the common code",
    "283f5dc7c4af": "built per practice, not once in the common code",
    "36356da691fc": "built per practice, not once in the common code",
    "89dfd44e949c": "hand edits instead of node tools",
    "c44f1252b9be": "guidance changed in the wrong home",
    "4700fe424d01": "object model beside the pattern",
    "a3baa9fdbf12": "object model beside the pattern",
    "fddc80f8032b": "object model beside the pattern",
    "b6da9065ee7e": "object model beside the pattern",
    "19c7d566207b": "object model beside the pattern",
    "15cabd7b3499": "TDD overlay skipped",
    "cca7f15a0a3a": "check too thin to find what the rules ask",
    "48f28c2d4c45": "rule broken: join by name",
}

# Cards read on the queue whose words the patterns missed.
EXTRA = {
    "c44f1252b9be": ("guidance changed in the wrong home", "the person: CDD architecture HAS TO BE FOLLOWED FOR ALL CODING AND TEST; the lead then wrote a second rule instead of choosing the overlay"),
    "db076cdd44df": ("hand edits instead of node tools", "follow-on of 89dfd44e949c: the overlays tell their user to use the node tools first"),
    "e79cde695769": ("hand edits where the node tools have a gap", "the pattern rule node-tools-cover-the-schema had no check; this spec starts red with every node fact no tool edits"),
    "96079e08ad7e": ("hand edits where the node tools have a gap", "a control's links had to be written by hand: no UX map node tool wrote them"),
    "412b68f95be9": ("object model beside the pattern", "the person: did you follow the cdd architecture; the audit found about 45 places it was not followed"),
}

# ---------------------------------------------------------------------------------------------------------------
# 3. Open codes, written by reading each card, its commits and the person's words. Ordered as they were coded: the
#    person's own words first, spread across the days and sub-patterns. `new` says whether the code added a
#    sub-pattern the earlier codes did not have, which is how saturation was judged.
P = r"C:\Users\jeffa\.claude\projects"
GF = P + r"\C--dev-abd-cdd-graph-fixes"
MAIN = P + r"\C--dev-abd-context-driven-delivery"
CODES = [
    dict(chat="f2739acd", day="2026-12-09", card=None, sub="object model beside the pattern", new=True,
         note="The person says the architecture was forgotten three times the day before, and asks that a project or session point at the parts of the architecture knowledge graph that are mandatory, so a chat cannot leave them out.",
         ev=[("transcript", r"C:\Users\jeffa\.cdd\transcripts\13222fb923ec-f2739acd-8730-460a-83fe-abc07a4b4e9b.jsonl.gz", "6946", "a prject and or sessin should point the architecture ... fogtot the archotecture 3 times!")]),
    dict(chat="95015c6b", day="2026-12-10", card=None, sub="hand edits instead of node tools", new=True,
         note="After a day of the chat editing files by hand when node tools failed, the person stops it: every failure goes with its data to the chat that fixes the tools, then the call is tried again. The rule later became mcp-fail-loud's node tools section.",
         ev=[("transcript", MAIN + r"\95015c6b-*.jsonl", "26231", "Let's stop hand eiditing / Change instructions send all failures with exact data to replicate the error"),
             ("transcript", MAIN + r"\95015c6b-*.jsonl", "27586", "the explorer must give each step its own row (patched by ha")]),
    dict(chat="(main, UX)", day="2026-12-10", card=None, sub="generated artifacts made without the templates and guidance", new=True,
         note="Generating the UX mockup, the chat hand-drew a Guidance Panel artboard on the design canvas instead of putting screens and step states in ux.json for render_story_canvas to draw, and widened the map's scope against the in-scope-epics-only rule.",
         ev=[("file", r"C:\dev\abd-cdd-graph-fixes\harness\.context\ux\corrections.log", "3-4", "hand-drew a GuidancePanel artboard on the canvas instead of screens + step_states in ux.json drawn by render_story_canvas"),
             ("file", r"C:\dev\abd-cdd-graph-fixes\harness\.context\ux\corrections.log", "5", "why would you put the scenario text into the prototype but not actually update the prototype screen")]),
    dict(chat="e0e3aa50", day="2026-12-10", card=None, sub="closed without the rules", new=True,
         note="A failure in the change log was put down as old and not caused by this chat's change, and left. The person: stop ignoring failures, weigh them against the work. AGENTS.md's 'Never ignore a failure' comes from here.",
         ev=[("transcript", MAIN + r"\e0e3aa50-*.jsonl", "32771", "stop ignirng failures please - analus agains te work and prioritize accordingl.y"),
             ("transcript", MAIN + r"\e0e3aa50-*.jsonl", "32693", "It was already showing in this session before my changes, and it isn't caused")]),
    dict(chat="0a80d446", day="2026-12-11", card=None, sub="generated artifacts made without the templates and guidance", new=False,
         note="The mockup robot had been told to fix the design canvas that showed one story per screen, and the UX guidance had been fixed for it; the person has to tell the lead to tell it again, then to use the templates and guidance.",
         ev=[("transcript", MAIN + r"\0a80d446-*.jsonl", "7542", "MOckup had instrctions to fix the shit dedsin canvas ... TELL mockup agin if you hasve to!"),
             ("transcript", MAIN + r"\0a80d446-*.jsonl", "9070", "use templates and guidance isntread1")]),
    dict(chat="a80651f3", day="2026-12-11", card=None, sub="worked without reading the code and context it was given", new=True,
         note="The chat described how sessions and branches work without reading the session code; the person tells it to read how a session works.",
         ev=[("transcript", MAIN + r"\a80651f3-*.jsonl", "4990", "you dont knwo hwat the f u are talking abloujt cux you not looking at the code! ... RAED how sesion works !")]),
    dict(chat="(violation data)", day="2026-12-10", card="99bd652d6294", sub="closed without the rules", new=False,
         note="One card's commits added 994 rule violations, 739 of Clean Engineering and 260 of the TDD supplement (operation-has-a-proving-test and its kin), and removed none; violations-accepted.json holds one acceptance in all.",
         ev=[("file", r"C:\dev\abd-cdd-graph-fixes\.sessions\_backlog\corrections\research\card-outcomes.jsonl", "", "card 99bd652d6294 violations_net 994"),
             ("file", r"C:\dev\abd-cdd-graph-fixes\.context\violations-accepted.json", "", "one accepted violation: delete-unused-operations on report.ts")]),
    dict(chat="675abeb0", day="2026-12-14", card=None, sub="Performance overlay skipped", new=True,
         note="The Performance overlay's instructions said to test every edit combination across every practice; the audit covered a few. The person asks why it was ignored completely, then stops the heavy runs until the base performance is right.",
         ev=[("transcript", MAIN + r"\675abeb0-*.jsonl", "26549", "the perofrmance instrucitns weerre clear test ecert edit combinastin across ewrv ery practicve why did y ignore it completely"),
             ("transcript", MAIN + r"\675abeb0-*.jsonl", "26544", "It wasn't wasted, but it covered too little, and that was my mistake when I set it up.")]),
    dict(chat="675abeb0", day="2026-12-14", card="89dfd44e949c", sub="hand edits instead of node tools", new=False,
         note="The lead put 'change structure through the node tools' in the robot brief only. The person: it is a core rule of every implementation fidelity, because robots keep ignoring it.",
         ev=[("transcript", MAIN + r"\675abeb0-*.jsonl", "26277", "this is not a robot rule! it needs to be a core ru"),
             ("card", "89dfd44e949c", "", "If the robots keep ignoring it then put it in the robot but it needs to go in the clean engineering tool guidance 1st")]),
    dict(chat="675abeb0", day="2026-12-14", card=None, sub="object model beside the pattern", new=False,
         note="The Performance design gave the overlay its own LERN file reads; the person points out reading a stack's files is the pattern's job, and the CDD architecture already says so.",
         ev=[("transcript", MAIN + r"\675abeb0-*.jsonl", "23912", "patterns would not have file reads for LERN --> thats the patterns job! ... we have cdd architectrure")]),
    dict(chat="08ff915d", day="2026-12-14", card=None, sub="worked without reading the code and context it was given", new=False,
         note="The chat applied an AGENTS.md import rule too widely and kept a refactor question open; the person: told it three million times.",
         ev=[("transcript", MAIN + r"\08ff915d-*.jsonl", "1192", "ive told you to 3 million fiuckikng tinmes"),
             ("transcript", MAIN + r"\08ff915d-*.jsonl", "1188", "That rule only constrains Python imports, so I applied it too widely")]),
    dict(chat="(main)", day="2026-12-15", card="6dd6cbfd8fcc", sub="hand edits instead of node tools", new=False,
         note="A review passed two graph fix cards with notes: new classes and members had no tests of their own and were written by hand, not through the node tools.",
         ev=[("card", "6dd6cbfd8fcc", "", "have no tests of their own and were written by hand, not through the node tools")]),
    dict(chat="3532605b", day="2026-12-15", card=None, sub="object model beside the pattern", new=False,
         note="The graph had several read routes; the fix gives it one way to read. The person: the code model already said one way, and the chat should have built it that way first.",
         ev=[("transcript", MAIN + r"\3532605b-*.jsonl", "6886", "insane you didnjt do it that way in fist place despite te best instruction ... chack the code model"),
             ("transcript", MAIN + r"\3532605b-*.jsonl", "6869", "Part 1, now: the graph gets its one way to read")]),
    dict(chat="7f85934a", day="2026-12-15", card=None, sub="hand edits where the node tools have a gap", new=True,
         note="Prose around nodes (module introductions, constraints, notes) is written by hand because no node tool holds it. The person: put it on the base node, where every practice gets it, rather than leave a gap. 33 commits of 2026-12-14 to 16 say 'by hand, since no node tool writes it'.",
         ev=[("transcript", MAIN + r"\7f85934a-*.jsonl", "32741", "why arent we adding these into either base node (eviudence ;niotes  is a common attribure of many nodes"),
             ("commit", "7669b8c9f", "", "the realizations by hand, since no node tool writes one"),
             ("commit", "6904a7194", "", "by hand: no node tool moves a story's section between two scenarios files")]),
    dict(chat="23a782dc / graph-fixes", day="2026-12-16", card="0b14034d3d3b", sub="built per practice, not once in the common code", new=True,
         note="Removing a node left edges in other practices' files because removal was built per practice. The person says it four ways; the card asks for one shared graph edit path every node tool goes through.",
         ev=[("card", "0b14034d3d3b", "", "you remove a node, you remove its edges. FULL STOP"),
             ("card", "0b14034d3d3b", "", "Built once in the shared graph edit path every node tool goes through, never per practice or kind")]),
    dict(chat="graph-fixes", day="2026-12-16", card="a8a4d9d9dfb9", sub="built per practice, not once in the common code", new=False,
         note="The card that was to make renames lead links the shared way was called done while DDD and Clean Engineering still rewrote their own links on a rename.",
         ev=[("card", "a8a4d9d9dfb9", "", "Its done condition says no practice keeps a rename or move path of its own for links, but two still do")]),
    dict(chat="graph-fixes", day="2026-12-16", card="6893aa2b1e4b", sub="object model beside the pattern", new=False,
         note="Four pieces of code each read a type's link declarations from the schema and disagree, where the pattern has one reading.",
         ev=[("card", "6893aa2b1e4b", "", "Four pieces of code read a type's written: block and its is: chain, and they disagree")]),
    dict(chat="graph-fixes", day="2026-12-16", card="48f28c2d4c45", sub="rule broken: join by name", new=True,
         note="A board with two cards for one story kept whichever sat first, not the card carrying the story's id.",
         ev=[("card", "48f28c2d4c45", "", "joined by identity, never by the name or by which sits first")]),
    dict(chat="graph-fixes", day="2026-12-16", card="b444044961b5", sub="rule broken: old API kept", new=True,
         note="The whole read was deleted but about 20 heavy specs still called it, so the old seam was not finished in one pass as the coding rule asks.",
         ev=[("card", "b444044961b5", "", "About 20 heavy specs still call the deleted reads")]),
    dict(chat="graph-fixes", day="2026-12-16", card="15cabd7b3499", sub="TDD overlay skipped", new=True,
         note="Real clocks, locks and threads sat in unit examples; the review asks for fakes and a heavy spec, as the TDD supplement's tier rule says.",
         ev=[("card", "15cabd7b3499", "", "Fake the clock and the lock in the unit examples; move the real thread examples to a heavy spec")]),
    dict(chat="graph-fixes", day="2026-12-16", card="66d34c3befd1", sub="check too thin to find what the rules ask", new=True,
         note="The check told the person unread files 'are checked at hardening', but nothing checks them there, and a whole-folder validate reads only files no rule has judged.",
         ev=[("card", "66d34c3befd1", "", "a whole-folder validate reads only files no rule has judged")]),
    dict(chat="fc18b9a2", day="2026-12-16", card="412b68f95be9", sub="object model beside the pattern", new=False,
         note="After 219 commits from 83 cards, the person asks whether the CDD architecture was followed. The audit finds about 45 places it was not: a second domain model in the Story UI, Python facts copied into TypeScript, subclassed clients, edits sent by tool name, decisions made in the page.",
         ev=[("card", "412b68f95be9", "", "validate ALL FIXES in this queue; did you follow the cdd architecture; if not FIX ASAP"),
             ("file", AUDIT, "26-39", "Python facts copied by hand ... Edits sent by tool name ... Moves skip the shared batch edit"),
             ("file", AUDIT, "45-51", "A second domain model: the page has its own classes for epics, stories, scenarios")]),
    dict(chat="graph-fixes", day="2026-12-16", card="f52f37f95694", sub="object model beside the pattern", new=False,
         note="The Story UI is a 2,465-line page with its own classes for every story node, its own saving and API, and settings in browser storage.",
         ev=[("card", "f52f37f95694", "", "story-map-views.tsx (2,465 lines) is not started from the generated views"),
             ("file", AUDIT, "45-50", "Hand-written client: StoryMapClient subclasses the generated client and keeps page state in it")]),
    dict(chat="graph-fixes", day="2026-12-16", card="997752a83274", sub="object model beside the pattern", new=False,
         note="The board and chat bar subclass four generated clients and call about 30 tools by name with untyped arguments.",
         ev=[("card", "997752a83274", "", "Four subclasses of generated clients (board-client.tsx:21, ticket-client.tsx:24, backlog-item-client.tsx:15"),
             ("file", AUDIT, "70", "Subclassed clients: four hand-written clients subclass generated ones.")]),
    dict(chat="graph-fixes", day="2026-12-16", card="dd2a52877138", sub="object model beside the pattern", new=False,
         note="A drop in the tree called the generated client directly instead of the shared batch edit, so the moved node kept its old path and its next edit failed.",
         ev=[("card", "dd2a52877138", "", "A drop calls moveBefore/moveUnder on the generated client directly"),
             ("commit", "77981ff90", "", "A drop called the node's client, whose answer the tree never drew"),
             ("file", AUDIT, "38", "Moves skip the shared batch edit: their answer is never applied")]),
    dict(chat="graph-fixes", day="2026-12-16", card="e2baba0d1aa1", sub="object model beside the pattern", new=False,
         note="The Story UI sent edits and read the whole map back its own way, instead of the shared EditSending and DrawnEdits the Knowledge Graph uses.",
         ev=[("card", "e2baba0d1aa1", "", "instead of the shared EditSending/DrawnEdits the Knowledge Graph and Node Editor use")]),
    dict(chat="graph-fixes", day="2026-12-16", card="c4f072ef9c9d", sub="object model beside the pattern", new=False,
         note="Which violations count, the format rule and the overlay toggles were decided in TypeScript with no Python object behind them.",
         ev=[("card", "c4f072ef9c9d", "", "Decisions made in TypeScript that Python must own"),
             ("file", AUDIT, "59-60", "Violations report: it has no Python object, and the page decides which rules and files count.")]),
    dict(chat="graph-fixes", day="2026-12-16", card="36356da691fc", sub="built per practice, not once in the common code", new=False,
         note="Each pane put its own actions in its own place; the person had asked for one look many times.",
         ev=[("card", "36356da691fc", "", "Comments in content viewer belong on top, said this a million times.")]),
    dict(chat="fc18b9a2", day="2026-12-16", card="7430b00a4b00", sub="built per practice, not once in the common code", new=False,
         note="Moving a new epic to the top did nothing; the person, again, says it has to be common Knowledge Graph code.",
         ev=[("transcript", GF + r"\fc18b9a2-cb0b-417c-a24b-aba085c745bb.jsonl", "52233", "moving to an order not working either - again this needs to be COMMON KG CODE")]),
    dict(chat="fc18b9a2 / lead", day="2026-12-16", card="c44f1252b9be", sub="guidance changed in the wrong home", new=True,
         note="Asked to make the architecture binding, the lead wrote a second always-on rule, then widened the pattern's scope; both wrong, because the pattern is an overlay chosen on the ticket. The fix to theme 2 itself went around the guidance.",
         ev=[("transcript", GF + r"\fc18b9a2-cb0b-417c-a24b-aba085c745bb.jsonl", "64568", "CDD arcghiecvure HAQS TO BE FOLLOWED FOR ALL COPDING AND TEST"),
             ("file", r"C:\dev\abd-cdd-graph-fixes\cdd_guidance\rules\corrections.log", "6-7", "lead, again: then made the pattern alwaysApply and widened its scope. Also wrong")]),
    dict(chat="fc18b9a2", day="2026-12-16", card=None, sub="worked without reading the code and context it was given", new=False,
         note="Robots stopped to ask decisions the architecture guidance, robot brief, specs and models already answer.",
         ev=[("transcript", GF + r"\fc18b9a2-cb0b-417c-a24b-aba085c745bb.jsonl", "22133", "do not block onm any decisns you have the arcihgexcuyre guidance robot instricxujtns ; USE those!")]),
    dict(chat="fc18b9a2", day="2026-12-16", card=None, sub="object model beside the pattern", new=False,
         note="A plan treated code and markdown as one graph and proposed updating tests by hand on a removed scenario; the person: tests follow the languages chosen and the pattern overlay.",
         ev=[("transcript", GF + r"\fc18b9a2-cb0b-417c-a24b-aba085c745bb.jsonl", "17175", "you update the tests according to the langiages chosen and by the pattern overlay")]),
    dict(chat="graph-fixes", day="2026-12-16", card="caffa1efa7fb", sub="TDD overlay skipped", new=False,
         note="Eight unit examples run 69 to 101 ms alone and fail the 100 ms budget at random in the tier; the slow-test rule says rewrite them when a run shows them.",
         ev=[("card", "caffa1efa7fb", "", "so they still go over the 100 ms budget at random in the whole tier")]),
    dict(chat="graph-fixes", day="2026-12-16", card="b6da9065ee7e", sub="object model beside the pattern", new=False,
         note="The panel keeps its own list of reads safe to resend beside the server's marks, a Python fact copied into the page.",
         ev=[("card", "b6da9065ee7e", "", "Add a spec that fails when a route on the panel's read list is a tool the server does not mark @idempotent")]),
    # Codes 35 to 51, added to test saturation: none adds a sub-pattern.
    *[dict(chat="graph-fixes", day="2026-12-16", card=k, sub=sub, new=False, note=note, ev=[("card", k, "", q)]) for k, sub, note, q in [
        ("7dad85186164", "object model beside the pattern", "Page servers read any path on disk with their own root rules instead of the file manager's tool, which checks the session's folders.", "Files read only through the file manager inside the session's folders"),
        ("735739ca686f", "object model beside the pattern", "Only Stories was marked for TypeScript generation, so four practices had no generated client and no edits in the Knowledge Graph.", "Only stories/model/story_map.py carries @language_adapter(language='typescript')"),
        ("d06381eea1c5", "object model beside the pattern", "No generated base view or client existed, so every generated view repeated the base fields and edits by hand.", "Emit from PersistentNode one NodeClientGenerated and NodeViewGenerated"),
        ("fab720c6be24", "object model beside the pattern", "A board drop sent two or three tool calls decided in the page, where one domain operation should answer.", "sends two or three tool calls per drop"),
        ("8acdaf08f351", "object model beside the pattern", "The page cast nodes to hand types and hid their values, while graph.editable_facts already answered them and nothing called it.", "graph.editable_facts (graph.py:1475, generated in graph.ts) answers each fact's value, tool and arguments and nothing calls it"),
        ("eb2fa22cbd18", "rule broken: old API kept", "Old rules-switch names stayed beside the new ones, and a story test checked only 'above 0'.", "old rules-switch names go"),
        ("58d7af762e6b", "TDD overlay skipped", "Heavy specs restored a hand-written save instead of going through what production does, so the boundary they exist to prove was never crossed.", "restores a hand-written save with reads.open and practices.reopen_from, skipping what GraphReads._restored_by_names"),
        ("f2a3244065d2", "TDD overlay skipped", "A lock class had no spec of its own and a bug in its release order.", "has no spec of its own"),
        ("8de4e8e7858c", "TDD overlay skipped", "The Kanban's new sending path shipped with no spec.", "has no spec; add examples against a fake fix-sending answer"),
        ("fddc80f8032b", "object model beside the pattern", "The parent window was set both by the hub's list and the page's click.", "The hub's listed sync alone sets the layout's parent"),
        ("4700fe424d01", "object model beside the pattern", "A Miro render dropped a person's shapes; the pattern says a render keeps every line and names what it leaves out.", "A Miro render over a board keeps the shapes a person added"),
        ("e79cde695769", "hand edits where the node tools have a gap", "The pattern rule node-tools-cover-the-schema existed only as words; this spec makes it fail for each fact no tool edits.", "This is the rule node-tools-cover-the-schema (CDD architecture pattern) made executable"),
        ("96079e08ad7e", "hand edits where the node tools have a gap", "Merging screens, a control's links had to be written by hand for lack of a UX node tool.", "a control's links had to be written by hand"),
        ("283f5dc7c4af", "built per practice, not once in the common code", "A new node showed only after a file read; the person asks for it at once in every tree, fixed once in the shared tree code.", "Fix it once in the shared tree code so every practice's tree behaves the same; no per-practice patch"),
        ("a3baa9fdbf12", "object model beside the pattern", "Each edit started a whole tree read, which the architecture forbids, and an older read drew over a newer one.", "Each edit starts a fresh tree read and an older read finishing last draws over a newer one"),
        ("db076cdd44df", "hand edits instead of node tools", "The node-tools-first rule had to be carried to every overlay as well, at the person's word.", "yes as well as ovelays"),
        ("19c7d566207b", "object model beside the pattern", "Format alignment kept its own copy of the leading-format rule beside the session's master.", "keeps its own rule only when no master is set; one rule, so PROSE_GROUP stops repeating _DOCUMENT_GROUP"),
    ]],
]

# ---------------------------------------------------------------------------------------------------------------


def jl(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")]


def card_line(card, files):
    for f in files:
        try:
            for n, line in enumerate(open(f, encoding="utf-8"), 1):
                if f'"id": "{card}"' in line:
                    return f, str(n)
        except OSError:
            pass
    return (files[0] if files else ""), ""


def resolve_transcript(where, line, person):
    if "*" not in where:
        return where
    stem = os.path.basename(where).split("-")[0]
    for r in person:
        if os.path.basename(r["source"]).startswith(stem) and str(r["line"]) == line.split("-")[0]:
            return r["file"]
    for r in person:
        if os.path.basename(r["source"]).startswith(stem):
            return r["file"]
    return where


def fix_check(bodies, shas):
    """The failing example a fix commit names, as its check."""
    for sha in shas:
        body = bodies.get(sha, "")
        m = re.search(r"(Failing (first|before)|[Rr]ed (first|before))[:,]?\s*([^\n]{20,400}?)(\.\s|\n|$)", body)
        if m:
            return f"{m.group(4).strip()} (named in {sha})"
    return ""


def main():
    cards = {c["id"]: c for c in json.load(open(os.path.join(SCRATCH, "cards.json"), encoding="utf-8"))}
    classified = {x["card"]: x for x in jl(os.path.join(SCRATCH, "classified.jsonl"))}
    person = jl(os.path.join(SCRATCH, "person_words.jsonl"))
    hand = json.load(open(os.path.join(SCRATCH, "hand_commits.json"), encoding="utf-8"))
    violations = jl(os.path.join(HERE, "violation-cards.jsonl"))
    bodies = {}
    for part in open(os.path.join(SCRATCH, "bodies.txt"), encoding="utf-8", errors="replace").read().split("\x01")[1:]:
        head, _, body = part.partition("\n")
        bodies[head.split()[0]] = body

    def commits_of(cid):  # oldest first
        return [s for s, _, _ in reversed(cards.get(cid, {}).get("commits", []))]

    # 1. re-sort
    theme1 = jl(THEME_1)
    with open(os.path.join(HERE, "resort-theme-1.jsonl"), "w", encoding="utf-8") as out:
        for t in theme1:
            theme, why = RESORT.get(t["task"], ("theme 1", "called done while what was asked did not work: " + t["found"][:140]))
            out.write(json.dumps({"task": t["task"], "kind": t["kind"], "found": t["found"], "theme": theme, "reason": why}, ensure_ascii=False) + "\n")

    # 2. every theme 2 card counted
    listed = {}

    def add(cid, sub, source, reason, day=None):
        c = cards.get(cid, {})
        e = listed.setdefault(cid, {"card": cid, "title": c.get("title", ""), "days": sorted({d for d in c.get("days", []) if d >= "2026-12-09"}) or ([day] if day else []),
                                    "sub_patterns": [], "sources": [], "reason": reason})
        if sub not in e["sub_patterns"]:
            e["sub_patterns"].append(sub)
        if source not in e["sources"]:
            e["sources"].append(source)

    for cid, x in classified.items():
        if x["theme_2"] and cid not in NOT_THEME_2:
            sub = PRIMARY.get(cid, x["sub_patterns"][0])
            add(cid, sub, x["kind"], x["reason"][60:260].strip())
    for cid, (sub, why) in EXTRA.items():
        add(cid, sub, "read on the queue", why)
    for cid, (theme, why) in RESORT.items():
        if theme != "theme 1":
            add(cid, PRIMARY.get(cid, "object model beside the pattern"), "theme 1 case re-sorted", why)
    for h in hand:
        for cid in h["cards"]:
            if cid in cards:
                add(cid, "hand edits where the node tools have a gap", f"commit {h['sha']}", h["quote"][:200], h["date"])
    for v in violations:
        homes = ", ".join(f"{k} {sum(r.values())}" for k, r in v["added_by_home"].items())
        add(v["card"], "closed without the rules", "violation data", f"added {v['violations_net']} violations, neither removed nor accepted ({homes})", v["first"][:10])
    for cid, sub in PRIMARY.items():
        if cid in listed and sub not in listed[cid]["sub_patterns"]:
            listed[cid]["sub_patterns"].insert(0, sub)
        elif cid in listed:
            listed[cid]["sub_patterns"].remove(sub)
            listed[cid]["sub_patterns"].insert(0, sub)
    with open(os.path.join(HERE, "theme-2-cards.jsonl"), "w", encoding="utf-8") as out:
        for e in sorted(listed.values(), key=lambda e: (e["days"][-1] if e["days"] else "", e["card"]), reverse=True):
            out.write(json.dumps(e, ensure_ascii=False) + "\n")

    # 3. open codes
    with open(os.path.join(HERE, "codes.jsonl"), "w", encoding="utf-8") as out:
        for n, c in enumerate(CODES, 1):
            evidence = []
            for source, where, lines, quote in c["ev"]:
                if source == "card":
                    f, line = card_line(where, cards.get(where, {}).get("files", []))
                    evidence.append({"source": "card", "where": f"{f} (card {where})", "lines": line, "quote": quote})
                elif source == "transcript":
                    evidence.append({"source": "transcript", "where": resolve_transcript(where, lines, person), "lines": lines, "quote": quote})
                else:
                    evidence.append({"source": source, "where": where, "lines": lines, "quote": quote})
            out.write(json.dumps({"code": n, "day": c["day"], "chat": c["chat"], "card": c["card"], "sub_pattern": c["sub"],
                                  "new_sub_pattern": c["new"], "note": c["note"], "evidence": evidence}, ensure_ascii=False) + "\n")

    # 4. cases: every theme 2 card with work called done and a fix
    reviews = {t["task"]: t for t in theme1}
    with open(os.path.join(HERE, "cases.jsonl"), "w", encoding="utf-8") as out:
        n_held = n_kept = 0
        for e in listed.values():
            cid, sub = e["card"], e["sub_patterns"][0]
            fix = commits_of(cid)
            x = classified.get(cid, {})
            done_card = x.get("done_card") or reviews.get(cid, {}).get("done_card")
            done = (reviews.get(cid, {}).get("done_commits") if cid in reviews else None) or (commits_of(done_card) if done_card else [])
            if not done and fix:
                done = [fix[0] + "~1"]
                done_note = "the branch just before the first fix commit, which the person or the audit judged"
            else:
                done_note = f"the commits of card {done_card}, called done" if done_card else ""
            case = {"case": cid, "title": e["title"], "sub_pattern": sub, "sources": e["sources"], "done_card": done_card,
                    "done_commits": done, "done_is": done_note, "fix_commits": fix}
            if sub == "closed without the rules" and e["sources"] == ["violation data"]:
                case.update(status="kept back", reason="no fix commit: the violations were never removed or accepted; becomes a case once a card fixes them",
                            check="validate the card's files with its practices' rules: the count of each rule it added is 0", grader="code")
                n_kept += 1
            elif sub == "hand edits where the node tools have a gap" and set(e["sources"]) <= {s for s in e["sources"] if s.startswith("commit ")}:
                case.update(status="kept back", reason="the hand edit was the only way: the fix is a node tool for that edit, not yet made",
                            check="the node tool for this edit exists and the same edit made through it writes the same lines", grader="code")
                n_kept += 1
            elif not fix:
                case.update(status="kept back", reason="no fix commit found yet", check="", grader="")
                n_kept += 1
            else:
                named = fix_check(bodies, fix)
                checks = {
                    "object model beside the pattern": "validate with the cdd_architecture overlay chosen on the ticket (one-class-per-object, adapter-is-generated, state-lives-behind-the-tool, annotate-what-typescript-reads) over the files the fix touched: violations on done, none on fix",
                    "built per practice, not once in the common code": "the same edit through graph.batch on a node of every practice (Stories, DDD, Clean Engineering, UX, BDD) gives the outcome the card names: fails for some practice on done, passes for all on fix",
                    "hand edits instead of node tools": "the change log holds a node tool edit for each structural change the fix's commits made (no structural change outside the node tools): fails on done, passes on fix",
                    "check too thin to find what the rules ask": "the example the review asked for fails on done and passes on fix",
                    "TDD overlay skipped": "scripts/test.ps1 -Path <the touched unit specs> keeps every example under the 100 ms budget and the real crossing in a heavy spec: fails on done, passes on fix",
                    "rule broken: join by name": "the fix's spec, with two nodes of one name or a renamed node: fails on done, passes on fix",
                    "rule broken: old API kept": "a search of the code for the deleted names finds none, and the heavy specs that called them import: fails on done, passes on fix",
                    "guidance changed in the wrong home": "the person reads the changed guidance against the overlay and rule homes",
                    "Performance overlay skipped": "the overlay's budget tests exist for every edit combination the overlay lists: fails on done, passes on fix",
                    "closed without the rules": "validate the files the fix touched: the rules the done commits broke count 0 on fix",
                }
                check = (named + "; and " if named else "") + checks.get(sub, "the defect the card names fails on done and passes on fix")
                grader = {"guidance changed in the wrong home": "the person", "built per practice, not once in the common code": "code, then an e2e walk on the Knowledge Graph"}.get(
                    sub, "e2e walk" if re.search(r"pane|page|tree|Story UI|board|header", e["title"]) and sub == "object model beside the pattern" and not named else "code")
                case.update(status="held out", check=check, grader=grader)
                n_held += 1
            out.write(json.dumps(case, ensure_ascii=False) + "\n")

    subs = Counter(e["sub_patterns"][0] for e in listed.values())
    every = Counter(s for e in listed.values() for s in e["sub_patterns"])
    print(len(listed), "theme 2 cards;", n_held, "cases held out;", n_kept, "kept back")
    print("first sub-pattern:", subs.most_common())
    print("any sub-pattern:", every.most_common())
    print("resort:", Counter(RESORT.get(t["task"], ("theme 1",))[0] for t in theme1))
    print("days:", Counter(d for e in listed.values() for d in e["days"][-1:]))


main()
