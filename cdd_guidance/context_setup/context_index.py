"""ContextIndex — embed segments into a FAISS index and answer questions with citations."""
from __future__ import annotations

import dataclasses
import sys
import json
from pathlib import Path
from functools import cached_property
from typing import TYPE_CHECKING, Any, Callable, Protocol

from harness.agent_tools import agent_instructions, agent_toolset, tools
from harness.agent_tools.agent_tools import agent_tool
from harness.agent_tools.tool_call import ToolCall
from harness.installation.files import skill
from harness.markdown.front_matter import FrontMatter
from harness.mcp.mcp_annotations import mcp
from harness.installation.data_class import data_fields

if TYPE_CHECKING:
    import faiss

    from space.session.session import Session

# ── Index entries and results ────────────────────────────────────────────────

@data_fields
@dataclasses.dataclass
class IndexedSegment:
    """One segment file a SegmentIndex holds: where it is, its section label (the file's stem), and the view its front
    matter names (story | domain | architecture | ux | general)."""

    path: str
    section: str
    view: str

    @classmethod
    def of_file(cls, path: Path, text: str) -> IndexedSegment:
        """The entry for the segment file at path whose text is text; a file whose front matter names no view is
        ``general``."""
        return cls(path=str(path), section=path.stem, view=FrontMatter(text).fields.get("view") or "general")

    def ranked(self, score: float) -> RankedChunk:
        """This segment as a search answers it, with its relevance score."""
        return RankedChunk(path=self.path, section=self.section, view=self.view, score=score)

@data_fields
@dataclasses.dataclass
class RankedChunk(IndexedSegment):
    """One retrieved segment with its relevance score in [0, 1]; higher is more relevant."""

    score: float

@data_fields
@dataclasses.dataclass
class EmbedResult:
    """Summary of a completed embed() call."""

    index_path: str           # directory containing index.faiss + meta.json
    segment_count: int
    views_covered: list[str]  # sorted list of distinct view tags found in segments

@data_fields
@dataclasses.dataclass
class SearchResult:
    """Ordered list of ranked chunks from a search() call."""

    chunks: list[RankedChunk]

# ── The vectors of an index ──────────────────────────────────────────────────

class SegmentVectors(Protocol):
    """The vectors of an index, one per segment, in segment order: what a search measures a query against."""

    @property
    def count(self) -> int:
        """How many vectors it holds."""

    def nearest(self, query: list[float], top_k: int) -> list[tuple[float, int]]:
        """(distance, position) of the top_k vectors nearest query, nearest first."""

    def save(self, path: Path) -> None:
        """Write the vectors to path."""


class VectorKind(Protocol):
    """How an index keeps its vectors: it makes them from embeddings, and reads back the ones it saved."""

    def from_embeddings(self, embeddings: list[list[float]]) -> SegmentVectors:
        """The vectors of embeddings, one per segment."""

    def load(self, path: Path) -> SegmentVectors:
        """The vectors saved at path."""


class FaissVectors:
    """The vectors kept in a FAISS flat index, which measures a query against every vector by L2 distance. FAISS and
    numpy are imported on the first index made or read, so the cdd server starts without them."""

    def __init__(self, index: faiss.Index) -> None:
        self._index = index

    @classmethod
    def from_embeddings(cls, embeddings: list[list[float]]) -> FaissVectors:
        import faiss
        import numpy as np

        matrix = np.array(embeddings, dtype=np.float32)
        index = faiss.IndexFlatL2(matrix.shape[1])
        index.add(matrix)
        return cls(index)

    @classmethod
    def load(cls, path: Path) -> FaissVectors:
        import faiss

        return cls(faiss.read_index(str(path)))

    @property
    def count(self) -> int:
        return self._index.ntotal

    def nearest(self, query: list[float], top_k: int) -> list[tuple[float, int]]:
        import numpy as np

        distances, positions = self._index.search(np.array([query], dtype=np.float32), min(top_k, self.count))
        return [(float(distance), int(position)) for distance, position in zip(distances[0], positions[0]) if position >= 0]

    def save(self, path: Path) -> None:
        import faiss

        faiss.write_index(self._index, str(path))


