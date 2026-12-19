"""ShownMaps - the story map the Story UI's poll answers: never one made before an edit the graph holds now, even while
another edit holds the graph's turn (the person, 2026-12-16: "I deleted Start Session; it reloaded and Start Session is
still there"). The clock and the graph's turn and reads are faked here; shown_maps_heavy_spec polls a real graph while
other threads hold them."""

import json
import shutil
import threading
from contextlib import contextmanager

from expects import be_a, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import ToolCall
from harness.graph.open_nodes import page_of_file
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from cdd_guidance.practices.stories.model.shown_maps import TRIED_ALONE, WAITED_AT_MOST_SECONDS, ShownMaps, StoryMapCatchingUp
from cdd_guidance.practices.stories.model.story_map import Epic, SessionHasNoStoryMap, StoryMap
from space.session.spec_support.throwaway_project import ThrowawayProject

_MAP_FILE = ".context/story-map.md"
# How long a read of a held map may take before it is taken to have waited for the graph's reads.
_ANSWERED_WITHIN_SECONDS = 1.0
# Start Session is an empty epic heading, as on this repository's own story map.
_STORY_MAP = (
    "# (E) Sell Books\n"
    "\n"
    "## (E) Take Orders\n"
    "\n"
    "### (S) Customer --> Gift Order\n"
    "\n"
    "# (E) Start Session\n"
    "# (E) Work In Session\n"
    "\n"
    "## (E) Select Repo\n"
    "\n"
    "### (S) Person --> Choose Repos Folder\n"
)


@contextmanager
def _reads_held_elsewhere(reads):
    """The graph's reads held by another thread, as an edit or a whole read holds them, while inside."""
    held, let_go = threading.Event(), threading.Event()

    def hold() -> None:
        with reads:
            held.set()
            let_go.wait()

    holder = threading.Thread(target=hold, daemon=True)
    holder.start()
    held.wait()
    try:
        yield
    finally:
        let_go.set()
        holder.join()


