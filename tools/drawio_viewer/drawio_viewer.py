"""Serve any .drawio file into the real draw.io editor, in a browser tab, with Save writing back to disk.

    python tools/drawio_viewer/drawio_viewer.py [root] [port]

Open http://127.0.0.1:8791/ for every .drawio file under root, or
http://127.0.0.1:8791/edit?f=<path> for one file (relative to root, or absolute).

A cell's link to a file, written beside the diagram as the story map writes it (``../story_tests/a_story.test.md`` or
``story-map.md#e-register``), means nothing to the browser inside the viewer, so the viewer sends it to the guidance
page's server, which opens the file in the page at the heading its anchor names. The editor link may name that server
(``opener``), the diagram's project, the chat that opened it and the ticket whose session the page opens; without
them the viewer uses the page's port in panel/apps/guidance_panel/ports.json and its own root.
"""

import html
import json
import re
import sys
import urllib.parse
from typing import NamedTuple
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

EXTENSIONS = (".drawio", ".drawio.xml")
# The folder a project keeps its sessions in: a diagram under a folder holding one is in a project a session works in.
SESSIONS_FOLDER = ".sessions"
SKIPPED_FOLDERS = {".git", ".venv", "node_modules", "__pycache__", ".pycache", ".retired"}
EMBED_URL = "https://embed.diagrams.net/?embed=1&proto=json&spin=1&noExitBtn=1&saveAndExit=0&libraries=1"

INDEX_PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>draw.io files</title>
<style>body{{font-family:sans-serif;margin:16px}}li{{margin:3px 0}}a{{text-decoration:none}}</style>
</head><body><h3>draw.io files under {root}</h3><ul>{items}</ul></body></html>"""

EDITOR_PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>{title}</title>
<style>html,body{{margin:0;height:100%;overflow:hidden}}iframe{{border:0;width:100%;height:100%}}</style>
</head><body><iframe id="drawio" src="{embed}"></iframe>
<script>
const file = {file};
const xml = {xml};
const frame = document.getElementById('drawio');
const send = message => frame.contentWindow.postMessage(JSON.stringify(message), '*');
window.addEventListener('message', async event => {{
  if (event.source !== frame.contentWindow || typeof event.data !== 'string') return;
  const message = JSON.parse(event.data);
  if (message.event === 'init') send({{action: 'load', xml, title: file}});
  if (message.event === 'save') {{
    const response = await fetch('/save', {{method: 'POST', headers: {{'Content-Type': 'application/json'}},
      body: JSON.stringify({{f: file, xml: message.xml}})}});
    send(response.ok
      ? {{action: 'status', message: 'Saved to ' + file, modified: false}}
      : {{action: 'status', message: 'Save failed: ' + await response.text(), modified: true}});
  }}
}});
</script></body></html>"""


# The guidance page's route a diagram's link to a file is sent to (DRAWIO_LINK in panel/apps/guidance_panel/shared/files/files-paths.ts).
LINK_ROUTE = "/api/drawio/link"
# A link= attribute of a draw.io cell, its value as the XML file writes it.
LINK_ATTRIBUTE = re.compile(r'(\blink=")([^"]*)(")')
# A link that already names where it goes: a scheme such as https: or data:, or a place in the diagram itself.
WHOLE_LINK = re.compile(r"^([a-zA-Z][a-zA-Z0-9+.-]*:|#)")
# The names the guidance page answers to on this machine, each of which a link the viewer sent can carry.
PAGE_HOSTS = ("127.0.0.1", "localhost")
# Where the guidance page's ports are kept, from this file: tools/drawio_viewer/ -> panel/apps/guidance_panel/ports.json.
PAGE_PORTS = Path(__file__).resolve().parents[2] / "panel" / "apps" / "guidance_panel" / "ports.json"
PAGE_PORT = 5173