# ── The index on disk ────────────────────────────────────────────────────────

class SegmentIndex:
    """The searchable index of segment files in one folder: ``index.faiss`` holds one vector per segment and
    ``meta.json`` each segment's entry, in the same order. It is the one reader and writer of those two files, so the
    entry a vector answers is always the one saved beside it."""

    _VECTORS = "index.faiss"
    _ENTRIES = "meta.json"

    def __init__(self, folder: Path, vectors: SegmentVectors, segments: list[IndexedSegment]) -> None:
        self.folder = folder
        self._vectors = vectors
        self.segments = segments

    @classmethod
    def built(cls, folder: Path, segments: list[IndexedSegment], vectors: SegmentVectors) -> SegmentIndex:
        """The index of segments, one vector each, saved into folder."""
        made = cls(folder, vectors, segments)
        made._save()
        return made

    @classmethod
    def opened(cls, folder: Path, kind: VectorKind) -> SegmentIndex:
        """The index embed saved into folder, its vectors kept as kind keeps them."""
        entries = json.loads((folder / cls._ENTRIES).read_text(encoding="utf-8"))
        return cls(folder, kind.load(folder / cls._VECTORS), [IndexedSegment(**entry) for entry in entries])

    @property
    def views(self) -> list[str]:
        """The distinct views its segments cover, sorted."""
        return sorted({segment.view for segment in self.segments})

    def ranked(self, query: list[float], top_k: int) -> list[RankedChunk]:
        """The segments nearest query, at most top_k, most relevant first."""
        return [self.segments[position].ranked(1.0 / (1.0 + distance)) for distance, position in self._vectors.nearest(query, top_k)]

    def _save(self) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        self._vectors.save(self.folder / self._VECTORS)
        entries = [dataclasses.asdict(segment) for segment in self.segments]
        (self.folder / self._ENTRIES).write_text(json.dumps(entries, indent=2), encoding="utf-8")

# ── Embedding provider protocol (injectable for tests) ───────────────────────

class EmbeddingProvider(Protocol):  # id:cl-t8lxix
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        ...

    def embed_query(self, text: str) -> list[float]:
        ...

class EmbeddingLibraryNotInstalled(RuntimeError):
    """The live embedding provider's library, openai, is not installed in the Python that embeds, such as the one the
    cdd server runs on, so nothing can be embedded: it names that Python and the command that installs the library."""

    def __init__(self) -> None:
        super().__init__(
            f"Embedding needs the openai library, which is not installed in the Python that runs this ({sys.executable}). "
            f'Install it with: "{sys.executable}" -m pip install "openai>=1.40.0" (or, from a CDD checkout: pip install -e .), '
            "then restart the cdd server."
        )


def _openai_client() -> Any:
    """The live OpenAI client, which reads its key from the environment when it is made; *EmbeddingLibraryNotInstalled*
    when the openai library is not installed."""
    try:
        from openai import OpenAI
    except ModuleNotFoundError as missing:
        raise EmbeddingLibraryNotInstalled() from missing

    return OpenAI()


class OpenAIEmbeddingProvider:
    """The live provider: embeds with OpenAI's text-embedding-3-small through the client its factory makes. The client
    is made on the first embed, so a process that never embeds, such as an install, needs no OpenAI key."""

    _MODEL = "text-embedding-3-small"

    def __init__(self, client_factory: Callable[[], Any] = _openai_client) -> None:
        self._client_factory = client_factory

    @cached_property
    def _client(self) -> Any:
        return self._client_factory()

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        response = self._client.embeddings.create(model=self._MODEL, input=texts)
        return [e.embedding for e in response.data]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]

# The provider an index embeds with when it is given none: the cdd server makes the toolset with no arguments.
LIVE_EMBEDDINGS = OpenAIEmbeddingProvider()

# ── Toolset ───────────────────────────────────────────────────────────────────

