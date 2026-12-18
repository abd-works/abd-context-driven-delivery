"""Sort the window's failure cards (sent back by review, or raised by the person) into theme 2's sub-patterns by the
words of each card. A card is theme 2 when a sub-pattern matches; the pattern that matched is its one-line reason.

    python classify_cards.py <cards.json> <out.jsonl>
"""
from __future__ import annotations
import json, re, sys

REVIEW = re.compile(r"[Ff]rom the review of card (\w{12})")
PERSON = re.compile(r"[Tt]he person,? (?:\d{4}-\d\d-\d\d)?[^\"“]{0,160}[\"“]([^\"”]{5,400})[\"”]")
FAILURE = re.compile(r"bug-fix|URGENT|LEVEL 1|Level 1|[Ll]evel 2|defect|broken|fails|failed|wrong|refus", re.I)

# Each sub-pattern: (name, what it means, the words that show it). Ordered from most specific.
SUB = [
    ("object model beside the pattern",
     "state, reads or edits kept outside the pattern's domain object, generated client, generated views, base node or shared path",
     r"second (object )?model|parallel (object )?models?|do-not-invent-parallel|(TypeScript|page|view|panel) (keeps|holds|decides)"
     r"|generated (client|view)s?|EditSending|DrawnEdits|base (node )?view|subclass\w* (of )?(generated )?clients?|calling tools by name"
     r"|of (its|their) own for links|a (rename|move) path of its own|the shared way|instead of the shared|never per practice|per practice,? (and|only)"
     r"|[Ff]our pieces of code|one schema reader|COMMON (KG )?(CODE|LOGIC)|common (logic|move code|KG code)|should be common"
     r"|in useState|localStorage|Decisions made in TypeScript|move into Python objects|domain operation and its generated client"
     r"|follow(s|ed)? the (cdd )?architecture|CDD architecture|cdd_architecture|audit 412b68f95be9|pattern overlay|object model, the schema"),
    ("hand edits instead of node tools",
     "scenarios, stories, classes, links or code written by hand instead of through the node tools",
     r"written by hand, not through|not through the node tools|(had to be|were|was) written by hand|instead of by hand|by hand instead"
     r"|node tools (first|1st)|uses? the tools 1st|robots keep ignoring|without (the |a )?node tool|instead of (the |a )?(node tools?|graph\.batch)"
     r"|hand-drew|hand[- ]written (scenario|story|step|class|link|client|adapter|route|save)"),
    ("check too thin to find what the rules ask",
     "a scanner, rule, spec or validate too thin to find what the rules ask",
     r"scanner|the rule (misses|never (finds|sees|flags)|cannot see)|rule .{0,40}(too thin|misses)|check .{0,30}too thin"
     r"|(validate|the check|the rules?) (never|does not|doesn't) (find|flag|see|catch)|made executable|a check keep|checks? (only|nothing but) "
     r"|reads only (the )?(practice's own|files? it)|whole-folder validate reads only"),
    ("closed without the rules",
     "the change closed with rule violations neither fixed nor accepted, or without running the rules and validate",
     r"violations? (it )?(added|left|introduced)|(without|never) (running|ran|run) (the )?(rules|validate)|neither fixed nor accepted"
     r"|new violations|added \d+ (rule )?violations|[Vv]alidate (ALL|every) fix|did you follow|run validate with the"),
    ("TDD overlay skipped",
     "the TDD supplement's order, tiers or speed budgets not followed",
     r"[Ff]low A|wrong tier|over (its|the) (\d+ ?ms )?budget|slow-test|go over the 100 ms|real (git|server|socket|port|process) in (a|the) unit"
     r"|tests? (were )?written after|have no tests of their own|has no spec|no (failing|story) test (first|was)|story test (missing|was never)"
     r"|stub(bed|s)? (before|a boundary)|test what production does|skipping what .{0,40} does"),
    ("Performance overlay skipped",
     "a speed or memory target with no budget test or measured fact, or the overlay not followed",
     r"no budget test|budget test (missing|never)|measured fact (missing|never)|without a budget|Follow the Performance overlay"
     r"|Performance overlay (chat|was|is not)"),
    ("rule broken: join by name",
     "graph identity rule: joined by names, heading text or line text instead of path identities",
     r"(placed|joined|join|matched|matches|matching|finds?) (a \w+ )?by (the )?(first word|name|heading|line text|title|words)(?! first)|never by the name"),
    ("rule broken: old API kept",
     "no-legacy-api rule: an old name, alias, wrapper or second entry point kept",
     r"compat(ibility)? alias|shim|backward[- ]compat|still call the deleted|old (rules-switch )?names (go|left)|grep finds none of the old|leftover names"),
    ("person reminded again",
     "the person had to say the same thing again",
     r"how many times|again and again|I (have )?told you|told you to|keep(s)? (ignoring|doing)|every time I|FULL STOP|for the \w+ time"
     r"|agfain|AGAIN|HAS TO BE FOLLOWED|ALL have to match|insane you didn|despite the best instruction|3 million"),
]
COMPILED = [(n, m, re.compile(p)) for n, m, p in SUB]


def kind_of(card):
    text = card["text"]
    if "412b68f95be9" in text and card["id"] != "412b68f95be9":
        return "found by the architecture audit"
    if REVIEW.search(text):
        return "sent back by review"
    if re.search("the person", text, re.I) and FAILURE.search(text):
        return "raised by the person"
    return None


def main():
    cards = json.load(open(sys.argv[1], encoding="utf-8"))
    out = open(sys.argv[2], "w", encoding="utf-8")
    pool = theme2 = 0
    for c in cards:
        kind = kind_of(c)
        if not kind:
            continue
        pool += 1
        text = c["title"] + ". " + c["text"]
        hits = []
        for name, meaning, rx in COMPILED:
            m = rx.search(text)
            if m:
                s = max(0, m.start() - 90)
                hits.append({"sub_pattern": name, "words": re.sub(r"\s+", " ", text[s:m.end() + 90])})
        person = PERSON.search(c["text"])
        review = REVIEW.search(c["text"])
        rec = {"card": c["id"], "title": c["title"], "kind": kind, "days": [d for d in c["days"] if d >= "2026-12-09"],
               "done_card": review.group(1) if review else None,
               "person_said": person.group(1) if person else None,
               "theme_2": bool(hits), "sub_patterns": [h["sub_pattern"] for h in hits], "reason": hits[0]["words"] if hits else "",
               "matches": hits, "commits": [s for s, _, _ in c["commits"]]}
        theme2 += bool(hits)
        out.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(pool, "failure cards;", theme2, "match a theme 2 sub-pattern")


main()
