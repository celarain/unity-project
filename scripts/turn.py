"""Editor turns: one queue for every game on this PC. Ask before opening Unity.

    python turn.py run   <game> 0042 [--clone park-2] -- <command> {clone}   wait, run it, release
    python turn.py ask   <game> 0042 [--clone park-2]    exits with 0 and the clone, or 1 and the reason
    python turn.py done  <game> 0042 ok|failed
    python turn.py show  <game>
    python turn.py order <game> park/0042 other/0007     the coordinator sets who goes first

Three editors at most, one per clone, with 8 GB free, 12 for the third. One while the user plays a game made here, and none
while they play anything else or for five minutes after. `run` closes what it started if they open a game.
With `ask`, keep asking every 20 seconds: whoever is silent for 45 is skipped without losing the place, and
a turn without an editor for two minutes is taken back.

A game counts when it runs from a Steam library. Add others, one program name per line, in
`_worktrees/.turns/games.txt`, and also those with an anti-cheat, which may hide where they run from.
Players built here count as the user's unless they were started with -logFile.
"""
import argparse
from contextlib import contextmanager
import ctypes
from ctypes import wintypes as w
from datetime import datetime
import json
import msvcrt
import os
from pathlib import Path
import re
import sys
import time

import hidden

EDITORS, FREE_GB, NEEDS_GB = 3, 8, 4      # an editor that has just opened has not taken its memory yet
SILENT, IDLE, GROWING, REST = 45, 120, 90, 300
NOT_GAMES = {"wallpaper_engine", "steamworks shared", "steamvr", "steam controller configs", "blender",
             "aseprite", "obs studio", "soundpad"}
kernel, ntdll = hidden.kernel, ctypes.WinDLL("ntdll")


class Entry(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD), ("heap", ctypes.c_void_p), ("module", w.DWORD),
                ("threads", w.DWORD), ("parent", w.DWORD), ("base", w.LONG), ("flags", w.DWORD), ("name", w.WCHAR*260)]


class Text(ctypes.Structure):
    _fields_ = [("length", w.USHORT), ("room", w.USHORT), ("at", ctypes.c_void_p)]


class Memory(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("load", w.DWORD), *[(n, ctypes.c_ulonglong) for n in
                ("total", "free", "page", "page_free", "virtual", "virtual_free", "extended")]]


kernel.CreateToolhelp32Snapshot.restype = kernel.OpenProcess.restype = w.HANDLE
kernel.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
kernel.Process32FirstW.argtypes = kernel.Process32NextW.argtypes = [w.HANDLE, ctypes.POINTER(Entry)]
kernel.QueryFullProcessImageNameW.argtypes = [w.HANDLE, w.DWORD, w.LPWSTR, ctypes.POINTER(w.DWORD)]
ntdll.NtQueryInformationProcess.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.ULONG, ctypes.POINTER(w.ULONG)]


def processes():
    """(pid, name in lower case) of everything that is running."""
    shot, entry, found = kernel.CreateToolhelp32Snapshot(2, 0), Entry(size=ctypes.sizeof(Entry)), []
    more = kernel.Process32FirstW(shot, ctypes.byref(entry))
    while more:
        found.append((entry.pid, entry.name.lower()))
        more = kernel.Process32NextW(shot, ctypes.byref(entry))
    kernel.CloseHandle(shot)
    return found


