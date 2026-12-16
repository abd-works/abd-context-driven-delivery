"""The short-lived Python of an orphan start (orphan_start.py): starts the command its arguments name in the folder
they name, prints the started process's id and exits, so the started process outlives it with no parent running.
Run with ``python -I orphan_starter.py <folder> <command...>``; it imports nothing of CDD.

On Windows the command starts in a process group of its own with no console window; elsewhere in a session of its own."""
import subprocess
import sys

_DETACHED = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)


def main(arguments: list[str]) -> int:
    folder, command = arguments[0], arguments[1:]
    started = subprocess.Popen(command, cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=_DETACHED, start_new_session=sys.platform != "win32")
    print(started.pid)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
