"""Mamba spec for which files a practice's read takes: those under the folders its session names for it, told by their
names alone, since one edit of a class member asks it of every file of the project a dozen times."""

import time
from pathlib import Path

from expects import be_below, equal, expect
from mamba import context, description, it

from harness.graph.load_scope import lies_under, those_under

ROOT = Path.cwd() / "project"
SHOP = ROOT / "space" / "shop"


with description("the files a read takes"):
    with context("with folders named for it"):
        with it("should be those in one of the folders or below it, never one beside it whose name begins alike"):
            files = [SHOP / "cart.py", SHOP / "model" / "order.py", ROOT / "space" / "shopping.py", ROOT / "space" / "shop-old" / "cart.py", SHOP]
            expect(those_under(files, [ROOT / "harness", SHOP])).to(equal([SHOP / "cart.py", SHOP / "model" / "order.py", SHOP]))

        with it("should be told the same for one file"):
            expect([lies_under(file, [SHOP]) for file in (SHOP / "cart.py", ROOT / "space" / "shopping.py")]).to(equal([True, False]))

        with it("should be told as two paths compare, whatever the case, the drive or the folder itself"):
            paths = [Path(name) for name in (
                "C:/", "C:/work/harness/graph", "C:/work/harness/graph/edge.py", "C:/work/harness/graph_x/edge.py", "c:/WORK/Harness/Graph/Edge.py",
                "C:/work/harness", "D:/work/harness/graph/edge.py", "C:/work/\u0130stanbul/Stra\u00dfe/a.py", "//server/share/graph/a.py", "/work/harness/graph/a.py", "harness/graph/edge.py",
            )]
            folders = [path for path in paths if path.is_absolute()]
            expect([[path for path in paths if lies_under(path, [folder])] for folder in folders]).to(
                equal([[path for path in paths if folder == path or folder in path.parents] for folder in folders])
            )

        with it("should be told for 5,000 files within 40 ms"):
            files = [ROOT / "space" / "shop" / "model" / "orders" / f"order_{number}.py" for number in range(5000)]
            started = time.perf_counter()
            those_under(files, [ROOT / "harness", ROOT / "tools", ROOT / "cdd_guidance"])
            expect(time.perf_counter() - started).to(be_below(0.04))

    with context("with no folder named for it"):
        with it("should be every file"):
            expect(those_under([SHOP / "cart.py"], [])).to(equal([SHOP / "cart.py"]))