def look(pid):
    """(program path, command line) of a live process, None once it has ended. Empty when Windows does not say."""
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return ("", "") if ctypes.get_last_error() == 5 else None
    try:
        code = w.DWORD()
        if kernel.GetExitCodeProcess(handle, ctypes.byref(code)) and code.value != 259:
            return None
        path, size = ctypes.create_unicode_buffer(4096), w.DWORD(4096)
        if not kernel.QueryFullProcessImageNameW(handle, 0, path, ctypes.byref(size)):
            path.value = ""
        room, need, line = ctypes.create_string_buffer(70000), w.ULONG(), ""
        if not ntdll.NtQueryInformationProcess(handle, 60, room, len(room), ctypes.byref(need)):
            text = Text.from_buffer(room)
            line = ctypes.wstring_at(text.at, text.length//2) if text.at else ""
        return path.value, line
    finally:
        kernel.CloseHandle(handle)


def machine(root):
    """What is open: free GB, clones with an editor, the user's game and whether they play one made here."""
    memory = Memory(size=ctypes.sizeof(Memory))
    kernel.GlobalMemoryStatusEx(ctypes.byref(memory))
    listed = root/"_worktrees/.turns/games.txt"
    names = set(listed.read_text("utf8").lower().split("\n")) - {""} if listed.is_file() else set()
    seen = dict(free=memory.free/2**30, editors=[], game="", own="")
    home = str(root).lower()+"\\"
    made = {p.name.lower() for p in root.glob("*-data/Builds/latest/*.exe")}
    for pid, name in processes():
        if name in names:
            seen["game"] = name
            continue
        what = look(pid)
        if not what:
            continue
        path, line = what
        if not path and name in made:       # one of ours that cannot be looked at is taken for the user's
            seen["own"] = Path(name).stem
            continue
        if name == "unity.exe":
            if "AssetImportWorker" not in line:
                clone = re.search(r"_worktrees[\\/]([^\\/\"\s]+)", line)
                seen["editors"].append(clone[1].strip().lower() if clone else f"editor {pid}")
            continue
        steam = re.search(r"\\steamapps\\common\\([^\\]+)\\", path, re.I)
        if steam and steam[1].lower() not in NOT_GAMES:
            seen["game"] = steam[1]
        elif path.lower().startswith(home) and "-logfile" not in line.lower() and Path(path[:-4]+"_Data").is_dir():
            seen["own"] = Path(path).stem
    return seen


def playing(root):
    return machine(root)["game"]


@contextmanager
def queue(root):
    """The shared state, for one program at a time. Windows releases it by itself if its owner dies."""
    folder = root/"_worktrees/.turns"
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder/"lock", "a+b") as lock:
        for attempt in range(400):
            try:
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                time.sleep(.05)
        else:
            raise SystemExit("The editor queue is locked. Try again.")
        try:
            file = folder/"queue.json"
            state = dict(inside={}, order=[], seen={}, played=0)
            if file.is_file():
                state.update(json.loads(file.read_text("utf8")))
            yield state
            state["seen"] = {k: t for k, t in state["seen"].items() if k in state["order"]}
            draft = folder/"queue.tmp"
            draft.write_text(json.dumps(state, indent=1), "utf8")
            os.replace(draft, file)
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def note(root, key, text, clone):
    """The plain queue file of each game, which storage.py and people read."""
    slug, task = key.split("/", 1)
    with open(root/f"cola_editores_{slug}.txt", "a", encoding="utf8", newline="\n") as file:
        file.write(f"{datetime.now():%Y-%m-%dT%H:%M:%S} {task} {text} ({clone})\n")


def decide(state, key, clones, seen, now, pid=0):
    """(turn, "") when it may open Unity, or (None, why not). Changes only `state`."""
    if seen["game"]:
        state["played"] = now
        return None, f"the user is playing {seen['game']}"
    if key in state["inside"]:
        state["inside"][key]["alive"] = now
        return state["inside"][key], ""
    if key not in state["order"]:
        state["order"].append(key)
    state["seen"][key] = now
    if now-state["played"] < REST:
        return None, "the user has just closed a game"
    busy = set(seen["editors"]) | {t["clone"] for t in state["inside"].values()}
    free = [c for c in clones if c.lower() not in busy]
    if not free:
        state["seen"][key] = 0          # waiting for its own clone, it holds nobody back
        return None, "in use: "+", ".join(clones) if clones else "every clone is reserved"
    room = (1 if seen["own"] else EDITORS)-len(busy)
    if room <= 0:
        return None, "open already: "+", ".join(sorted(busy))
    ahead = [k for k in state["order"][:state["order"].index(key)] if now-state["seen"].get(k, 0) <= SILENT]
    if len(ahead) >= room:
        return None, "first go "+", ".join(ahead)
    growing = sum(now-t["since"] < GROWING for t in state["inside"].values())
    third = len(busy) >= 2             # it only goes in when its own share is free as well
    if seen["free"]-NEEDS_GB*(growing+third) < FREE_GB:
        return None, f"only {seen['free']:.0f} GB of memory free"
    lanes = {t["lane"] for t in state["inside"].values()}
    state["order"].remove(key)
    state["inside"][key] = dict(clone=free[0].lower(), since=now, alive=now, pid=pid, lane=next((n for n in range(EDITORS) if n not in lanes), 0))
    return state["inside"][key], ""


