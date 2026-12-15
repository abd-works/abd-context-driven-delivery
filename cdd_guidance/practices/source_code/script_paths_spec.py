"""What the config of a script's project says its imports mean, as people write it (card e8ba6f4fecb3)."""

import json
import shutil
from pathlib import Path

from expects import contain, equal, expect, have_keys
from mamba import after, before, context, description, it

from cdd_guidance.practices.source_code.script_imports import ClassReference, ScriptImports
from cdd_guidance.practices.source_code.script_paths import aliased, configs_not_read, path_aliases
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_PATHS = '"paths": { "@/*": ["src/*"], "@shop": ["src/shop/index.ts"] }'
_SHOP = {"@/*": "src/*", "@shop": "src/shop/index"}


def _read(files: dict[str, str], importing: str = "src/ui/view.tsx") -> tuple[dict[str, str], dict[str, str]]:
    """The aliases the script importing has in a project of files, and the configs that could not be read, each by its
    path from the project."""
    root = Path(SPEC_FOLDERS.made())
    for name, text in {"src/shop/index.ts": "", **files}.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    found = path_aliases(root / importing, root), {Path(path).relative_to(root).as_posix(): why for path, why in configs_not_read(root / importing, root).items()}
    shutil.rmtree(root, ignore_errors=True)
    return found


with description("the path aliases of a script's project") as self:
    with it("should be read past line comments, block comments and the comma after the last of a list"):
        text = '{\n  // the app\'s "own"\n  "compilerOptions": {\n    /* Base\n     * options */\n    "strict": true, // always\n    "paths": { "@/*": ["src/*",], "@shop": ["src/shop/index.ts"], },\n  },\n}\n'
        expect(_read({"tsconfig.json": text})).to(equal((_SHOP, {})))

    with it("should keep what looks like a comment in a string"):
        expect(_read({"tsconfig.json": '{"compilerOptions": {"paths": {"~//*": ["./src/*"]}}}'})[0]).to(equal({"~//*": "src/*"}))

    with it("should be those of the config it extends, and of that one's, each path from the config that writes it"):
        files = {"tsconfig.json": '{ "extends": "./config/app" }', "config/app.json": '{ "extends": ["./base.json"] }', "config/base.json": '{ "compilerOptions": { "paths": { "@/*": ["../src/*"] } } }'}
        expect(_read(files)[0]).to(equal({"@/*": "src/*"}))

    with it("should be its own in place of those of the config it extends"):
        files = {"tsconfig.json": '{ "extends": "./base.json", "compilerOptions": { "paths": { "~/*": ["./src/*"] } } }', "base.json": "{ \"compilerOptions\": { " + _PATHS + " } }"}
        expect(_read(files)[0]).to(equal({"~/*": "src/*"}))

    with it("should be those of the config it refers to, when it is a project of several, as Vite writes it"):
        files = {"tsconfig.json": '{ "files": [], "references": [{ "path": "./tsconfig.node.json" }, { "path": "./tsconfig.app.json" }] }', "tsconfig.node.json": "{}", "tsconfig.app.json": "{ \"compilerOptions\": { " + _PATHS + " } }"}
        expect(_read(files)[0]).to(equal(_SHOP))

    with it("should be those of a JavaScript project's own config"):
        expect(_read({"jsconfig.json": "{ \"compilerOptions\": { " + _PATHS + " } }"}, "src/ui/view.jsx")[0]).to(equal(_SHOP))

    with it("should count from the base folder, whose own folders and files an import may name too"):
        found = _read({"tsconfig.json": '{ "compilerOptions": { "baseUrl": "./src", "paths": { "@/*": ["*"] } } }', "src/till.ts": ""}, "src/shop/a.ts")[0]
        expect(found).to(equal({"@/*": "src/*", "shop": "src/shop", "shop/*": "src/shop/*", "till": "src/till"}))

    with it("should leave a package's name, the language adapters' alias and a folder outside the project as they are"):
        paths = {"@cdd/*": ["../.claude/adapters/*"], "react": ["./node_modules/@types/react"], "@far/*": ["../../far/*"]}
        expect(_read({"tsconfig.json": json.dumps({"compilerOptions": {"paths": paths}})})[0]).to(equal({}))

    with context("by which an import is read"):
        with before.all:
            self.aliases = {"@/*": "src/*", "@/shop/*": "shop/*", "@shop": "src/shop/index", "*/api": "api/*"}

        with it("should be the one the import is itself, else the one with the longest words before its star"):
            expect([aliased(each, self.aliases) for each in ("@shop", "@/ui/view", "@/shop/line", "till/api")]).to(equal(["src/shop/index", "src/ui/view", "shop/line", "api/till"]))

        with it("should be none for a package, though its name starts with an alias"):
            expect([aliased(each, self.aliases) for each in ("react", "@shopify/cli")]).to(equal([None, None]))

    with context("whose config cannot be read"):
        with it("should name the config and say why, in place of reading it as one with no alias"):
            aliases, unread = _read({"tsconfig.json": '{ "compilerOptions": { "paths": { '})
            expect(aliases).to(equal({}))
            expect(unread).to(have_keys("tsconfig.json"))

        with it("should name the one it extends that is not there"):
            expect(_read({"tsconfig.json": '{ "extends": "@tsconfig/node20/tsconfig.json" }'})[1]).to(equal({"node_modules/@tsconfig/node20/tsconfig.json": "the config is not there"}))

        with it("should name none when the config says its own aliases, which count before those of the one it extends"):
            expect(_read({"tsconfig.json": '{ "extends": "@tsconfig/node20/tsconfig.json", "compilerOptions": { ' + _PATHS + " } }"})).to(equal((_SHOP, {})))

with description("an import a project's alias of one module makes") as self:
    with it("should name the class from the module's file"):
        root = Path(SPEC_FOLDERS.made())
        (root / "tsconfig.json").write_text('{ "compilerOptions": { ' + _PATHS + " } }", encoding="utf-8")
        found = ScriptImports('import { Line as Row } from "@shop";\n').class_references(root / "src/ui/view.tsx", root)
        shutil.rmtree(root, ignore_errors=True)
        expect(found).to(equal([ClassReference("src/shop/index", "Line")]))
        expect(found[0].files()).to(contain("src/shop/index.ts"))
