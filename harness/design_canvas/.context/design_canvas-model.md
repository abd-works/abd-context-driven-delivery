# harness/design_canvas

A *DesignCanvas* is the pages, boards, and artboard files of one Claude Design canvas; a practice lays out its own artboards with `artboard(...)`, `box(...)`, and `thumbnail(...)` and the shared look in `harness.design_canvas.look`, and hands them to the canvas, which decides where every file goes.

- **Purpose:** Let a practice publish its views as a Claude Design canvas without knowing the canvas's file layout, and regenerate it without overwriting what people edited.
- **Seam (terms):** DesignCanvas; `artboard(...)`, `box(...)`, `stem(...)`, `thumbnail(...)`, `text_on_canvas(text)` (`canvas.py`); the look `LOOK`, `FONTS`, `BACKGROUND` (`look.py`)
- **Dependencies (one-way):** harness/installation

## DesignCanvas <!-- id:cl-tvdr9l -->

The pages, boards and artboard files of one Claude Design canvas, and the files its project folder already holds, so a practice never reads the canvas project itself. Drawn again over a canvas.json people arranged, it keeps each board where they moved it and the boards, pages, notes and design systems they added.

+ DesignCanvas(title: str, project: Path | None = None)
------
+ title: str
+ project: Path | None
+ launch_page: str | None
----
+ add_page(page_id: str, name: str): None
+ add_board(name: str, board: dict, text: str | None = None): None
+ artboards_in(folder: str): list[str]
+ holds(name: str): bool
+ size_of(name: str): int | None
+ layout: dict  (the canvas.json people arranged; CanvasJsonUnreadable when it is not JSON)
+ stylesheets_linked_by(names: list[str]): list[str]
+ scripts_linked_by(names: list[str]): list[str]
+ files(): dict[str, str]
+ write(root: str | Path): list[str]
