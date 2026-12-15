"""Project ``.context/config.json`` — read/write guidelines and practice folders."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

from harness.installation.json_file import HeldJsonFile, JsonFile, JsonFileUnreadable
from harness.process.answer_reads import AnswersGiven

CONTEXT_FOLDER = ".context"
CONFIG_NAME = "config.json"


class MalformedContextConfigError(JsonFileUnreadable):
    """Raised when ``.context/config.json`` cannot be read as a JSON object. Nothing is written over it, so the
    project's guidelines and practice folders stay in the file until someone repairs it."""

    def message(self, path: Path, cause: Exception) -> str:
        return f"{path} is not a readable JSON object ({cause}); repair it before CDD changes it"


class GuidelinesNotAList(MalformedContextConfigError):
    """Raised when ``.context/config.json`` names its ``guidelines`` as anything but a list, such as the object of
    ``enabled`` and ``disabled`` marks an earlier CDD wrote, or one name. The project's list names exactly the
    guidelines it uses, and no mark turns one off, so a value of another shape cannot say which it uses: CDD stops
    and names the file rather than guess, which would leave the project with the wrong patterns."""

    def message(self, path: Path, cause: Exception) -> str:
        return (
            f"{path} names its guidelines as {cause}, not a list; write them as the list of every guideline the project "
            'uses, such as "guidelines": ["stories", "ddd", "lern_domain_driven"], or remove the entry to use CDD\'s own list'
        )


class ContextConfig:
    """One project's ``.context/config.json``: the guidelines it uses, and the folder each practice writes in. Names are matched without regard to case or to ``-`` against ``_``, so
    ``mern-domain-driven`` and ``mern_domain_driven`` name one guideline."""

    def __init__(self, root: Path | str, answers: AnswersGiven | None = None) -> None:
        """answers are those of the reader that holds this configuration, such as a session's sessions: while one is
        being given, the file is checked for a change once for it."""
        self.root = Path(root).resolve()
        self._file = JsonFile(self.root / CONTEXT_FOLDER / CONFIG_NAME, MalformedContextConfigError)
        # Every practice's folder is asked of it on every board read, so it is read again only once the file changes.
        self._held = HeldJsonFile(self._file, answers)

    @property
    def path(self) -> Path:
        return self._file.path

    def exists(self) -> bool:
        return self._file.exists()

    def load(self) -> dict[str, Any]:
        """The whole configuration; empty when the project has none. Raises ``MalformedContextConfigError`` when
        ``config.json`` is unreadable, so ``update`` never saves a partial configuration over the project's file."""
        return self._held.read()

    @property
    def reading(self) -> object | None:
        """The read of ``config.json`` the configuration is held from: the same object until the file is read again
        after a change, none when the project has none (*HeldJsonFile.reading*). What is worked out from the
        configuration is kept for as long as this is the same object."""
        return self._held.reading

    def save(self, configuration: Mapping[str, Any]) -> Path:
        return self._held.write(configuration)

    def update(self, **sections: Any) -> dict[str, Any]:
        configuration = self.load()
        for key, value in sections.items():
            if value is None:
                configuration.pop(key, None)
            elif isinstance(value, Mapping) and isinstance(configuration.get(key), dict):
                configuration[key] = {**configuration[key], **value}
            else:
                configuration[key] = value
        self.save(configuration)
        return configuration

    def guidelines(self) -> list[str] | None:
        """The guidelines the project uses, as its ``guidelines`` list names them, such as ``["stories", "ddd",
        "pml_lern_domain_driven"]``; none when the project lists none (no entry, or ``null``), so CDD's own are used.
        Any other value raises *GuidelinesNotAList*, naming the file."""
        section = self.load().get("guidelines")
        if section is None:
            return None
        if not isinstance(section, list):
            raise GuidelinesNotAList(self.path, TypeError(f"a {type(section).__name__} ({section!r})"))
        return [str(name).strip() for name in section if str(name).strip()]

    def uses_guideline(self, name: str) -> bool:
        """Whether the project's ``guidelines`` list names the guideline called name."""
        return self._match_key(name) in {self._match_key(each) for each in self.guidelines() or []}

    @property
    def refuses_hand_edits(self) -> bool:
        """Whether an agent's Edit or Write of a practice's model file is refused, as ``refuse_hand_edits`` says; off
        when the project says nothing. Off, the agent writes a model file by hand and the graph reads it again, which
        lets an agent change many nodes in one write instead of one node tool call for each."""
        return self.load().get("refuse_hand_edits") is True

    def practice_folder(self, practice: str) -> str | None:
        return self._value_named("practice_folders", practice)

    def formats_of(self, practice: str, fidelity: str) -> dict[str, Any]:
        """The format settings the ``formats`` section gives a fidelity, its layers merged from the widest to the
        nearest, each nearer one overriding the wider for what it names: ``"*"`` for every practice, ``"practice"``,
        then ``"practice.fidelity"``, such as ``{"*": {"switched_on": ["current", "diagram"], "diagram": ["drawio"]},
        "ux.mockup": {"diagram": ["claude_artifact"]}}``. Each setting is the fidelity's ``current`` group, its
        ``switched_on`` groups (``current`` standing for its current group), or a group's formats, such as the
        languages under ``code``. Empty when the project names none for it."""
        section = self.load().get("formats")
        if not isinstance(section, Mapping):
            return {}
        layers = {self._match_key(str(key)): value for key, value in section.items() if isinstance(value, Mapping)}
        merged: dict[str, Any] = {}
        for key in ("*", practice, f"{practice}.{fidelity}"):
            merged.update(layers.get(self._match_key(key), {}))
        return merged

    def _value_named(self, section: str, name: str) -> str | None:
        wanted = self._match_key(name)
        return next((value for key, value in self._names_to_values(section).items() if self._match_key(key) == wanted), None)

    def _match_key(self, name: str) -> str:
        return name.replace("-", "_").casefold()

    def _names_to_values(self, section: str) -> dict[str, str]:
        value = self.load().get(section)
        if not isinstance(value, Mapping):
            return {}
        found = ((str(name).strip(), str(given).strip()) for name, given in value.items())
        return {name: given for name, given in found if name and given}
