"""Group the readers' open codes into categories (axial coding) and count them, split by whose words show the failure.

    python category_counts.py   -> reading/categories.md
"""
from __future__ import annotations
import glob, json, re
from collections import Counter, defaultdict
from pathlib import Path
import card_digests

HERE = Path(__file__).parent
# Open codes the readers proposed, grouped under the category whose fix is the same.
GROUPS = {
    "Tool writes wrong content": ["node tool writes wrong content", "node tool or render writes wrong", "node tool writes wrong content silently"],
    "Tests that cannot catch the fault": ["tests that do not test their claim", "behaviour shipped without examples", "tests that do not prove the change",
                                          "spec tests a path production does not take", "spec comments misdescribe the test"],
    "Work treated as fine when it is not": ["Work treated as fine when it is not", "defects found in review of finished work", "specs red on main",
                                            "UI fix shipped unverified", "fix introduces a regression", "shared code left broken", "unfinished change in shared code",
                                            "failure swallowed without a word", "fix shipped without confirming the cause"],
    "What was asked did not reach the work": ["What was asked did not reach the work", "scope read narrower than the person meant", "wrong scope read into the knowledge graph"],
    "Context not carried across practices, fidelities and formats": ["Context not carried", "duplicate mechanism added", "copied code instead of a shared declaration",
                                                                     "UX built on the wrong idea of a screen", "work planned on a superseded design", "analysis ignores recent commits"],
    "Told the person in words they cannot use": ["question put to the person in terms", "report the person cannot use", "report states wrong facts", "invented terms"],
    "Queue and hand-out errors": ["queue state out of step", "queue misreads the person's answer", "hand-off takes a card", "near-miss slow call filed",
                                  "person stops a run, reason not recorded", "Runs stop with the card not done"],
    "Wrong diagnosis or measurement": ["figures a re-count does not reproduce", "card built on a wrong measurement", "defect filed on a wrong diagnosis",
                                       "fix planned before the problem is shown real", "workaround or special case proposed"],
    "Guidance wrong or contradictory": ["guidance rule broken", "guidance left contradicting", "guidance describes a tool wrongly", "Rules reversed", "Brief drift"],
    "Hand edit or missing node tool": ["hand edit instead of node tool", "no node tool for a needed edit"],
    "Tests and runs leave files behind": ["specs leave temporary folders", "test runs leave files", "destructive command removed another agent", "Git and worktree damage", "chat secrets passed"],
}


# Generic failure modes of building software, true of any solution (the person, 2026-12-16): what the solution was
# about (edits, formats, identity, the queue) stays in the evidence, never in a category's name.
GENERIC = {"Slowness and memory": "Too slow or too heavy",
           "Tool refuses or raises": "Errors on valid input",
           "Tool writes wrong content": "Wrong result", "Lost edits and stale content": "Wrong result",
           "Identity breaks on rename or join": "Wrong result", "Formats out of sync": "Wrong result",
           "Wrong violations": "Wrong result", "Queue and hand-out errors": "Wrong result",
           "Install, restart, environment": "Does not run where it is used",
           "Work treated as fine when it is not": "Reported done while broken",
           "Design built, then torn out": "Broke what already worked",
           "Tests that cannot catch the fault": "Tests that cannot catch the fault",
           "Context not carried across practices, fidelities and formats": "Ignored existing context",
           "What was asked did not reach the work": "Not what was asked",
           "Tests and runs leave files behind": "Leaves a mess behind",
           "Told the person in words they cannot use": "Unclear to the person",
           "Hand edit or missing node tool": "Skipped the agreed way of working",
           "Guidance wrong or contradictory": "Followed wrong instructions",
           "Wrong call on what to decide alone": "Asked or decided at the wrong level",
           "Wrong diagnosis or measurement": "Acted on a wrong diagnosis"}


def category_of(symptom: str) -> str:
    plain = symptom.removeprefix("new:").strip()
    for category, codes in GROUPS.items():
        if any(plain.lower().startswith(code.lower()) for code in codes):
            return GENERIC.get(category, category)
    return GENERIC.get(plain, plain)


def person_spoke(runs: list[dict]) -> bool:
    """The person's own act or words are on the card: an interruption, answer or reopen by the person, or a filed
    interruption whose text quotes the person."""
    for run in runs:
        for score in run["scores"]:
            if score["by"] == "person" or (score["name"] == "interruption_filed" and re.search(r"[Tt]he person[^\"]{0,80}\"", score["note"])):
                return True
    return False