@agent_toolset
class ContextIndex:  # id:cl-0a2rho
    """Embed partitioned segments into a FAISS index and answer questions with source citations.

    The cdd server makes one for each call, for the session that call works in, so every path a call names is read from
    that session's project rather than the server's own folder."""

    def __init__(self, embedding_provider: EmbeddingProvider = LIVE_EMBEDDINGS, session: Session | None = None, vector_kind: VectorKind = FaissVectors) -> None:
        self._provider = embedding_provider
        self._session = session
        # How its indexes keep their vectors: FAISS, unless it was made with another kind, as a unit spec makes it.
        self._vector_kind = vector_kind

    def for_call(self, call: ToolCall) -> ContextIndex:
        """A ContextIndex made for call: it reads the paths call names from the project of the session call works in,
        and embeds with this index's provider."""
        return self.in_session(call.session)

    def in_session(self, session: Session | None) -> ContextIndex:
        """A ContextIndex reading the paths it is given from session's project, embedding with this index's provider."""
        return type(self)(self._provider, session, self._vector_kind)

    def _path_named(self, named: str) -> Path:
        """named as a path in this index's session's project; read as given when it works in no session, as an index
        run in process does."""
        return self._session.paths.path_named(named) if self._session is not None else Path(named)

    def _segment_named(self, named: str) -> Path:
        """The segment file named, which the session's files refuse when it is not there: embedding it as empty text
        would index nothing under its name and leave the search silently wrong. Read as given when the index works in no
        session, as one run in process does."""
        return self._session.session_files.existing(named) if self._session is not None else Path(named)

    # ── @tools — deterministic Python ────────────────────────────────────────

    @mcp
    @skill
    @agent_tool
    def embed(self, segments_paths: list[str], out_path: str) -> EmbedResult:
        """Read every markdown file listed in segments_paths, embed each as one segment using the embedding provider,
        and write a FAISS index to out_path/index.faiss with a metadata sidecar at out_path/meta.json.
        segments_paths — the markdown files to index, from the project's root or absolute: the *-segment.md files partition wrote, or a live-app capture's extraction-overview.md. A path that is not there is refused.
        out_path — directory where index.faiss and meta.json are written (created if absent), from the project's root or absolute.
        Returns EmbedResult with index_path, segment_count, and views_covered."""
        out_dir = self._path_named(out_path)
        out_dir.mkdir(parents=True, exist_ok=True)
        files = [self._segment_named(segment_path) for segment_path in segments_paths]
        texts = [file.read_text(encoding="utf-8") for file in files]
        if not texts:
            return EmbedResult(index_path=str(out_dir), segment_count=0, views_covered=[])
        segments = [IndexedSegment.of_file(file, text) for file, text in zip(files, texts)]
        index = SegmentIndex.built(out_dir, segments, self._vector_kind.from_embeddings(self._provider.embed_texts(texts)))
        return EmbedResult(index_path=str(out_dir), segment_count=len(index.segments), views_covered=index.views)

    @mcp
    @skill
    @agent_tool
    def search(self, query: str, index_path: str, top_k: int = 5) -> SearchResult:
        """Embed query and search the FAISS index at index_path.
        query — natural-language question or search phrase.
        index_path — directory containing index.faiss and meta.json written by embed(), from the project's root or absolute.
        top_k — maximum number of chunks to return (default 5).
        Returns SearchResult with chunks ordered from most to least relevant."""
        index = SegmentIndex.opened(self._path_named(index_path), self._vector_kind)
        return SearchResult(chunks=index.ranked(self._provider.embed_query(query), top_k))

    # ── @agent_instructions — AI reads recipe; owns judgment ──────────────────────────────

    @mcp
    @skill
    @agent_instructions
    def ask(self, question: str, index_path: str) -> str:
        """Answer question using the FAISS index at index_path, citing sources."""
        "Answer {{question}} from the index at {{index_path}}."
        """Step 1 — Derive a semantic query:
        Read question and formulate a concise search phrase that captures the core intent.
        No tool fires during this step."""
        """Step 2 — call search(query, index_path) to retrieve the top ranked chunks."""
        tools(self.search)
        """Step 3 — Compose answer:
        Read each chunk's view field to weight results — story chunks for user-facing behaviour,
        domain chunks for logic, architecture chunks for structure, ux chunks for screens.
        Write an answer in plain prose, citing source.path and section for every claim made.
        Do not include information that does not appear in the retrieved chunks."""
        return "Answer composed with citations."