def page_origin() -> str:
    """The guidance page's address on this machine, from its ports, else its usual port."""
    try:
        port = json.loads(PAGE_PORTS.read_text(encoding="utf-8"))["app"][0]
    except (OSError, ValueError, KeyError, IndexError):
        port = PAGE_PORT
    return f"http://127.0.0.1:{port}"


class DiagramOpening(NamedTuple):
    """How the viewer was asked to open a diagram: the guidance page its links to files go through, the project whose
    file it is, the chat that opened it, which a broken link is told to, and the ticket whose session the page opens."""

    opener: str
    project: str
    chat: str = ""
    ticket: str = ""


class DiagramLinks:
    """The links to files a diagram's cells carry, sent through the guidance page while the diagram is open in the
    viewer, so a press on one opens its file there (``links_written_back`` restores them on save)."""

    def __init__(self, diagram: str, opening: DiagramOpening) -> None:
        self._diagram = diagram
        self._opening = opening

    def sent_through_page(self, xml: str) -> str:
        """xml with each cell link to a file beside the diagram sent to the guidance page; every other link as it is."""
        return LINK_ATTRIBUTE.sub(self._sent, xml)

    def _sent(self, match: re.Match) -> str:
        link = html.unescape(match.group(2))
        if not link or WHOLE_LINK.match(link):
            return match.group(0)
        opening = self._opening
        query = {"diagram": self._diagram, "project": opening.project, "chat": opening.chat, "ticket": opening.ticket, "link": link}
        sent = f"{opening.opener.rstrip('/')}{LINK_ROUTE}?{urllib.parse.urlencode({key: value for key, value in query.items() if value})}"
        return f"{match.group(1)}{html.escape(sent)}{match.group(3)}"


class DiagramRefused(PermissionError):
    """A diagram the viewer is asked to open or save that lies in no folder a session works in, or inside a .git folder:
    it is neither read nor written, and the refusal names the diagram as the request named it."""

    def __init__(self, name: str, reason: str) -> None:
        super().__init__(f"{name} {reason}")
        self.name = name


def links_written_back(xml: str) -> str:
    """xml with each link the viewer sent to the guidance page written back as the link the diagram held, so the file
    never holds the viewer's addresses."""
    return LINK_ATTRIBUTE.sub(_restored, xml)


def _restored(match: re.Match) -> str:
    url = urllib.parse.urlparse(html.unescape(match.group(2)))
    if url.path != LINK_ROUTE or url.hostname not in PAGE_HOSTS:
        return match.group(0)
    link = urllib.parse.parse_qs(url.query).get("link", [""])[0]
    return f"{match.group(1)}{html.escape(link)}{match.group(3)}" if link else match.group(0)