DONE_WHILE_BROKEN = "Reported done while broken"
# A card reported done while broken goes under what was actually wrong, read from the defect its reader named: being
# found broken after done is who found it (found_by), not a kind of failure (the person, 2026-12-16).
FOLDED = {"Result wrong or missing": "Wrong result", "Change not carried to every place that holds it": "Wrong result",
          "Whole read where a part would do": "Too slow or too heavy", "Resources grow without limit": "Too slow or too heavy",
          "Long work held under a shared lock": "Too slow or too heavy", "One bad part fails the whole": "Errors on valid input"}
RAISES = re.compile(r"Error|raise|crash|Exception|refus|NotFound", re.I)


def categories_of(tag: dict, defects: list[str]) -> set[str]:
    """The tag's categories, with reported done while broken folded into what was actually wrong."""
    symptoms = tag.get("symptom") or []
    named = {category_of(symptom) for symptom in (symptoms if isinstance(symptoms, list) else [symptoms]) if symptom}
    if DONE_WHILE_BROKEN not in named:
        return named
    named.discard(DONE_WHILE_BROKEN)
    if named:
        return named
    raises = bool(RAISES.search(str(tag.get("evidence", ""))))
    folded = {("Errors on valid input" if raises else "Wrong result") if defect == "Edge or error case broken" else FOLDED.get(defect, "Wrong result") for defect in defects}
    return folded or {"Errors on valid input" if raises else "Wrong result"}


# Who found the fault, read from the evidence's own words; the order says which wins when several appear.
FOUND_BY = [("the person", re.compile(r"\b(the )?person\b|you asked|Person:", re.I)),
            ("a reviewer", re.compile(r"\b(judge|review|reviewer|recheck|sent back)\b", re.I)),
            ("a later card", re.compile(r"later card|caused it|bisected", re.I)),
            ("red specs", re.compile(r"expected:|\bspecs?\b.*\b(red|fail)|AssertionError|over (its )?budget", re.I)),
            ("the slow-call watch", re.compile(r"\d+(\.\d+)? ?s\b|still_running|took .*seconds|timed out", re.I)),
            ("the robot itself", re.compile(r"robot", re.I))]


def found_by(tag: dict, spoke: bool) -> str:
    if spoke:
        return "the person"
    text = str(tag.get("evidence", ""))
    return next((name for name, pattern in FOUND_BY if pattern.search(text)), "in use")


def main() -> None:
    tags = [json.loads(line) for file in sorted(glob.glob(str(HERE / "reading/tags-0*.jsonl"))) for line in open(file, encoding="utf-8") if line.strip()]
    runs = card_digests.runs_by_card("2026-12-11")
    counts: dict[str, Counter] = defaultdict(Counter)
    examples: dict[str, list[str]] = defaultdict(list)
    defects = {row["card"]: row["defect"] for row in map(json.loads, open(HERE / "reading/causes-counted.jsonl", encoding="utf-8"))}
    finders = Counter()
    for tag in tags:
        spoken = person_spoke(runs.get(tag["card"], []))
        voice = "person" if spoken else "robot or lead"
        if tag.get("failure"):
            finders[found_by(tag, spoken)] += 1
        for category in categories_of(tag, defects.get(tag["card"], [])):
            counts[category][voice] += 1
            if len(examples[category]) < 3 and tag.get("confidence") == "high":
                examples[category].append(f"{tag['card']}: {tag['evidence']}")
    failures = sum(1 for tag in tags if tag.get("failure"))
    spoke = sum(1 for tag in tags if person_spoke(runs.get(tag["card"], [])))
    lines = [f"# Categories from {len(tags)} cards read since 2026-12-11", "",
             f"{failures} show a failure. The person's own words or act are on {spoke} of the cards.", "",
             "| Category | Cards | With the person's words | Kept (3 or more) | High-confidence examples |", "|---|---|---|---|---|"]
    for category, voices in sorted(counts.items(), key=lambda item: -sum(item[1].values())):
        total = sum(voices.values())
        lines.append(f"| {category} | {total} | {voices['person']} | {'yes' if total >= 3 else 'no'} | {'; '.join(examples[category])[:400]} |")
    lines += ["", "## Who found the fault", "", "Read from the evidence's words (the person's words on the card come first); a guess where the evidence is thin.", "",
              "| Found by | Cards |", "|---|---|"] + [f"| {name} | {n} |" for name, n in finders.most_common()]
    (HERE / "reading/categories.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:4]))
    for category, voices in sorted(counts.items(), key=lambda item: -sum(item[1].values())):
        print(sum(voices.values()), voices["person"], category)


if __name__ == "__main__":
    main()
