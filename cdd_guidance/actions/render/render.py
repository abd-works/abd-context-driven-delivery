"""Render — convert already-generated content on each listed guidance."""

from __future__ import annotations

from cdd_guidance.actions.render.canvas_comment import STORY_MAP, CanvasComment, CanvasCommentNeedsAnchor, canvas_published_at
from cdd_guidance.actions.render.rendered_canvas import RenderedCanvas
from cdd_guidance.actions.render.rendered_code import RenderedCode, RenderHasNoDeclaredPlace
from cdd_guidance.actions.render.rendered_file import CLAUDE_ARTIFACT, RenderedFile, RenderedSections
from cdd_guidance.actions.render.render_order import WorkerRender
from cdd_guidance.actions.render.render_result import AnsweredContent, RenderResult, SavedCode, SavedFile
from cdd_guidance.actions.render.source_files import SourceFiles
from cdd_guidance.actions.render.stamped_files import StampedFiles
from cdd_guidance.practices.stories.model.row_anchor import RowAnchor
from harness.guidance_actions import GuidanceArg, GuidanceAction, WorkedGuidance
from harness.guidance.declared_outputs import DeclaredOutputs, RenderPlacement
from harness.guidance.guidance import FidelityGuidance, PracticeGuidance
from harness.guidance.practice_formats import Rendered, RenderRequest
from harness.guidance.action_catalogue import CONVERTS, TAKES_FORMATS, on_stage
from harness.graph.drawn_mark import DrawnMark
from harness.graph.drawn_places import DrawnPlaces
from harness.installation.published_links import ArtifactAddress
from itertools import chain
import logging
from pathlib import Path

from harness.agent_tools.agent_tools import agent_instructions, agent_tool, agent_toolset, instructions, noSessionLog, tools
from harness.installation.files import skill
from harness.markdown.format import Format
from harness.mcp.mcp_annotations import long_call, mcp
from harness.design_canvas.versions import CanvasVersion
from harness.whiteboard import Whiteboard

_LOGGER = logging.getLogger(__name__)

# The declarations of guidance that is no fidelity: none.
_DECLARES_NOTHING = DeclaredOutputs({})


class BoardNotKept(LookupError):
    """A comment came from a board no whiteboard file and no design canvas version of the session's project was
    published to, so no practice says how to answer it."""

    def __init__(self, board: str, searched: Path) -> None:
        super().__init__(f"No whiteboard file or design canvas version under {searched} keeps the board {board} as the board it was published to")
        self.board = board
        self.searched = searched


class BoardAddressRefused(ValueError):
    """record_board was given an address that is no board in Claude. The Files app's Open sends a whiteboard's board
    address to the chat as the person's own message, so only a Claude artifact's address, on one line, is kept."""

    def __init__(self, url: str) -> None:
        super().__init__(
            f"{url!r} is not the address of a board in Claude: record https://claude.ai/artifact/<id> or "
            "https://claude.ai/code/artifact/<id>, the address the Artifact tool answered, alone on one line"
        )
        self.url = url

    @classmethod
    def check(cls, url: str) -> str:
        """url, when it is a board's address in Claude; refused otherwise."""
        if not ArtifactAddress(url).is_alone:
            raise cls(url)
        return url


class FormatNotDeclared(ValueError):
    """A render was asked to save a fidelity's work in a format the fidelity declares no file for: with no name of its
    own, the file would take another fidelity's name and be written over its file."""

    def __init__(self, fidelity: str, format: str, declared: list[str]) -> None:
        super().__init__(f"{fidelity} declares no {format} file, so a render at it saves none; it declares {', '.join(declared) or 'no file'}")
        self.fidelity = fidelity
        self.format = format
        self.declared = declared


class RenderOverHandEdit(ValueError):
    """A render was asked to save a drawing, a board or a page that a person changed by hand since a tool last drew it,
    and the call did not say to replace it: drawn over, the words, colours and boxes they changed would be lost (card
    e2a3eca59432). One that carries no mark of a tool's draw at all may be a tool's draw from before tools marked their
    draws, which nothing can tell from a person's save in draw.io, so the refusal says both. One with no stamp, whose
    checkout git did not answer for in time, is not known to be a tool's draw, so the refusal says that (card
    6c0ce42c10d4), and since git is asked again a minute later (``GIT_UNANSWERED_FOR_NS``), how to go on meanwhile
    (card 385fd5a42b01)."""

    def __init__(self, file: Path, carries_a_mark: bool, git_unanswered: bool = False) -> None:
        self.file = file
        self.carries_a_mark = carries_a_mark
        if git_unanswered:
            super().__init__(
                f"{file} has no stamp and git did not answer in time what the checkout holds, so nothing tells whether you "
                "changed it, and the render did not draw over it. Render again in a minute, when git is asked again, or "
                "render with replace=true to draw the model over it"
            )
            return
        if carries_a_mark:
            why = f"{file} was changed by hand since a tool last drew it"
        else:
            why = f"{file} carries no mark of a tool's draw: it was drawn before tools marked their draws, or a person saved it in draw.io"
        super().__init__(
            f"{why}, so the render did not draw over it. Make what was changed there in the model, through the node tools, "
            "then render again with replace=true, which draws the model over it and marks it as a tool's draw: a box or an "
            "arrow moved or added by hand stays; words, colours and boxes taken off are drawn as the model has them"
        )


