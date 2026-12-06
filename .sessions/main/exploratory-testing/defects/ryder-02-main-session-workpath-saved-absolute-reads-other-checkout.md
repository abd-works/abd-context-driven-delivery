# ryder-02 (question): main's session.json keeps its workpath as the absolute path of the checkout, so a clone or a moved checkout works in the old folder

- **Charter:** 6 (performance; found while setting up the full-size clone)
- **Tester:** Ryder
- **Story:** no scenario covers a session record copied or moved with its repository. Nearest promise: `Session.workpath_from_checkout` in `space/session/session.py` ("empty for the whole checkout, and absolute when it lies outside it").
- **Module and class:** `space/session/session.py`, `Session.workpath_from_checkout` / `Session.workpath`; the record `.sessions/main/session.json` (git-ignored, so only local copies carry it).
- **Severity:** question (wrong result if unintended: views and graph loads of main read and can write another checkout)

## Steps

1. In the person's checkout, `.sessions/main/session.json` holds `"workpath": "C:\\dev\\abd-context-driven-delivery"`: the checkout's own folder, written absolute where the code says the whole checkout is saved as `""`.
2. Clone the repository at `16e09201d` to `C:\dev\_et\release-2\ryder\work\self` and copy `.sessions` as it is (as the charter asks).
3. Start a cdd server on the clone and call `board.show {}`.

## Expected

main works in the clone it is read from: its workpath is empty (the whole checkout), or a folder inside the clone.

## Actual

`board.show` answers main's `workpath` as `C:/dev/abd-context-driven-delivery`, the person's real checkout. The Graph app's load of main (`graph.load_practice_roots`), the Files app's workpath folder and every practice root of main read the real checkout, not the clone; a write through them would land there. Three `_complete` tickets also keep absolute workpaths into the real checkout (`.../harness`, `.../tools/granola`).

Question for the supervisor: is a record with the checkout's own folder written absolute expected (an older install wrote it, a worktree wrote main's record), or should reading it treat its own checkout's folder as `""` and a save rewrite it?

## Tier that should catch it

Unit: a session record whose workpath is the absolute path of its own checkout reads as the whole checkout and saves as `""`.
