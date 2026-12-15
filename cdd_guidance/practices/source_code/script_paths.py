"""ScriptPaths. What the specifiers of a script's imports mean by the config of its project, the tsconfig.json or
jsconfig.json nearest it: each path alias, `@/*` for `./src/*` or `@shop` for `./src/shop/index.ts`, and each folder and
file at its `baseUrl`, read as TypeScript reads them: with comments and trailing commas, through `extends`, and through
the configs a config without files of its own refers to."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

_CONFIG_NAMES = ("tsconfig.json", "jsconfig.json")
# A string of a config, and what JSON does not allow and TypeScript does: a comment, and a comma before a closing bracket.
_STRING_OR_COMMENT = re.compile(r'(?s)("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/')
_STRING_OR_LAST_COMMA = re.compile(r'(?s)("(?:\\.|[^"\\])*")|,(?=\s*[}\]])')
_CONFIG_FOLDER = "${configDir}"
# The alias the generated language adapters are imported by, which keeps its spelling (``LANGUAGE_ADAPTER_ALIAS``).
_ADAPTERS = "@cdd/"
_PACKAGES = "node_modules"
_SCRIPT_ENDING = re.compile(r"(?:\.d)?\.(?:[mc]?[jt]s|[jt]sx)$")
# How many configs deep `extends` and `references` are followed.
_MOST_DEEP = 8


@dataclass(frozen=True, eq=False)
class _Config:
    """One config as its file writes it: what it holds, or why it could not be read."""

    path: str
    held: dict
    why: str = ""

    @property
    def options(self) -> dict:
        options = self.held.get("compilerOptions")
        return options if isinstance(options, dict) else {}


def path_aliases(file: Path, root: Path) -> dict[str, str]:
    """What each specifier a script file may import by means under the source root, by the config nearest it: an alias as
    the config writes it, `{"@/*": "src/*", "@shop": "src/shop/index"}`, and what stands at its `baseUrl`, `shop` and
    `shop/*` for `src/shop`, each a path from root (``aliased``). An alias of a folder outside the source root or of an
    installed package, and the language adapters' alias, keep their spelling, and so does every import of a file under no
    config."""
    config = _config_of(file, root)
    if config is None:
        return {}
    configs = _configs_from(config)
    base = _base_of(configs)
    return dict(_aliases_in(configs, str(root), base, _changed(base)))


def aliased(specifier: str, aliases: dict[str, str]) -> str | None:
    """The path from the source root specifier means by aliases (``path_aliases``): the one it is itself, else the one
    whose words before its `*` are the longest; none when none is it."""
    if specifier in aliases and "*" not in specifier:
        return aliases[specifier]
    found = None
    for alias, target in aliases.items():
        before, star, after = alias.partition("*")
        if star and len(specifier) >= len(before) + len(after) and specifier.startswith(before) and specifier.endswith(after) and (found is None or len(before) > len(found[0])):
            found = before, target.replace("*", specifier[len(before):len(specifier) - len(after)], 1)
    return found[1] if found is not None else None


def configs_not_read(file: Path, root: Path) -> dict[str, str]:
    """Each config that may say what the imports of the script file mean and could not be read, by its path, with why."""
    config = _config_of(file, root)
    if config is None:
        return {}
    read = _configs_from(config)
    is_told = not read[0].why and any(each.options.get("paths") for each in read)
    return {} if is_told else {each.path: each.why for each in read if each.why}


def _config_of(file: Path, root: Path) -> Path | None:
    """The config nearest file, in its folder or one above it up to root."""
    for folder in file.parents:
        if folder != root and root not in folder.parents:
            return None
        for name in _CONFIG_NAMES:
            if (folder / name).is_file():
                return folder / name
    return None


def _configs_from(config: Path) -> tuple[_Config, ...]:
    """config and each config it takes its options from, the one that overrides the others first: those it extends, the
    last named first, then those it refers to when it, as a project of several configs, names no path of its own."""
    found: list[_Config] = []

    def taken(path: Path, deep: int) -> None:
        if deep > _MOST_DEEP or any(each.path == str(path) for each in found):
            return
        read = _read(path)
        found.append(read)
        extended = read.held.get("extends") or []
        for named in reversed([extended] if isinstance(extended, str) else [each for each in extended if isinstance(each, str)]):
            taken(_extended_path(path, named), deep + 1)

    taken(config, 0)
    if not any({"paths", "baseUrl"} & set(each.options) for each in found):
        for reference in found[0].held.get("references") or []:
            named = Path(os.path.normpath(config.parent / str(reference.get("path", "")))) if isinstance(reference, dict) else config
            taken(named / _CONFIG_NAMES[0] if named.is_dir() else named, 1)
    return tuple(found)


def _extended_path(config: Path, named: str) -> Path:
    """The config that config extends by named: a path from its folder, or a package's, installed in a folder above."""
    if named.startswith(".") or os.path.isabs(named):
        path = Path(os.path.normpath(config.parent / named))
        return path if path.is_file() else path.with_name(f"{path.name}.json")
    for folder in config.parents:
        for path in (folder / _PACKAGES / named, folder / _PACKAGES / f"{named}.json", folder / _PACKAGES / named / _CONFIG_NAMES[0]):
            if path.is_file():
                return path
    return config.parent / _PACKAGES / named