@agent_toolset
class Render(GuidanceAction):
    """Render already-generated output for the listed guidance."""

    # A render's format is the format it converts into, an argument of its own operation, never the formats the
    # listed fidelities are written in.
    call_parameters = {name: part for name, part in GuidanceAction.call_parameters.items() if name != "format"}

    @on_stage(5, TAKES_FORMATS, CONVERTS)
    @long_call
    @mcp
    @skill
    @agent_tool
    def render(
        self,
        guidance: GuidanceArg,
        format: str,
        paths: list[str] | str,
        content: str = "",
        source: str | None = None,
        replace: bool = False,
    ) -> list[RenderResult | str]:
        """Convert already-generated content into format. Returns one result per guidance. Every render of paths ends in saved files, which its result names. A drawio, claude_artifact, or markdown render is saved beside the first path, under the name the fidelity writes that format to when the path is one of the fidelity's own files or a sketch, else under the path's own name, keeping the layout people gave a drawing already there and everything else only the file held: lines of a markdown document the render does not write stay below it under a heading saying so, and a cell or element only the drawing held stays in it; its result names the saved file as path, and what was kept that way as migrate, each line, cell, or element with what the render added that may have replaced it. A card or bar of a story map or thin slice a person put where the map does not have it, such as a story dragged under another sub-epic, or made wider than what it holds, is drawn where it belongs, and named there too as place_not_kept, with the place it had. A render to python, typescript, or javascript is saved as one file for each piece of the code, at the paths the fidelity declares for that format, such as one file for each aggregate; its result names the files that now hold the render as paths. A code file already there is never replaced: it takes the new shape, a member the source gained arriving empty, and keeps every line it held; a member the model no longer holds stays in the file, marked, and the result lists it as migrate, with its file and the added members that may have replaced it; a member both hold keeps the file's own opening line, and when the model writes that line otherwise the result lists it as migrate too, with the model's line. A render that would lose a line a file holds fails by name and leaves the file as it was. Code from one sketch or file that is not the fidelity's own is saved beside it, named for it. A document rendered from a saved graph is saved at the path the fidelity declares, its {name} filled from what the graph was read from: the one spec's name, else the folder holding every file. A document or drawing of a file that is not one of the fidelity's own is saved beside that file under the file's own name in format, and a render into the format the file is already in keeps the file and names it. A render to claude_artifact at a fidelity that draws it as the Claude Design canvas, as UX mockup does, is saved into the version of the canvas being prepared, design-canvas/version-N/project/ in the fidelity's root: canvas.json and one prototype page for each screen; its result names them as paths. It refuses a published version, which people edit, and a file there it did not write, such as a ported screen: ask the person, then start the next version. Only code that no declared path can place is refused by name, and saves nothing. Only a render into a data format a program reads, such as json, answers its content. A result that lists migrate also carries decide: the agent goes through each entry and decides, by reading it against what the source now holds, whether it moved, was merged, is no longer needed, or is still wanted with the source behind; who added or removed it plays no part, and an entry stays where it is until decided. After the conversion returns, follow place_rendered; for a render that saved a .whiteboard file, a claude_artifact drawn as a Claude Whiteboard board, then follow publish_board, since a whiteboard render is not finished until its file is on a board in Claude and a new board's address is recorded in the file with record_board.
        format: the target channel, such as python, markdown, or drawio.
        paths: a file, a list of files, or a folder, named from the project's root or absolute. Required on every call. Pass paths so this action reads locally. Do not pass the document body in content on MCP. A path that is not there, or not under the session's root, is refused, and so is an empty file.
        content: in-process text when paths is empty. Leave this empty on an MCP call.
        source: the format content is already in. Use sketch for a sketch file. Otherwise markdown, python, typescript, javascript, json, drawio, or claude_artifact for a canvas's canvas.json. md is markdown. Omit source when content is already the current format, or for a file whose extension says its format, such as .drawio, .whiteboard, or .py.
        replace: draw over a drawing, a board or a page a person changed past its layout since a tool last drew it, such as the words or colours of a box, or one that carries no mark of a tool's draw. Without it such a render is refused, naming the file, and nothing is saved: make what the person changed in the model through the node tools first, since the render writes the model's words and colours over theirs. Where a person moved a box and the boxes they drew themselves are kept either way."""
        self._work_on(guidance)

        def on(worked: WorkedGuidance) -> RenderResult | str:
            if isinstance(worked, str):
                return worked
            if not paths:
                return AnsweredContent(worked.render(format, content, source))
            return self._with_supplement_records(worked, self._stamped(worked, self._render_files(worked, format, paths, source, replace)))

        if paths:
            self.work.each(lambda worked: self._refuse_undeclared(worked, Format(format)))
        converted = self.work.each(on)
        self.files.wrote([str(path) for result in converted if isinstance(result, RenderResult) for path in result.saved])
        tools(self.act_quickly)
        tools(self.place_rendered)
        if any(Path(path).suffix == Whiteboard.SUFFIX for result in converted if isinstance(result, RenderResult) for path in result.saved):
            tools(self.publish_board)
            tools(self.record_board)
        if self._session is not None:
            tools(self.graph.refresh)
        return converted

    def _refuse_undeclared(self, worked: WorkedGuidance, format: Format) -> None:
        """Refuse, before anything is saved, a render that saves work at a fidelity in a format the fidelity declares
        no file for (*FormatNotDeclared*): each fidelity saves under its own name, and one with none would take
        another's. Guidance that is no fidelity, and a format no render saves, such as a sketch, are let through."""
        if not isinstance(worked, FidelityGuidance) or not (format.is_code or format.is_saved_by_render):
            return
        if not worked.declared.placement.paths_in(format):
            raise FormatNotDeclared(worked.slug, format.name, sorted(label for label in worked.declared.outputs if Format(label).is_offered))

    def _draws_design_canvas(self, worked: WorkedGuidance, format: Format) -> bool:
        """Whether worked, a fidelity, draws format as a Claude Design canvas, as UX's mockup draws a Claude artifact: its
        own adapter of format says so (``draws_design_canvas``)."""
        if not isinstance(worked, FidelityGuidance) or format not in worked.formats:
            return False
        return bool(getattr(worked.formats.adapter_class(format), "draws_design_canvas", False))

    def _render_files(self, worked: WorkedGuidance, format: str, paths: list[str] | str, source: str | None, replace: bool) -> RenderResult:
        """The render of the files at paths, saved: a diagram or a document beside them, a canvas into the version of
        the canvas being prepared (*RenderedCanvas*), code at the paths the fidelity declares, and a document from a saved graph at the declared path its scope names. Only a render into a data
        format, such as json, which a program reads and no one saves as a file, answers its content. Only code that no
        declared path places is refused."""
        sources = self.files.paths_to_read(paths)
        read = SourceFiles(sources, worked)
        source = read.format_read_in(source)
        written = worked.session_output.written if isinstance(worked, FidelityGuidance) else None
        if self._draws_design_canvas(worked, Format(format)) and not worked.session_output.roots:
            raise RenderHasNoDeclaredPlace("the design canvas", Format(format), [], "name a fidelity in a session, which keeps its design canvas in a folder of its own, not beside the source as a whiteboard file")
        if self._draws_design_canvas(worked, Format(format)):
            return RenderedCanvas.of(worked, format).save(self._drawn(RenderRequest.from_files(worked, format, paths, source)))
        saved = RenderedFile.from_sources(sources, Format(source), Format(format), self._placement_of(worked), written)
        if saved is None and (Format(format).is_code or Format(format).is_saved_by_render):
            return self._saved_by_declared_paths(worked, Format(format), read, paths, source)
        if saved is None:
            return AnsweredContent(worked.render_files(format, paths, source))
        if not isinstance(worked, FidelityGuidance):
            return saved.save(worked.render_files(format, paths, source, saved.previous))
        drawn = self._drawn(RenderRequest.from_files(worked, format, paths, source, saved.previous, saved.path))
        if not replace:
            self._refuse_over_hand_edit(worked, saved, drawn)
        return saved.save(drawn, self._drawn_places(worked))

    def _drawn_places(self, worked: WorkedGuidance) -> DrawnPlaces | None:
        """Where CDD last drew the cells of each drawing of the session worked, a fidelity, works in; none in no session."""
        session = worked.practice_guidance.session if isinstance(worked, FidelityGuidance) else None
        return session.graph.render_stamps.places if session is not None else None

    def _stamped(self, worked: WorkedGuidance, result: RenderResult) -> RenderResult:
        """result, with each drawing, board or page it saved in a render format of worked, a fidelity in a session,
        stamped in the session's knowledge graph as written by that fidelity's render (*RenderStamps*, *RenderedBy*): the
        graph never reads a render format (CDR 0006), so the stamp is how a fidelity tells its own drawing or page from
        another practice's that its declared paths name too, such as a story map's drawing in an epic's .context, or any
        HTML page in an epic's folder under UX mockup's {epic}/{screen}.html. A file in the fidelity's current format is
        read by the graph instead."""
        if isinstance(worked, FidelityGuidance):
            StampedFiles(worked).stamp(result.saved)
        return result

    def _with_supplement_records(self, worked: WorkedGuidance, result: RenderResult) -> RenderResult:
        """result, a render of files at worked, naming what the supplements of the fidelity keep in the session about
        the code it saved, such as TDD's record of the test tiers the module of a saved test uses, with what each
        leaves the agent to decide (a *SavedTests*). Only saved code is asked about: a document or a drawing is no test."""
        if not isinstance(result, SavedCode) or not isinstance(worked, FidelityGuidance) or self._session is None:
            return result
        kept = worked.supplement_records(result.saved)
        return result.with_test_tiers(kept) if kept else result

    def _saved_by_declared_paths(self, worked: WorkedGuidance, format: Format, read: SourceFiles, paths: list[str] | str, source: str | None) -> RenderResult:
        """A render no source's declared name places, saved all the same. Code goes to the paths the fidelity declares
        for format, one file for each piece, and is refused when they cannot place it. A document or a drawing is never
        refused for its name: from a saved graph it goes to the declared path its scope names; answered as a file for
        each name, to the declared paths; else beside its source under the source's own name in format, and a render
        into the format the file is already in keeps the file and names it."""
        sources = read.sources
        first = sources[0]
        if format.is_code:
            return self._saved_code(worked, format, sources, Format(source)).save(worked.render_files(format.name, paths, source))
        if read.is_saved_graph(first) and isinstance(worked, FidelityGuidance):
            saved = RenderedFile.from_graph(first, worked, format)
            return saved.save(worked.render_files(format.name, paths, source, saved.previous), self._drawn_places(worked))
        if isinstance(worked, FidelityGuidance) and worked.session_output.roots and RenderedSections.cuts(format) and worked.declared.placement.writes_by_section(first, format):
            sections = RenderedSections(worked.session_output.root, worked.declared.placement, format, worked.session_output.written.every_file())
            return sections.save(worked.render_files(format.name, paths, source, sections.previous))
        own = RenderedFile(self._placement_of(worked).beside_itself(first, Format(source), format), format, Format(source))
        is_itself = own.path in sources
        rendered = worked.render_files(format.name, paths, source, "" if is_itself else own.previous)
        if isinstance(rendered.content, dict):
            return self._saved_code(worked, format, sources, Format(source)).save(rendered)
        return SavedFile(rendered, own.path) if is_itself else own.save(rendered, self._drawn_places(worked))

    def _saved_code(self, worked: WorkedGuidance, format: Format, sources: list[Path], written_in: Format) -> RenderedCode:
        """Where a render of sources into a code format is saved: under the first root of the fidelity worked at, by
        the paths it declares for format. Guidance that is no fidelity, or one working in no session, declares no path
        under any root, so its code has no place and is refused."""
        if not isinstance(worked, FidelityGuidance) or not worked.session_output.roots:
            raise RenderHasNoDeclaredPlace("code", format, [], "name a fidelity in a session, which declares where its code is written")
        source = sources[0] if len(sources) == 1 and sources[0].is_file() else None
        own_name = written_in.stem_of(source) if source is not None else ""
        formats = worked.formats
        reshape = formats.adapter(format).reshape if format in formats else None
        return RenderedCode(worked.session_output.root, worked.declared.placement, format, source, own_name, reshape)

    def _placement_of(self, worked: WorkedGuidance) -> RenderPlacement:
        """Where a render at worked is saved, as its declared paths place it; guidance that is no fidelity declares
        none, so a render of it is saved beside its source under the source's own name."""
        return worked.declared.placement if isinstance(worked, FidelityGuidance) else _DECLARES_NOTHING.placement

    def _drawn(self, request: RenderRequest) -> Rendered:
        """What request renders to: drawn by a worker process for a call that answers a chat when it is a diagram, whose
        class layout can hold the interpreter every chat shares for minutes; else in this process."""
        worker = WorkerRender(request)
        if self.call is not None and self.call.request.answers_a_chat and worker.takes_it:
            return worker.render()
        return request.render()

    @agent_instructions
    def place_rendered(self) -> str:
        """Render saved every file its results name, as path or paths: leave each where it is, and do not write it again. A render onto a code file already there kept everything the file held and gave it the new shape, so a member the model gained is there, empty, and a member the model no longer holds is still in its class, under a line that says it is no longer in the model. When a result lists migrate, migrate as your next step, before anything else, following the result's decide. Each entry names something a file held that the source no longer holds, or writes otherwise: a member of code, kept in its class under a line saying it is no longer in the model; a line of a markdown document, kept below it under a heading saying so; or a cell of a drawing or an element of a whiteboard, kept where it was. Each comes with its file and may_have_replaced_it, what the render added that may have replaced it (a rename or a move looks like one thing kept and one added). Go through every entry and decide by reading the leftover against what the source now holds: its functionality or content moved somewhere, so move it there, as when you move its body into the member that replaced it, and take the leftover out; it was merged into something else, so fold it in and take the leftover out; it is no longer needed, so remove it; or it is still wanted and the source is behind, so put it back in the source and render again. An entry that names signature_differs is a member both hold whose opening line the source now writes as model_has: decide the same way whether the file's line or the model is right, and bring the other up to date. You decide each by reading both: who added it, a person or an earlier render, and who removed it from the source play no part. Where reading both does not tell you, ask the person. Until you have decided an entry, it stays where it is. Move comments and helpers that belong with a body too. Delete the kept member and its marking line only once everything in it is placed, because nothing else holds that code. Then fill each added member that is still empty from what the model says it does. Tell the person what you decided for each entry and why, and what you asked them. Do not re-render to tidy up, and do not invent types. Render refreshed the session's graph with the files it saved; after you edit a file, call refresh with exactly the files you changed, so the session's graph holds them as they are now; nothing watches the files."""
        return "Leave each file render saved where it is; decide each entry a result lists as migrate by reading it against what the source now holds."

    @agent_instructions
    def publish_board(self) -> str:
        """A render to claude_artifact is not finished until each .whiteboard file it saved is on its board in Claude: publishing is part of creating the whiteboard, not a step to leave for later. A file render saved answers with board, the address of the board kept in the file's own board field, batches, the writes that put the file on that board, and publish, what finishes the render. Every agent sends the batches the same way, a robot or sub-agent as much as the chat, since the claude-artifacts tools reach each: each batch is one db_write call, sent in order, one call at a time, and holds at most 50 ops already in db_write's shape, op, path and data. A render's batches are written against the board as the file last knew it; when the board holds documents the batches pin no version to, or people may have changed it since, read the board instead: db_list its board and elements collections, save what db_list answered as it came to a file in the session's folder, and call board_writes with the .whiteboard file and that file; it answers the batches again against the board as it is, each write to a document the board holds pinned with the ifVersion it was read at, a moved element updated with its x and y alone, and an element that did not change left out. Send those, never ops you build yourself. A call refused for a changed version writes nothing: read the board again, call board_writes again and resend. With a board, write each batch to that board's store. With no board, create a Whiteboard artifact with Claude's Artifact tool titled with the file's name, its title: the file name without its .whiteboard ending, such as story-map, story-map.version-2 or ordering-model, never a title of your own, so a person can tell boards apart and match each to its file; write the batches to its store, then call record_board with the file and the board's address, which writes the address into the file, so the next render updates the same board and the Files app opens it. A robot or sub-agent that cannot reach the Artifact tool reports that the board is unpublished, naming the file, and never skips it silently. A render's batches change only what the render changed, so what people moved or added on the board stays. For a .whiteboard file you wrote or moved elements in yourself, keep its board field: with one, call board_writes against a read of that board and send what it answers, never rebuilding the board; with none, create the artifact titled Whiteboard.title_of(file), write Whiteboard.batches(), and call record_board. To move or re-lay out elements, change the file in place: never clear its board field or delete the file and render it fresh, since a file with no board is published as a new board and every element is written whole. A small change a person asks for on a published board, such as renaming, recolouring or moving a few elements, is one merge of only the changed fields of each element, pinned with its ifVersion, sent with db_write, together with the same change in the file, which the next render reads. A comment a person later leaves on the board goes through answer_board_comment, which names the file to change and hands over the rules of the practice that draws it."""
        return "Finish each whiteboard render by putting its file on its board in Claude, creating the board and recording its address when it has none."

    @mcp
    @skill
    @agent_instructions
    def answer_board_comment(self, board: str, anchor: str = "") -> str:
        """Answer a comment a person left on a board in Claude that CDD published: a whiteboard a render published, or a version of the UX practice's design canvas. board: the board's address, the claude.ai artifact link the comment came from. anchor: for a design canvas, where the comment sits, as the comment shows it: the text of the story explorer row, with the paths the row ends with (id:sell-books/fill-cart/add-book-to-cart/add-one-book), which name the epic, story, scenario, steps or outline example it shows, and its location; leave it empty for a whiteboard. Make the change the comment asks for in the file the board is drawn from, which the answer names, following the rules below, never on the board alone, which the next render would undo. For a whiteboard, then render that file to claude_artifact with paths set to it and follow publish_board. For a design canvas, the knowledge graph finds the story, scenario, step or example at each path the anchor writes, never by its words, the file that holds it and the screens and interactions that show it, and says when a step was reworded since the canvas was published; for a story row, a change inside the story goes in its scenarios file and a rename in both its story map line and its scenarios heading, each under the rules the answer hands over for it; change that file, keep the story test that holds it in code in step, render the canvas again with the UX practice's render_story_canvas, the MCP tool the answer names, and tell the person the canvas is ready to publish, and when the change also needs a screen changed; publish it, as versions.json says, only when the person says so in chat. Then reply on the comment's thread saying what changed."""
        drawn_from = self._drawn_from(board, anchor)
        instructions(drawn_from)
        rules = self.rules_to_follow
        instructions(rules)
        tools(self.render)
        tools(self.publish_board)
        return ""

    def _drawn_from(self, board: str, anchor: str) -> str:
        """What the board was published from and the file to change, working from now on at the fidelity that writes
        that file, so the rules handed over are that fidelity's: a whiteboard file's, else, for a design canvas, the
        Stories fidelity that writes what the comment's anchor names."""
        try:
            board_file = self._file_published_to(board)
        except BoardNotKept as not_kept:
            canvas = canvas_published_at(self.session.work_root, self._ux_roots(), board)
            if canvas is None:
                raise not_kept
            return self._canvas_drawn_from(board, canvas, anchor)
        relative = self._from_root(board_file)
        fidelity = self._fidelity_drawing(relative)
        if fidelity is None:
            return f"The board was published from {relative}, which no fidelity of this session draws: change the file it is drawn from."
        self._work_on(fidelity.slug)
        folder = relative.rsplit("/", 1)[0] + "/" if "/" in relative else ""
        source = fidelity.declared.file_name_beside(relative, "markdown")
        return f"The board was published from {relative}, which {fidelity.slug} draws. Change {folder}{source or 'the file it is drawn from'}."

    def _canvas_drawn_from(self, board: str, canvas: CanvasVersion, anchor: str) -> str:
        """The answer for a comment on a design canvas version: what its anchor names on the knowledge graph, the file of
        each, and the screens that show it; worked from now on at the Stories fidelity that writes it. The files that
        hold what is at the paths the anchor writes are read first, since a graph opened by names holds a story's
        scenarios and steps only once its files are read (``GraphReads.open_path``). The graph is first made current, so a scenarios file changed on disk since it was read
        is read again and the answer names its lines and words as they are now (wren-06); the graph is then read as it is
        held, so the answer never waits behind another call's validate (#137)."""
        if not anchor.strip():
            raise CanvasCommentNeedsAnchor(board)
        self.session.session_graph.current(self.call)
        work_root = self.session.work_root
        stories = self._stories_fidelities()
        for path in RowAnchor(anchor).paths if stories else []:
            self.graph.reads.open_path("stories", path)
        comment, answer = self._answered(CanvasComment(canvas, anchor, self.graph, work_root, stories))
        fidelity = self._stories_fidelity(comment.fidelity)
        if fidelity is not None:
            self._work_on(fidelity.slug)
        render_again = self._ux_practice().guidance.story_canvas_render.invoke_line.text
        return "\n".join((answer, *self._story_map_rules(comment), "Once the file is changed, render the canvas again:", render_again,
                          "The canvas rendered again is ready to publish; do not publish it until the person says so in chat."))

    def _story_map_rules(self, comment: CanvasComment) -> list[str]:
        """The rules of the story map fidelity, which writes a story's line on the story map, when the comment names a
        story and the work is on its scenarios: a rename changes both files, each under its own fidelity's rules, and the
        rules handed over after the answer are the scenarios fidelity's."""
        story_map = self._stories_fidelity(STORY_MAP)
        if not comment.names_a_story or comment.fidelity == STORY_MAP or story_map is None:
            return []
        worked = self._stories_fidelity(comment.fidelity)
        after = f" The rules of {worked.slug}, for the scenarios file, follow at the end." if worked is not None else ""
        return [f"Rules of {story_map.slug}, for the story's line on the story map:{after}",
                story_map.checked_rules_text(self.brief.replaced_rules())]

    def _answered(self, comment: CanvasComment) -> tuple[CanvasComment, str]:
        """comment with its answer, worked out while the graph is read."""
        return comment, comment.answer

    def _practice_output(self, key: str):
        return next((output for output in self.session.practices.values() if getattr(output.guidance, "key", "") == key), None)

    def _ux_practice(self):
        """The session's UX practice, which keeps the design canvas and renders it; none when the session works on no UX."""
        return self._practice_output("ux")

    def _ux_roots(self) -> list[Path]:
        """The folders the session's UX practice writes under, where it keeps its design canvas."""
        ux = self._ux_practice()
        return [Path(ux.folder)] if ux is not None else []

    def _stories_fidelity(self, name: str):
        """The Stories fidelity called name among the session's practices; none when the session works on no Stories."""
        return next((fidelity for fidelity in self._stories_fidelities() if fidelity.name == name), None)

    def _stories_fidelities(self) -> list:
        """The fidelities of the session's Stories practice; none when the session works on no Stories."""
        return [fidelity for practice in self.work.practice_set() if practice.key == "stories" for fidelity in practice.fidelities]

    def _file_published_to(self, board: str) -> Path:
        """The whiteboard file of the session's project whose board is at board, as the file's own board field keeps
        it in any form of the address (*ArtifactAddress*): looked for first among the whiteboards the session's
        knowledge graph placed, then among every whiteboard file of the project, for one the graph has not read; refused
        when none was published to it."""
        address = ArtifactAddress(board)
        root = self.session.work_root
        searched = (file for file in self.session.session_files.find(f"{root.as_posix()}/**/*{Whiteboard.SUFFIX}"))
        for file in chain(self._placed_whiteboards(), searched):
            if address.names_same_artifact(Whiteboard.board_of(file)):
                return file
        raise BoardNotKept(board, root)

    def _placed_whiteboards(self) -> list[Path]:
        """The whiteboard files the session's knowledge graph placed at a fidelity of one of its practices."""
        placed = (file for practice in self._practices_in_graph() for file in practice.files)
        return [file for file in placed if file.suffix == Whiteboard.SUFFIX]

    def _practices_in_graph(self) -> list[PracticeGuidance]:
        """The session's practices its knowledge graph holds, the graph made first when no call has made it yet."""
        held = self.session.session_graph.graph.practices.held
        return [practice for practice in self.work.practice_set() if practice.key in held]

    def _fidelity_drawing(self, relative: str):
        """The fidelity of the session's practices that writes the file at relative as its whiteboard: the one the
        session's knowledge graph placed it at, with what it draws, else one whose declared whiteboard path names it;
        none when neither does."""
        file = self.session.work_root / relative
        for practice in self._practices_in_graph():
            placed = practice.files.fidelity_of(file)
            if placed:
                return next((fidelity for fidelity in practice.fidelities if fidelity.name == placed), None)
        fidelities = (fidelity for practice in self.work.practice_set() for fidelity in practice.fidelities)
        return next((fidelity for fidelity in fidelities if fidelity.declared.includes(relative, CLAUDE_ARTIFACT)), None)

    def _from_root(self, file: Path) -> str:
        """file named from the folder the session works in."""
        return file.resolve().relative_to(self.session.work_root.resolve()).as_posix()

    @mcp
    @agent_tool
    @noSessionLog
    def board_writes(self, path: str, store_read: str) -> list:
        """The db_write batches that put the .whiteboard file at path on its board in Claude, against the board as it is now: a new element set, an element the board holds updated with only the fields that changed (a move is its x and y alone), an element the file no longer holds deleted, each write to a document the board holds pinned with the ifVersion it was read at, and nothing for an element that did not change, so the board is never rebuilt and what people added stays. path: the whiteboard file, named from the project's root or absolute. store_read: a file holding what db_list answered for the board's board and elements collections, saved as it came, one document a line. Send each batch as one db_write call, in order, one call at a time."""
        file = self.files.paths_to_read(path)[0]
        if file.suffix != Whiteboard.SUFFIX:
            raise ValueError(f"{path} is not a {Whiteboard.SUFFIX} file: only a {Whiteboard.SUFFIX} file is published to a board.")
        read = self.files.paths_to_read(store_read)[0]
        board = Whiteboard.from_store_read(read.read_text(encoding="utf-8"))
        return Whiteboard.from_text(file.read_text(encoding="utf-8")).batches(board)

    @mcp
    @agent_tool
    @noSessionLog
    def record_board(self, path: str, url: str) -> str:
        """Keep url, the address of the Claude Whiteboard board the .whiteboard file at path was published to, in the file itself, as its board field, with the CDD home that published it, so the next render of that file, in this checkout or another checkout of the repository under the same CDD home, updates that board and the Files app opens it; a copy of the file read under another CDD home, such as a test sandbox's, is published as a board of its own and never onto this one. Call it as the last step of publishing a whiteboard render to a new board. path: the whiteboard file, named from the project's root or absolute; a file outside the session's roots is refused. url: the address the Artifact tool answered, https://claude.ai/artifact/<id> or https://claude.ai/code/artifact/<id>, alone; any other text is refused. Returns the address kept."""
        file = self.files.paths_to_read(path)[0]
        if file.suffix != Whiteboard.SUFFIX:
            raise ValueError(f"{path} is not a {Whiteboard.SUFFIX} file: only a {Whiteboard.SUFFIX} file is published to a board.")
        self._board_kept(file, Whiteboard.published_to(file.read_text(encoding="utf-8"), BoardAddressRefused.check(url)))
        return url

    def _board_kept(self, file: Path, published: str) -> None:
        """Write published, the .whiteboard file with its board's address kept, as the file: through the session's
        stamps while the file is a tool's draw of it, so it stays marked and stamped as one (*RenderStamps* ``write``)
        and a worktree git takes it to finds no hand edit in it (card e2a3eca59432); as it is otherwise, a person's edit
        staying theirs."""
        stamps = self.graph.render_stamps if self._session is not None else None
        if stamps is None or stamps.changed_by_hand(file):
            file.write_text(published, encoding="utf-8")
            return
        stamps.write(file, published)

    def _refuse_over_hand_edit(self, worked: WorkedGuidance, saved: RenderedFile, drawn: Rendered) -> None:
        """Refuse (*RenderOverHandEdit*), before anything is saved, a render of worked, a fidelity in a session, into the
        file saved writes, a drawing, a board or a page in a render format of it, that a person changed past its layout
        since a tool last drew it (card e2a3eca59432): the render keeps where a person moved a box and the boxes they
        drew, and writes the model's words and colours over theirs (*RenderStamps* ``changed_past_its_layout``). A file
        in the fidelity's current format is the graph's source, read rather than drawn, and a render in no session has
        no stamps to tell a hand edit by. A file no tool marked that the render, drawn, would write as it is, is a
        tool's draw from before tools marked their draws, as *DrawnAgain* ``claimed`` takes it before a node edit; and
        a file with no stamp whose checkout git did not answer for in time is drawn over only when it holds a tool's
        draw (``_refuse_unless_a_tools_draw``, cards 31469da3fb10, 6c0ce42c10d4)."""
        session = worked.practice_guidance.session if isinstance(worked, FidelityGuidance) else None
        file = saved.path
        format = Format.from_extension(file.suffix)
        if session is None or not format.is_drawing_board_or_page or format in set(session.format_settings.current_of(worked).formats):
            return
        stamps = session.graph.render_stamps
        if stamps.cannot_tell(file):
            self._refuse_unless_a_tools_draw(file, DrawnMark(stamps.as_it_is(file)), saved.written_text(drawn))
            return
        if not stamps.changed_past_its_layout(file):
            return
        on_disk = DrawnMark(stamps.as_it_is(file))
        if not on_disk.carries_a_mark and on_disk.draws_as(saved.written_text(drawn)):
            return
        raise RenderOverHandEdit(file, on_disk.carries_a_mark)

    def _refuse_unless_a_tools_draw(self, file: Path, on_disk: DrawnMark, written: str) -> None:
        """Refuse a render into file, which has no stamp and whose checkout git did not answer for in time, unless what
        it holds, on_disk, is a tool's draw as it is, its mark holding, or draws what the render would write: anything
        else may be a person's edit git was never asked to hold, and drawn over it would be lost with only a log line
        (card 6c0ce42c10d4). A file drawn over is logged, since nothing told whether a person changed it."""
        if not on_disk.is_drawn_by_a_tool and not on_disk.draws_as(written):
            raise RenderOverHandEdit(file, on_disk.carries_a_mark, git_unanswered=True)
        _LOGGER.warning("%s has no stamp and git did not answer what the checkout holds; it holds a tool's draw of it, so the render drew over it", file)
