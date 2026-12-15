"""The files CDD writes into a project as it works: never a person's work, so a commit leaves them out and closing a
ticket never warns it loses them."""

from expects import be_false, be_true, equal, expect
from mamba import description, it

from space.repo.cdd_written import CDD_WRITTEN


with description("the files CDD writes into a project as it works") as self:
    with it("should hold a session's saved graph"):
        expect(CDD_WRITTEN.holds(".sessions/alpha/graph.json")).to(be_true)

    with it("should hold the lock beside any file of a session"):
        expect(CDD_WRITTEN.holds(".sessions/alpha/session.json.lock")).to(be_true)

    with it("should hold the text a writer staged beside a file of a session"):
        expect(CDD_WRITTEN.holds(".sessions/alpha/session.json.4242.17.tmp")).to(be_true)

    with it("should hold every file of a folder CDD writes whole"):
        expect(CDD_WRITTEN.holds(".sessions/alpha/.context/checked-graphs/stories-story-map-20261101T100000/graph.json")).to(be_true)

    with it("should hold the graph a validation report read"):
        expect(CDD_WRITTEN.holds(".sessions/alpha/validation-reports/stories-story-map-20261101T100000.json")).to(be_true)

    with it("should hold what the whole checks of the project found, kept for the next server"):
        expect(CDD_WRITTEN.holds(".sessions/main/whole-check/found.jsonl")).to(be_true)

    with it("should hold a session's violation history, which every validate writes again"):
        expect(CDD_WRITTEN.holds(".sessions/alpha/violation-history.jsonl")).to(be_true)

    with it("should hold what CDD keeps of each drawing: its stamp, its text as last drawn, and where its cards were"):
        expect([CDD_WRITTEN.holds(f".sessions/main/{kept}") for kept in ("render-stamps.jsonl", "last-drawn/story-map.drawio-0a1b2c3d4e5f.z", "drawn-places/story-map-0a1b2c3d4e5f.json")]).to(equal([True] * 3))

    with it("should hold the lock beside the project's own saved graph"):
        expect(CDD_WRITTEN.holds("cdd_guidance/.context/graph.json.lock")).to(be_true)

    with it("should not hold a validation report the person reads"):
        expect(CDD_WRITTEN.holds(".sessions/alpha/validation-reports/stories-story-map-20261101T100000.md")).to(be_false)

    with it("should not hold a handoff"):
        expect(CDD_WRITTEN.holds(".sessions/alpha/handoff-20261101T100000.md")).to(be_false)

    with it("should not hold a file of the project named as one CDD writes"):
        expect(CDD_WRITTEN.holds("src/logs/graph.json")).to(be_false)

    with it("should hold no file outside the session folders and .context"):
        expect(CDD_WRITTEN.holds("notes.lock")).to(be_false)
