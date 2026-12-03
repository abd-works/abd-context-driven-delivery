"""RenderOrder and WorkerRender: a render to a diagram, drawn in a worker process for a call the cdd server answers for
a chat.

Every chat shares the cdd server's one interpreter. Laying out a class diagram routes each arrow across a grid of the
page, and for a large model that is minutes of CPU-bound Python: run in the server, it holds the interpreter while every
other chat's calls time out. So for a chat's call the server reads the files to render, which is quick, and writes what
to draw as a *RenderOrder*: the text it read and, for a format that draws links, the model the session's knowledge graph
holds of the files, each part carrying its links, as its practice hands it over (``PracticeFormats.drawn_order``). A worker process makes the same
fidelity, reads that model back, draws the diagram, and writes what it drew back, which the server then saves beside
the source as it saves any render. The worker never opens or builds a graph.
"""

from __future__ import annotations

import json
import tempfile
from dataclasses import replace
from pathlib import Path
from typing import TypedDict

from harness.agent_tools.worker_process import WorkerProcess
from harness.guidance.guidance import FidelityGuidance
from harness.guidance.practice_formats import Rendered, RenderRequest
from harness.markdown.format import Format

# The module a worker process runs, which draws one order.
WORKER_MODULE = "cdd_guidance.actions.render.render_worker"
class RenderFailed(RuntimeError):
    """The worker process drawing a render exited with an error. The message says what failed in one line, the last
    line the worker wrote, which is the error it raised; ``errors`` holds everything it wrote."""

    def __init__(self, exit_code: int, errors: str) -> None:
        written = [line.strip() for line in errors.splitlines() if line.strip()]
        super().__init__(f"the render's worker process exited with {exit_code}: {written[-1] if written else 'it wrote no error'}")
        self.exit_code = exit_code
        self.errors = errors


class RenderOrderDocument(TypedDict):
    """A render order as the server writes it for the worker: the fidelity to render at, by its slug, and the module
    that registers its practice; the format to write; the text to convert and the format it is in; the target file as
    it is now; the folder the files it links to are in; the model the knowledge graph holds of the files, in the
    practice's JSON format, empty when the render draws none; and the model it holds of the target file, empty when the
    render keeps the target by none."""

    fidelity: str
    module: str
    format: str
    content: str
    source: str
    previous: str
    folder: str
    drawn: str
    held: str


class RenderOrder:
    """One render as a worker process draws it, read from the document the server writes for it."""

    def __init__(self, document: RenderOrderDocument) -> None:
        self._document = document

    @classmethod
    def from_request(cls, request: RenderRequest) -> RenderOrder:
        """request, whose content is the text read from its files, as a worker draws it at the fidelity request works
        at."""
        fidelity = request.fidelity
        formats = fidelity.practice_guidance.formats
        return cls({
            "fidelity": fidelity.slug,
            "module": type(fidelity.practice_guidance).__module__,
            "format": request.format,
            "content": str(request.content),
            "source": request.source,
            "previous": request.previous,
            "folder": request.folder,
            "drawn": formats.drawn_order(request.drawn) if request.drawn is not None else "",
            "held": formats.drawn_order(request.held) if request.held is not None else "",
        })

    @classmethod
    def from_text(cls, text: str) -> RenderOrder:
        return cls(json.loads(text))

    @property
    def fidelity(self) -> str:
        """The slug of the fidelity the render works at, such as ``clean-engineering-model``."""
        return self._document["fidelity"]

    @property
    def module(self) -> str:
        """The module whose import registers the fidelity's practice with the practice catalogue."""
        return self._document["module"]

    def request_at(self, fidelity: FidelityGuidance) -> RenderRequest:
        """The render the order asks for, at fidelity, the fidelity the worker made from the order's slug, drawing the
        model the order hands over when it hands one, and keeping the target by the model it hands of the target."""
        document = self._document
        formats = fidelity.practice_guidance.formats
        request = RenderRequest(Format(document["format"]), document["content"], Format(document["source"]), document["previous"], document["folder"], fidelity)
        if document["held"]:
            request = replace(request, held=formats.drawn_from_order(document["held"], request))
        if not document["drawn"]:
            return request
        return replace(request, drawn=formats.drawn_from_order(document["drawn"], request))

    @property
    def text(self) -> str:
        return json.dumps(self._document, separators=(",", ":"))


class WorkerRender:
    """One render drawn by a worker process: the server writes the order, the worker draws it at the same fidelity and
    writes what it drew to an answer file, and the server reads that back as the render's result."""

    def __init__(self, request: RenderRequest) -> None:
        self._request = request

    @property
    def takes_it(self) -> bool:
        """Whether a worker draws the request: a diagram, whose class layout can take minutes, converted from text the
        server read. Content read some other way, such as Stories' story tests merged onto their maps, stays in the
        server."""
        return self._request.format.group == "diagram" and isinstance(self._request.content, str)

    def render(self) -> Rendered:
        """What the request renders to, drawn by a worker process; ``RenderFailed`` when the worker exits with an
        error."""
        with tempfile.TemporaryDirectory(prefix="cdd-render-") as folder:
            order_file, answer_file, errors_file = (Path(folder) / name for name in ("order.json", "answer.json", "errors.txt"))
            order_file.write_text(RenderOrder.from_request(self._request).text, encoding="utf-8")
            with open(errors_file, "w", encoding="utf-8") as errors:
                exit_code = WorkerProcess(WORKER_MODULE).run([str(order_file), str(answer_file)], errors)
            if exit_code != 0:
                raise RenderFailed(exit_code, errors_file.read_text(encoding="utf-8", errors="replace"))
            return Rendered.from_data(json.loads(answer_file.read_text(encoding="utf-8")))