def _read(path: Path) -> _Config:
    try:
        status = path.stat()
    except OSError:
        return _Config(str(path), {}, "the config is not there")
    return _parsed(str(path), (status.st_mtime_ns, status.st_size))


@lru_cache(maxsize=256)
def _parsed(path: str, _stamp: tuple[int, int]) -> _Config:
    """The config at path, read once for each modification time and size of it, so one changed since is read again."""
    try:
        text = _STRING_OR_COMMENT.sub(lambda found: found[1] or " ", Path(path).read_text(encoding="utf-8-sig"))
        held: Any = json.loads(_STRING_OR_LAST_COMMA.sub(lambda found: found[1] or "", text) or "{}", strict=False)
    except (OSError, UnicodeDecodeError, ValueError) as error:
        return _Config(path, {}, str(error))
    return _Config(path, held) if isinstance(held, dict) else _Config(path, {}, "the config holds no object")


def _base_of(configs: tuple[_Config, ...]) -> Path | None:
    """The folder the `baseUrl` of configs names; none when none of them names one."""
    based = next((each for each in configs if isinstance(each.options.get("baseUrl"), str)), None)
    return _there(Path(configs[0].path).parent, based, based.options["baseUrl"]) if based is not None else None


@lru_cache(maxsize=256)
def _aliases_in(configs: tuple[_Config, ...], root: str, base: Path | None, _stamp: int) -> tuple[tuple[str, str], ...]:
    """The aliases configs, the one that overrides the others first, name inside root, with what stands at base, worked
    out once while none of them, and nothing at base, changed."""
    home = Path(configs[0].path).parent
    found: dict[str, str] = {}
    naming = next((each for each in configs if isinstance(each.options.get("paths"), dict)), None)
    for alias, targets in naming.options["paths"].items() if naming is not None else ():
        if alias.startswith(_ADAPTERS) or not isinstance(targets, list) or alias.count("*") > 1:
            continue
        meant = [_there(home, naming, each) if _CONFIG_FOLDER in each or base is None else Path(os.path.normpath(base / each)) for each in targets if isinstance(each, str)]
        held = next((each for each in meant if len(meant) == 1 or _is_held(each)), meant[0] if meant else None)
        if held is not None and (path := _from_root(held, root)) is not None:
            found[alias] = _SCRIPT_ENDING.sub("", path)
    for name, is_folder in _standing_at(base) if base is not None else ():
        path = _from_root(base / name, root)
        if path is not None and name not in found:
            found[name] = path
            if is_folder:
                found.setdefault(f"{name}/*", f"{path}/*")
    return tuple(found.items())


def _there(home: Path, config: _Config, written: str) -> Path:
    """The path config writes, from its own folder, home being the folder of the config nearest the file."""
    return Path(os.path.normpath(written.replace(_CONFIG_FOLDER, str(home)) if _CONFIG_FOLDER in written else Path(config.path).parent / written))


def _is_held(target: Path) -> bool:
    """Whether what an alias means is there: the folder its `*` is in, the folder or file it names."""
    written = str(target)
    if "*" in written:
        return os.path.isdir(os.path.dirname(written.partition("*")[0] + "x"))
    return any(os.path.exists(f"{written}{ending}") for ending in ("", ".ts", ".tsx", ".js", ".jsx"))


def _from_root(path: Path, root: str) -> str | None:
    """path from root; none for one outside it or of an installed package."""
    relative = os.path.relpath(path, root).replace("\\", "/") if path.drive.lower() == Path(root).drive.lower() else ".."
    return None if relative == ".." or relative.startswith("../") or _PACKAGES in relative.split("/") else relative


def _changed(folder: Path | None) -> int:
    try:
        return folder.stat().st_mtime_ns if folder is not None else 0
    except OSError:
        return 0


def _standing_at(folder: Path) -> tuple[tuple[str, bool], ...]:
    """The name an import gives each folder and script file that stands at folder, and whether it is a folder."""
    try:
        with os.scandir(folder) as entries:
            found = [(entry.name, entry.is_dir()) for entry in entries if not entry.name.startswith(".") and entry.name != _PACKAGES]
    except OSError:
        return ()
    return tuple((name if is_folder else _SCRIPT_ENDING.sub("", name), is_folder) for name, is_folder in found if is_folder or _SCRIPT_ENDING.search(name))
