"""An index's vectors kept by the FAISS library itself: the vector kind the context index uses outside the unit specs,
which keep theirs as ListedVectors. It loads FAISS's native library, so it runs in the heavy tier."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.context_setup.context_index import FaissVectors
from cdd_guidance.context_setup.spec_support import HashEmbeddings, ListedVectors
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_TEXTS = ["a shopper pays for the cart", "a clerk ships the order", "a buyer returns a book"]


with description("an index's vectors kept by FAISS"):
    with before.all:
        self.folder = SPEC_FOLDERS.temporary()
        self.embeddings = HashEmbeddings().embed_texts(_TEXTS)
        self.query = HashEmbeddings().embed_query(_TEXTS[1])

    with after.all:
        self.folder.cleanup()

    with context("that are saved and read back"):
        with before.all:
            path = Path(self.folder.name) / "index.faiss"
            FaissVectors.from_embeddings(self.embeddings).save(path)
            self.read = FaissVectors.load(path)

        with it("should hold one vector for each embedding"):
            expect(self.read.count).to(equal(len(_TEXTS)))

        with it("should rank the segments as the listed vectors of the unit specs rank them"):
            faiss_order = [position for _distance, position in self.read.nearest(self.query, len(_TEXTS))]
            listed_order = [position for _distance, position in ListedVectors.from_embeddings(self.embeddings).nearest(self.query, len(_TEXTS))]
            expect(faiss_order).to(equal(listed_order))