class DrawioFiles:
    """The folder the viewer serves: it lists the draw.io files under it, finds the file a request names, and labels
    each file by its path from the folder."""

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root).resolve()

    def all(self) -> list[Path]:
        return sorted(
            path for path in self.root.rglob("*")
            if path.name.endswith(EXTENSIONS) and not SKIPPED_FOLDERS.intersection(path.relative_to(self.root).parts)
        )

    def resolve(self, name: str) -> Path:
        path = Path(name)
        path = (path if path.is_absolute() else self.root / path).resolve()
        if not path.name.endswith(EXTENSIONS):
            raise ValueError(f"not a draw.io file: {name}")
        return path

    def label(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix() if path.is_relative_to(self.root) else str(path)

    def read(self, name: str) -> tuple[Path, str]:
        """The diagram name names and its text, empty for a diagram not there yet; refused (*DiagramRefused*) for one
        in no folder a session works in or inside a .git folder, judged where every link on its way leads."""
        path = self._served(name)
        return path, path.read_text(encoding="utf-8") if path.exists() else ""

    def write(self, name: str, xml: str) -> Path:
        """Save xml as the diagram name names, refused as ``read`` refuses it."""
        path = self._served(name)
        path.write_text(xml, encoding="utf-8")
        return path

    def _served(self, name: str) -> Path:
        """The diagram name names, once it lies under the folder the viewer serves or in a project a session works in,
        and in no .git folder: a .git folder holds git's hooks and config, and a page on this machine could otherwise
        ask the viewer for any diagram on the drive."""
        path = self.resolve(name)
        if any(part.lower() == ".git" for part in path.parts):
            raise DiagramRefused(name, "is inside a .git folder")
        if not path.is_relative_to(self.root) and not self._in_session_project(path):
            raise DiagramRefused(name, "is in no folder a session works in")
        return path

    def _in_session_project(self, path: Path) -> bool:
        """Whether path lies in a repository whose top folder holds a .sessions folder: a project a session works in.
        The top is the nearest folder above holding .git, a folder in a clone or a file in a worktree; a .sessions
        folder elsewhere, such as one left in a home folder, makes no folder under it a project."""
        top = next((folder for folder in path.parents if (folder / ".git").exists()), None)
        return top is not None and (top / SESSIONS_FOLDER).is_dir()


class DrawioViewerHandler(BaseHTTPRequestHandler):
    """Answers one request to the viewer: the list of diagrams, the editor on one of them, or a save from the editor.
    ``handler_for`` makes the handler class for one folder and port, since the server makes a handler per request."""

    files: DrawioFiles
    own_origin: str

    def do_GET(self) -> None:
        url = urllib.parse.urlparse(self.path)
        if url.path == "/":
            return self.reply(200, self._index_page())
        if url.path == "/edit":
            return self._open_editor(urllib.parse.parse_qs(url.query))
        self.reply(404, "not found", "text/plain")

    def do_POST(self) -> None:
        if self.path != "/save" or self.headers.get("Origin") != self.own_origin:
            return self.reply(403, "refused", "text/plain")
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        try:
            self.files.write(body["f"], links_written_back(body["xml"]))
        except (ValueError, OSError) as error:
            return self.reply(400, str(error), "text/plain")
        self.reply(200, "saved", "text/plain")

    def reply(self, status: int, text: str, content_type: str = "text/html") -> None:
        data = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args: object) -> None:
        """Print nothing for each request: the viewer's console shows only the line saying where it answers."""

    def _index_page(self) -> str:
        items = "".join(
            f'<li><a href="/edit?f={urllib.parse.quote(self.files.label(path))}">{html.escape(self.files.label(path))}</a></li>'
            for path in self.files.all()
        )
        return INDEX_PAGE.format(root=html.escape(str(self.files.root)), items=items)

    def _open_editor(self, query: dict[str, list[str]]) -> None:
        try:
            path, xml = self.files.read(query.get("f", [""])[0])
        except (ValueError, OSError) as error:
            return self.reply(404, str(error), "text/plain")
        xml = self._links_of(path, query).sent_through_page(xml)
        self.reply(200, EDITOR_PAGE.format(
            title=html.escape(path.name), embed=EMBED_URL,
            file=json.dumps(self.files.label(path)).replace("</", "<\\/"),
            xml=json.dumps(xml).replace("</", "<\\/"),
        ))


    def _links_of(self, path: Path, query: dict[str, list[str]]) -> DiagramLinks:
        """The links of the diagram at path, sent to the Files server the editor link names, for its project, chat and
        ticket; the Files app's usual server and the viewer's root when the link names none."""
        named = {key: values[0] for key, values in query.items() if values}
        opening = DiagramOpening(named.get("opener") or page_origin(), named.get("project") or str(self.files.root), named.get("chat", ""), named.get("ticket", ""))
        return DiagramLinks(str(path), opening)


def handler_for(files: DrawioFiles, port: int) -> type[DrawioViewerHandler]:
    """The handler class for the viewer serving files on port: a save is taken only from the viewer's own page."""
    return type("Handler", (DrawioViewerHandler,), {"files": files, "own_origin": f"http://127.0.0.1:{port}"})


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else "."
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8791
    print(f"draw.io viewer on http://127.0.0.1:{port}/", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), handler_for(DrawioFiles(root), port)).serve_forever()