def sweep(state, seen, now):
    """Take back the turns nobody uses. A turn with a program behind lasts as long as that program."""
    gone = []
    for key, turn in list(state["inside"].items()):
        if turn["clone"] in seen["editors"] or (turn["pid"] and look(turn["pid"])):
            turn["alive"] = now
        elif turn["pid"] or now-turn["alive"] > IDLE:
            gone.append((key, state["inside"].pop(key)))
    return gone


def clones(game, wanted=None):
    """The clones it may use, the warmest first. A new one only when the game has none."""
    base = game.parent/"_worktrees"
    free = lambda p: not (p/".git/unity-owner").exists()
    if wanted:
        return [wanted] if free(base/wanted) else []
    have = [p for p in base.glob(game.name+"-[2-5]") if (p/".git").is_dir()]
    warm = lambda p: (p/"Library").stat().st_mtime if (p/"Library").is_dir() else 0
    return [p.name for p in sorted(have, key=warm, reverse=True) if free(p)] if have else [game.name+"-2"]


def ask(game, task, wanted=None, pid=0):
    root, key, now = game.parent, f"{game.name}/{task}", time.time()
    seen = machine(root)
    with queue(root) as state:
        for old, turn in sweep(state, seen, now):
            note(root, old, "finished, no editor open", turn["clone"])
        inside = key in state["inside"]
        turn, why = decide(state, key, clones(game, wanted), seen, now, pid)
        if turn and not inside:
            note(root, key, "running", turn["clone"])
    return turn, why


def release(game, task, ok):
    key = f"{game.name}/{task}"
    with queue(game.parent) as state:
        turn = state["inside"].pop(key, None)
        if key in state["order"]:
            state["order"].remove(key)
        if turn:
            note(game.parent, key, "finished OK" if ok else "finished FAILED", turn["clone"])
    return turn


@contextmanager
def hold(game, task, wanted=None, every=20):
    """Wait for a turn, give the clone and its cores, and release it whatever happens."""
    said, ok = "", False
    try:
        while True:
            turn, why = ask(game, task, wanted, os.getpid())
            if turn:
                break
            if why != said:
                print("Waiting:", why, flush=True)
                said = why
            time.sleep(every)
        yield game.parent/"_worktrees"/turn["clone"], turn["lane"]
        ok = True
    finally:
        release(game, task, ok)


def show(root):
    with queue(root) as state:
        for key, turn in state["inside"].items():
            print(f"inside  {key} ({turn['clone']})")
        for key in state["order"]:
            print(f"waiting {key}"+("" if time.time()-state["seen"].get(key, 0) <= SILENT else " (not asking)"))
        if not state["inside"] and not state["order"]:
            print("nobody")


def main():
    argv = sys.argv[1:]
    cut = argv.index("--") if "--" in argv else len(argv)
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=["run", "ask", "done", "show", "order"])
    parser.add_argument("game", type=Path)
    parser.add_argument("tasks", nargs="*")
    parser.add_argument("--clone")
    args = parser.parse_args(argv[:cut])
    command, tasks = argv[cut+1:], args.tasks
    game = args.game.resolve()
    if not (game/"ProjectSettings/ProjectVersion.txt").is_file():
        parser.error(f"Not a Unity project: {game}")
    if len(tasks) != {"run": 1, "ask": 1, "done": 2, "show": 0}.get(args.what, len(tasks)):
        parser.error("Check the arguments")
    if args.what == "ask":
        turn, why = ask(game, tasks[0], args.clone)
        print(turn["clone"] if turn else why)
        return 0 if turn else 1
    if args.what == "done":
        release(game, tasks[0], tasks[1].lower() == "ok")
    elif args.what == "run":
        if not command:
            parser.error("Write the command after --")
        with hold(game, tasks[0], args.clone) as (clone, lane):
            code = hidden.run([a.replace("{clone}", str(clone)) for a in command], game, 4*3600, lane=lane,
                              stop=lambda: playing(game.parent))
            if code:
                raise SystemExit(code)
    elif args.what == "order":
        with queue(game.parent) as state:
            new = [k for k in dict.fromkeys(tasks) if k not in state["inside"]]
            state["order"] = new+[k for k in state["order"] if k not in new]
    if args.what in ("show", "order"):
        show(game.parent)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    sys.exit(main())
