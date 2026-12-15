"""Answers worked out once each, where answers that need one another are worked out together until none changes.

*MemberAnswers* types a member the code writes no hint for by reading its code, and that code may name another member
read the same way. Two such members can each need the other, as a constructor's field read with a second field the
constructor assigns after it does. A read that asks for a member still being read cannot wait for it, so it is given what
that member last answered. Keeping that first answer would make every answer depend on which member a read asked first:
a refresh, asking them in another order than a whole read, typed a field as nothing and dropped its aggregation (card
2f5349326f11).

So the members that need each other are found as one group, as Tarjan's strongly connected components are: each read
notes the shallowest member still being read that it reached. A read that reached a member below its own is provisional,
kept only until that member's read ends. When the first member of a group ends, the group is read again, each member
given what it answered in the round before, until a round answers what the round before did: a fixed point, the same
whichever member was asked first. Then every answer of the group is kept for good."""

from __future__ import annotations

from typing import Callable


# How many rounds a group is read at most; a group whose answers still change after that keeps those of the last round.
MOST_ROUNDS = 10


class AnswerGroups:
    """Each answer of a set of answers kept by key, worked out once, and those that need each other worked out together.
    ``forget`` drops what reading an answer kept beside it, such as why it has no class, before the answer is read
    again."""

    def __init__(self, forget: Callable[[dict, object], None]) -> None:
        self._forget = forget
        # How deep in the reading each answer being read is, by its frame (the store it is kept in, and its key).
        self._depths: dict[tuple[int, object], int] = {}
        # For each answer being read, deepest last: the shallowest depth its read reached of answers still being read.
        self._reached: list[int] = []
        # The depths of answers a read asked for while they were still being read.
        self._asked_while_read: set[int] = set()
        # What each answer of a group still being read answered in the round before.
        self._last: dict[tuple[int, object], object] = {}
        # The provisional answers of each group being read, by the depth of its first answer, and each one's group.
        self._groups: dict[int, list[tuple[dict, object, tuple[int, object]]]] = {}
        self._provisional: dict[tuple[int, object], int] = {}

    def once(self, kept: dict, key, read: Callable[[], object]) -> object:
        """What kept holds under key, read the first time it is asked for."""
        frame = (id(kept), key)
        depth = self._depths.get(frame)
        if depth is not None:
            self._asked_while_read.add(depth)
            self._reach(depth)
            return self._last.get(frame)
        group = self._provisional.get(frame)
        if group is not None:
            self._reach(group)
            return kept[key]
        if key in kept:
            return kept[key]
        return self._read(kept, key, frame, read)

    def _reach(self, depth: int) -> None:
        self._reached[-1] = min(self._reached[-1], depth)

    def _read(self, kept: dict, key, frame: tuple[int, object], read: Callable[[], object]) -> object:
        depth = len(self._reached)
        self._depths[frame] = depth
        ever: set[tuple[int, object]] = set()
        try:
            for _ in range(MOST_ROUNDS):
                found, reached = self._round(depth, read)
                if reached < depth:
                    return self._provisionally(kept, key, frame, found, depth, reached)
                members = self._groups.pop(depth, [])
                if depth not in self._asked_while_read:
                    kept[key] = found
                    return found
                self._asked_while_read.discard(depth)
                ever |= {member[2] for member in members} | {frame}
                if self._settled(frame, found, members):
                    break
                self._again(kept, key, frame, found, members)
            kept[key] = found
            return found
        finally:
            del self._depths[frame]
            for each in ever:
                self._last.pop(each, None)

    def _round(self, depth: int, read: Callable[[], object]) -> tuple[object, int]:
        """What one read answers, and the shallowest depth it reached of answers still being read."""
        self._reached.append(depth)
        try:
            found = read()
        finally:
            reached = self._reached.pop()
        return found, reached

    def _provisionally(self, kept: dict, key, frame: tuple[int, object], found: object, depth: int, reached: int) -> object:
        """Keep an answer that needed one still being read below it, with the group of the shallowest it reached, and
        move into that group every answer of a group this one began."""
        kept[key] = found
        group = self._groups.setdefault(reached, [])
        group.append((kept, key, frame))
        self._provisional[frame] = reached
        for member in self._groups.pop(depth, []):
            self._provisional[member[2]] = reached
            group.append(member)
        self._asked_while_read.discard(depth)
        self._reach(reached)
        return found

    def _settled(self, frame: tuple[int, object], found: object, members: list) -> bool:
        """Whether the group's first answer and each of its members answered what they did in the round before; if so,
        each member's answer is kept for good."""
        if found != self._last.get(frame) or any(each[0][each[1]] != self._last.get(each[2]) for each in members):
            return False
        for member in members:
            del self._provisional[member[2]]
        return True

    def _again(self, kept: dict, key, frame: tuple[int, object], found: object, members: list) -> None:
        """Note what the group answered this round and drop its answers, so the next round reads each again."""
        self._last[frame] = found
        self._forget(kept, key)
        for member_kept, member_key, member_frame in members:
            self._last[member_frame] = member_kept.pop(member_key)
            del self._provisional[member_frame]
            self._forget(member_kept, member_key)