class _Project:
    """A throwaway project whose open session holds the story map."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / "orders"
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": "orders"}), encoding="utf-8")
        (self.root / _MAP_FILE).parent.mkdir(parents=True)
        (self.root / _MAP_FILE).write_text(_STORY_MAP, encoding="utf-8")
        self.call = ToolCall({}, self.root)

    def polled(self) -> list[str]:
        """The epics the Story UI's poll answers now."""
        return [epic.name for epic in StoryMap.open_in_session(call=self.call).epics]

    def removed(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


class _Clock:
    """A clock that moves only when the poll waits, by as long as it waits; each wait first runs what the spec has
    the other calls do meanwhile."""

    def __init__(self) -> None:
        self.at = 0.0
        self.meanwhile = lambda: None

    def now(self) -> float:
        return self.at

    def sleep(self, seconds: float) -> None:
        self.meanwhile()
        self.at += seconds


class _Lock:
    """The graph's turn or its reads, held by another call while held_elsewhere, and noting whether the poll holds it.
    A wait in line for it of timeout seconds takes as long on clock, and gets it when given_in_line, as a steady stream of
    edits, each holding it a moment, lets a call waiting in line in between them."""

    def __init__(self, clock: "_Clock") -> None:
        self._clock = clock
        self.held_elsewhere = False
        self.given_in_line = False
        # A read in the background, as the read of every file (EveryFileRead), holds the lock for minutes and lets it go
        # only while a call is named as waiting for it (GraphReads.give_way).
        self.gives_way_to_waiters = False
        self.waiting_now = 0
        self.held_here = 0
        self.tried_alone = 0
        self.waited_in_line = 0

    @contextmanager
    def waiting_in_line(self):
        self.waiting_now += 1
        try:
            yield
        finally:
            self.waiting_now -= 1

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        if not self.held_elsewhere or (self.gives_way_to_waiters and self.waiting_now):
            self.held_here += 1
            return True
        if not blocking:
            self.tried_alone += 1
            return False
        if timeout < 0:
            raise AssertionError("the poll waited on a lock another call holds, with no end to the wait")
        self.waited_in_line += 1
        if self.given_in_line:
            self.held_here += 1
            return True
        self._clock.at += timeout
        return False

    def take_if_free(self) -> bool:
        return self.acquire(blocking=False)

    def take_within(self, seconds: float) -> bool:
        return self.acquire(timeout=seconds)

    def release(self) -> None:
        self.held_here -= 1

    @property
    def is_held_elsewhere(self) -> bool:
        return self.held_elsewhere


class _Graph:
    """A session whose graph holds nodes at revision, with a turn and reads other calls hold or let go."""

    def __init__(self, clock: "_Clock") -> None:
        self.revision = 1
        # The change log's last position: an edit appends to it before the nodes it changes are counted.
        self.position = 0
        self.turn = _Lock(clock)
        self.reads = _Lock(clock)

    @property
    def session(self):
        graph = self
        holder = type("Holder", (), {})()
        holder.session_graph = graph
        holder.name = "orders"
        holder.graph = type("Graph", (), {})()
        holder.graph.paths = type("Paths", (), {"revision": property(lambda _: graph.revision)})()
        holder.graph.changes = type("Changes", (), {"last_position": property(lambda _: graph.position)})()
        holder.graph.changes.taking_turns = graph.turn
        holder.graph.reads = type("Reads", (), {})()
        holder.graph.reads.changing = graph.reads
        return holder


class _Maps:
    """The maps the poll makes, each one numbered, noting what the poll held as it made it."""

    def __init__(self, graph: _Graph) -> None:
        self._graph = graph
        self.made = 0
        self.held_as_made: list[tuple[int, int]] = []
        self.meanwhile = lambda: None

    def __call__(self) -> str:
        self.made += 1
        self.meanwhile()
        self.held_as_made.append((self._graph.turn.held_here, self._graph.reads.held_here))
        return f"map {self.made}"


def _polled_again(self, changed: bool) -> None:
    """A poll made once, then again after the nodes changed when changed, with the shown map's clock and locks."""
    self.clock = _Clock()
    self.graph = _Graph(self.clock)
    self.shown_maps = ShownMaps(self.clock)
    self.maps = _Maps(self.graph)
    self.first = self.shown_maps.shown_for(self.graph.session, self.maps)
    self.clock.at += 60
    if changed:
        self.graph.revision += 1

with description("the story map the Story UI polls"):
    # Card f346f7bd3d15: on a project with no story map, the poll was refused StoryNodeNotFound, which the Story UI read
    # as a failed read, told the chat of it and read again about six times a minute, showing "Loading the story map"
    # for ever. The refusal now says by its kind that the session has no story map, which the page shows as a state.
    with context("of a session that has no story map where it writes one"):
        with before.all:
            self.project = _Project()
            (self.project.root / _MAP_FILE).unlink()
            try:
                self.refusal = StoryMap.open_in_session(call=self.project.call)
            except LookupError as refused:
                self.refusal = refused

        with after.all:
            self.project.removed()

        with it("should be refused as the session having no story map, not as a failure to read it"):
            expect(self.refusal).to(be_a(SessionHasNoStoryMap))

    with context("shown, then an empty epic removed through its tools"):
        with before.all:
            self.project = _Project()
            self.project.polled()
            Epic.load(_MAP_FILE, "start-session", call=self.project.call).remove()
            self.shown = self.project.polled()

        with after.all:
            self.project.removed()

        with it("should no longer show the epic"):
            expect(self.shown).to(equal(["Sell Books", "Work In Session"]))

        # 2026-12-18, live: a chat's story.rename was told to the Story UI, whose read 0.2 s later was answered the map
        # from before the rename, and the rename showed only at the minute's read, 83 s later. The map says the change
        # log's position it was made at, so a page told of a later edit reads again until a map holds it.
        # 2026-12-18, live: the map and its nodes were sent with practice '', so the Story UI could not match the
        # practice an edit the change log names against its own map's.
        with it("should say the Stories practice for the map and each node on it"):
            shown = StoryMap.open_in_session(call=self.project.call)
            expect({shown.practice_key, *(epic.practice_key for epic in shown.epics)}).to(equal({"stories"}))

        with it("should say no practice for a map read any other way, which no practice's fidelity writes"):
            expect(StoryMap().practice_key).to(equal(""))

        with it("should say the change log's position it was made at, past the removal"):
            expect(StoryMap.open_in_session(call=self.project.call).position).to(equal(self.project.call.session.graph.changes.last_position))

        # Card d0f0765cf550: with the Story UI's read every minute gone, a hand edit of the map's file showed only once
        # something read the whole map again, since the page could say no version of the file for the graph's
        # following to compare.
        with it("should say the version of its file's content, as the session reads the file"):
            expect(StoryMap.open_in_session(call=self.project.call).file_version).to(equal(self.project.call.session.read_file(_MAP_FILE).version))

        with it("should say no version for a map read any other way, which has no file"):
            expect(StoryMap().file_version).to(equal(""))

    # Card 17d7688e8ff0, step 19: the Story UI keeps its cards open on one page and its lanes folded on another, since an
    # epic is both a card and a lane; the map's read carries what each page keeps, so opening the page makes no call more.
    with context("asked with the pages the Story UI keeps its open cards and its folded lanes on"):
        with before.all:
            self.project = _Project()
            work_in_session = StoryMap.open_in_session(call=self.project.call).epics[-1]
            self.node_id = work_in_session.node_id
            self.project.call.session.graph_nodes_shown("story-ui", [self.node_id], [])
            self.project.call.session.graph_nodes_shown("story-ui-lanes", [], [self.node_id], [], ["unassigned"])
            self.shown = StoryMap.open_in_session(pages=["story-ui", "story-ui-lanes"], call=self.project.call)
            self.without = StoryMap.open_in_session(call=self.project.call)
            by_file = StoryMap.load(_MAP_FILE, call=self.project.call)
            self.by_file_before = by_file.show(pages=["story-ui", "story-ui-lanes"], call=self.project.call)
            self.project.call.session.graph_nodes_shown(self.by_file_before.pages_open_nodes[1].page, [], [self.node_id])
            self.by_file = by_file.show(pages=["story-ui", "story-ui-lanes"], call=self.project.call)

        with after.all:
            self.project.removed()

        with it("should answer the card the Story UI keeps open, by the id the graph holds it at"):
            expect([(held.page, held.open_node_ids) for held in self.shown.pages_open_nodes]).to(equal([("story-ui", [self.node_id]), ("story-ui-lanes", [])]))

        with it("should answer the lane it keeps folded as closed, on the lanes' own page"):
            expect([(held.page, held.closed_node_ids) for held in self.shown.pages_open_nodes]).to(equal([("story-ui", []), ("story-ui-lanes", [self.node_id])]))

        # Card cb64efdd777e, the judge's fold fault 1: the Unassigned band is no node, so its fold is kept as an entry.
        with it("should answer the band of stories no increment delivers kept folded, as an entry of the lanes' page that is no node"):
            expect([held.closed_entries for held in self.shown.pages_open_nodes]).to(equal([[], ["unassigned"]]))

        with it("should answer a map read by its file on pages of its own, named for its file"):
            expect([held.page for held in self.by_file_before.pages_open_nodes]).to(equal([page_of_file("story-ui", _MAP_FILE, self.project.root), page_of_file("story-ui-lanes", _MAP_FILE, self.project.root)]))

        with it("should keep the lanes folded on a map read by its file apart from the session's map, which holds none of them"):
            expect([[held.closed_node_ids for held in self.by_file_before.pages_open_nodes], [held.closed_node_ids for held in self.by_file.pages_open_nodes]]).to(equal([[[], []], [[], [self.node_id]]]))

        with it("should answer no page's nodes to a read that names no page, though it is the same map"):
            expect([self.without.pages_open_nodes, [epic.name for epic in self.without.epics] == [epic.name for epic in self.shown.epics]]).to(equal([[], True]))

        # The second judging of card 17d7688e8ff0, fault 1: the pages' nodes were found in the graph while holding its
        # reads, so the Story UI's read waited for any edit or whole read, which held it 4 minutes once.
        with it("should answer the pages' nodes at once while another call holds the graph's reads"):
            with _reads_held_elsewhere(self.project.call.session.graph.reads.changing):
                answered: list = []
                reader = threading.Thread(target=lambda: answered.append(StoryMap.open_in_session(pages=["story-ui"], call=self.project.call)), daemon=True)
                reader.start()
                reader.join(_ANSWERED_WITHIN_SECONDS)
            reader.join()
            expect([held.open_node_ids for held in answered[0].pages_open_nodes] if not reader.is_alive() and answered else "waited").to(equal([[self.node_id]]))

    with context("polled again after the nodes changed, while another call reads files into the graph for a moment"):
        with before.all:
            _polled_again(self, changed=True)
            self.graph.reads.held_elsewhere = True
            self.turn_held_while_waiting = []

            def meanwhile() -> None:
                self.turn_held_while_waiting.append(self.graph.turn.held_here)
                if self.clock.at >= 1:
                    self.graph.reads.held_elsewhere = False

            self.clock.meanwhile = meanwhile
            self.shown = self.shown_maps.shown_for(self.graph.session, self.maps)

        with it("should show the map made once the reads are let go"):
            expect(self.shown).to(equal("map 2"))

        with it("should hold no turn while it waits, so edits are not held up behind it"):
            expect(set(self.turn_held_while_waiting)).to(equal({0}))

        with it("should make the map holding the turn and the reads"):
            expect(self.maps.held_as_made[-1]).to(equal((1, 1)))

        with it("should let go of both once it is made"):
            expect((self.graph.turn.held_here, self.graph.reads.held_here)).to(equal((0, 0)))

    with context("polled again after the nodes changed, while another edit holds the turn past the longest wait"):
        with before.all:
            _polled_again(self, changed=True)
            self.graph.turn.held_elsewhere = True
            try:
                self.shown_maps.shown_for(self.graph.session, self.maps)
                self.answer = None
            except StoryMapCatchingUp as caught:
                self.answer = caught

        with it("should answer that the map is catching up, never the map shown before the change"):
            expect(self.answer).to(be_a(StoryMapCatchingUp))

        with it("should have waited the longest wait and no longer"):
            expect(round(self.clock.at - 60, 6)).to(equal(WAITED_AT_MOST_SECONDS))

        with it("should make no map"):
            expect(self.maps.made).to(equal(1))

    with context("polled again after the nodes changed, while another call reads files into the graph past the longest wait"):
        with before.all:
            _polled_again(self, changed=True)
            self.graph.reads.held_elsewhere = True

        with it("should answer that the map is catching up"):
            expect(lambda: self.shown_maps.shown_for(self.graph.session, self.maps)).to(raise_error(StoryMapCatchingUp))

    # 2026-12-18 from 06:50: the read of every file (EveryFileRead) held the graph's reads for minutes, letting them go
    # only to a call named as waiting for them (GraphReads.give_way); the poll, which only tried, never was, so every
    # poll of graph-fixes and main was refused after 30 s and the Story UI showed no map (card 9b39e3b56078).
    with context("polled again after the nodes changed, while a read of every file in the background holds the reads for minutes"):
        with before.all:
            _polled_again(self, changed=True)
            self.graph.reads.held_elsewhere = True
            self.graph.reads.gives_way_to_waiters = True
            self.shown = self.shown_maps.shown_for(self.graph.session, self.maps)

        with it("should show the map made once the read gave way to it"):
            expect(self.shown).to(equal("map 2"))

        with it("should no longer be named as waiting for the reads once it is answered"):
            expect(self.graph.reads.waiting_now).to(equal(0))

    with context("polled again with nothing changed while another edit holds the turn"):
        with before.all:
            _polled_again(self, changed=False)
            self.graph.turn.held_elsewhere = True
            self.shown = self.shown_maps.shown_for(self.graph.session, self.maps)

        with it("should show the same map"):
            expect(self.shown).to(equal(self.first))

        with it("should answer at once, without waiting for that edit"):
            expect(self.clock.at).to(equal(60))

    # 2026-12-18, live: the change log told a chat's rename while the rename still held the graph's turn and its nodes
    # counted no change yet; the map shown before it was answered within the time a map is held, saying nothing of being
    # older than the edit the page was told of, so the rename showed only at the minute's read, 83 s later.
    with context("polled again within the time a map is held, after an edit the change log tells though the nodes counted no change"):
        with before.all:
            _polled_again(self, changed=False)
            self.graph.position += 1
            self.shown = self.shown_maps.shown_for(self.graph.session, self.maps)

        with it("should make the map again, holding the edit"):
            expect(self.shown).to(equal("map 2"))

    with context("polled again after an edit the change log tells, while that edit still holds the turn"):
        with before.all:
            _polled_again(self, changed=False)
            self.graph.position += 1
            self.graph.turn.held_elsewhere = True
            self.shown = self.shown_maps.shown_for(self.graph.session, self.maps)
            self.graph.turn.held_elsewhere = False
            self.again = self.shown_maps.shown_for(self.graph.session, self.maps)

        with it("should answer the map shown at once, which says the older position it was made at"):
            expect((self.shown, self.clock.at)).to(equal((self.first, 60)))

        with it("should make the map again once the edit let the turn go"):
            expect(self.again).to(equal("map 2"))

    # From the review of card 15cabd7b3499: the map is stamped with the nodes it was made from, so an edit that lands
    # while it is made is seen by the next poll, never hidden behind a map that looks current.
    with context("polled again after the nodes changed, an edit landing while the map is made"):
        with before.all:
            _polled_again(self, changed=True)

            def edited() -> None:
                self.graph.revision += 1

            self.maps.meanwhile = edited
            self.shown_maps.shown_for(self.graph.session, self.maps)
            self.maps.meanwhile = lambda: None
            self.shown = self.shown_maps.shown_for(self.graph.session, self.maps)

        with it("should make the map again at the next poll"):
            expect(self.shown).to(equal("map 3"))

    # A steady stream of edits, each holding the turn a moment, leaves it free for no try alone; the poll waits briefly in
    # line for it after a few tries, so it gets the map instead of catching up for the whole longest wait.
    with context("polled again after the nodes changed, under a steady stream of edits"):
        with before.all:
            _polled_again(self, changed=True)
            self.graph.turn.held_elsewhere = True
            self.graph.turn.given_in_line = True
            self.shown = self.shown_maps.shown_for(self.graph.session, self.maps)

        with it("should show the map made once it got its place in line"):
            expect(self.shown).to(equal("map 2"))

        with it("should try alone a few times first, so the edits are not held up while the graph is mostly free"):
            expect((self.graph.turn.tried_alone, self.graph.turn.waited_in_line)).to(equal((TRIED_ALONE, 1)))

