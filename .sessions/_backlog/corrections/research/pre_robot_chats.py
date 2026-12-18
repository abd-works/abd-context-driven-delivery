"""The chat as the unit, for the time before robots: each main commit with no card id made before the first robot run is
joined to the chat whose run window [started, ended + 2 min] holds its commit time, when exactly one chat's does; each
such chat gets a short dossier of its runs, its commits and what later commits of other chats did to its nodes.

    python pre_robot_chats.py --deltas graph-deltas.jsonl --sessions <repo>/.sessions --times times.txt
                              --out reading/pre-robot-chat-sample.md --json pre-robot-chats.json
"""
from __future__ import annotations
import argparse, glob, json, os, random
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from card_outcomes import touched
from card_digests import short

WINDOW = timedelta(days=14)


def moment(text: str) -> datetime:
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deltas", default="graph-deltas.jsonl")
    parser.add_argument("--sessions", required=True)
    parser.add_argument("--times", required=True, help="git log --format='%%H %%cI' main, one run of it")
    parser.add_argument("--out", default="reading/pre-robot-chat-sample.md")
    parser.add_argument("--json", default="pre-robot-chats.json")
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    when = {sha: moment(time) for sha, time in (line.split() for line in open(args.times, encoding="utf-8"))}
    runs = [json.loads(line) for file in glob.glob(os.path.join(args.sessions, "**/queue-archive/runs.jsonl"), recursive=True)
            for line in open(file, encoding="utf-8")]
    robots_began = min(moment(run["started"]) for run in runs if run["kind"] == "robot")
    windows = [(moment(run["started"]), moment(run["ended"]) + timedelta(minutes=2), run["chat"]) for run in runs]
    chats_of_card = defaultdict(set)
    for run in runs:
        for card in run["cards"]:
            chats_of_card[card].add(run["chat"])

    commits = []
    for number, line in enumerate(open(args.deltas, encoding="utf-8")):
        delta = json.loads(line)
        if number == 0 or delta["source"] not in when:   # the first record is the whole graph read as a base
            continue
        delta["when"] = when[delta["source"]]
        by_time = {chat for start, end, chat in windows if start <= delta["when"] <= end}
        by_card = set().union(*(chats_of_card[card] for card in delta["cards"])) if delta["cards"] else set()
        delta["chats"] = by_card or by_time
        delta["touched"] = touched(delta["detail"])
        commits.append(delta)
    commits.sort(key=lambda delta: delta["when"])

    pre = [delta for delta in commits if delta["when"] < robots_began and not delta["cards"]]
    coverage = Counter(min(len(delta["chats"]), 2) for delta in pre)
    mine: dict[str, list] = defaultdict(list)
    for delta in pre:
        if len(delta["chats"]) == 1:
            mine[next(iter(delta["chats"]))].append(delta)

    pre_runs = defaultdict(list)
    for run in runs:
        if moment(run["started"]) < robots_began:
            pre_runs[run["chat"]].append(run)

    dossiers = []
    for chat in sorted(set(pre_runs) | set(mine)):
        chat_runs = sorted(pre_runs.get(chat, []), key=lambda run: run["started"])
        chat_commits = mine.get(chat, [])
        added, nodes, violations = set(), set(), Counter()
        for delta in chat_commits:
            added |= set(delta["detail"]["nodes_added"])
            nodes |= delta["touched"]
            violations.update(delta["violations_by_rule"])
        last = chat_commits[-1]["when"] if chat_commits else None
        torn, redone, redone_by = set(), set(), Counter()
        if last:
            for later in commits:
                if later["when"] <= last or later["when"] > last + WINDOW or chat in later["chats"] or later["subject"].startswith(("Merge", "merge")):
                    continue
                torn |= added & set(later["detail"]["nodes_removed"])
                hit = nodes & later["touched"]
                if hit:
                    redone |= hit
                    redone_by[short(later["subject"], 110) + f" ({later['source'][:9]}, {later['when']:%m-%d})"] += len(hit)
        scores = [(score["name"], score.get("value"), short(score.get("note", ""), 400)) for run in chat_runs for score in run["scores"]]
        said = [short(run["digest"].get("person_said"), 400) for run in chat_runs if run.get("digest", {}).get("person_said")]
        dossiers.append({
            "chat": chat, "sessions": sorted({run["session"] for run in chat_runs}),
            "first": (chat_runs[0]["started"][:16] if chat_runs else ""), "last": (chat_runs[-1]["ended"][:16] if chat_runs else ""),
            "runs": len(chat_runs), "stopped": dict(Counter(run["why_stopped"] for run in chat_runs)),
            "working_seconds": sum(run.get("working_seconds", 0) for run in chat_runs),
            "tool_errors": sum(int(run.get("digest", {}).get("tool_errors", 0) or 0) for run in chat_runs),
            "compactions": sum(int(run.get("digest", {}).get("compactions", 0) or 0) for run in chat_runs),
            "cards": sorted({card for run in chat_runs for card in run["cards"]}),
            "scores": scores, "person_said": said,
            "error_samples": [short(sample, 220) for run in chat_runs for sample in (run.get("digest", {}).get("error_samples") or [])][:3],
            "commits": [(delta["source"][:9], f"{delta['when']:%m-%d %H:%M}", short(delta["subject"], 200)) for delta in chat_commits],
            "nodes_added": len(added), "nodes_touched": len(nodes), "torn_out": len(torn), "redone": len(redone),
            "redone_by": redone_by.most_common(4), "violations_net": sum(violations.values()),
            "violations_by_rule": sorted(((rule, n) for rule, n in violations.items() if n), key=lambda kv: -abs(kv[1]))[:6],
            "transcripts": sorted({run.get("transcript", "") for run in chat_runs} - {""}),
            "final_reports": [short(run["digest"].get("final_report", ""), 300) for run in chat_runs if run["digest"].get("final_report")][-3:],
        })
    json.dump({"robots_began": robots_began.isoformat(), "pre_commits": len(pre),
               "one_chat": coverage[1], "several": coverage[2], "none": coverage[0],
               "chats": dossiers}, open(args.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    with_commits = [d for d in dossiers if d["commits"]]
    chosen = list(with_commits)
    random.Random(args.seed).shuffle(chosen)
    chosen = chosen[:args.count]
    out = [f"# Pre-robot chats: dossier sample\n",
           f"Robots began {robots_began:%Y-%m-%d %H:%M} UTC. {len(pre)} main commits changed the graph before then, none with a card id: "
           f"{coverage[1]} joined to one chat, {coverage[2]} to several, {coverage[0]} to none. "
           f"{len(dossiers)} chats ran before robots, {len(with_commits)} of them with a commit joined; all {len(chosen)} are below, "
           f"in a seeded random order (seed {args.seed}).\n"]
    for d in chosen:
        out.append(f"## Chat {d['chat'][:8]} ({', '.join(d['sessions'])}) {d['first']} to {d['last']}")
        out.append(f"{d['runs']} runs, stopped {d['stopped']}, {d['working_seconds']} s working, {d['tool_errors']} tool errors, "
                   f"{d['compactions']} compactions, {len(d['cards'])} cards")
        for name, value, note in d["scores"][:6]:
            out.append(f"- {name} {value}: {note}")
        for said in d["person_said"][:3]:
            out.append(f"- person said: {said}")
        out.append(f"**Graph:** {len(d['commits'])} commits, {d['nodes_added']} nodes added, {d['nodes_touched']} touched, "
                   f"{d['torn_out']} torn out by another chat within 14 days, {d['redone']} redone, violations net {d['violations_net']:+} "
                   f"({', '.join(f'{rule} {n:+}' for rule, n in d['violations_by_rule'])})")
        for sha, at, subject in d["commits"][:8]:
            out.append(f"- {sha} {at} {subject}")
        if len(d["commits"]) > 8:
            out.append(f"- ... {len(d['commits']) - 8} more")
        for subject, count in d["redone_by"]:
            out.append(f"- redone {count} nodes: {subject}")
        out.append("")
    open(args.out, "w", encoding="utf-8").write("\n".join(out))
    print(f"robots began {robots_began}; {len(pre)} pre commits: one {coverage[1]}, several {coverage[2]}, none {coverage[0]}; "
          f"{len(dossiers)} chats, {len(with_commits)} with commits")


if __name__ == "__main__":
    main()
