"""From a commit to the user's hands, in one command.

    python deliver.py <game> <commit> fix|feature     build, one final test, install, Steam Deck
    python deliver.py <game> <commit> suite           every EditMode test, before publishing
    python deliver.py <game> --install 42             put a finished build in place, if the game was open

A fix adds 0.0001 to the version and a feature 0.0010. What the user opens, `Builds/latest`, changes only
after the final test passes. The game says how to test it in Tools/batch/playtest.json.
Exits with 0 done, 1 failed, 3 the build is good but the user has the game open, 75 the user opened another game.
"""
import argparse
from contextlib import contextmanager
import importlib.util
import json
import msvcrt
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import winreg
import xml.etree.ElementTree as xml

import hidden
import turn

SKILL = Path(__file__).resolve().parents[1]
STEP = {"fix": 1, "feature": 10}
BROKEN = re.compile(r"Asset import failed|error CS\d+|Shader error")
EXCEPTION = re.compile(r"^\s*(?:[\w.]+Exception\b|Crash!!!|Fatal error)", re.M)


class Failed(Exception):
    pass


def check(ok, message):
    if not ok:
        raise Failed(message)


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def git(repo, *args):
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, encoding="utf8", errors="replace")
    check(not done.returncode, f"git {args[0]}: {done.stderr.strip()[-300:]}")
    return done.stdout.strip()


class Game:
    def __init__(self, folder):
        self.folder, self.root, self.slug = folder, folder.parent, folder.name
        self.data, self.wiki = (folder.with_name(folder.name+s) for s in ("-data", "-wiki"))
        self.builds, self.logs = self.data/"Builds", self.data/"Logs"
        self.name = json.loads((self.wiki/"config.json").read_text("utf-8-sig"))["name"]
        self.publisher, self.storage = load(SKILL/"assets/publish_windows.py"), load(SKILL/"assets/storage.py")
        for path in (self.builds, self.logs):
            path.mkdir(parents=True, exist_ok=True)

    def unity(self, clone):
        version = re.search(r"m_EditorVersion: (\S+)", (clone/"ProjectSettings/ProjectVersion.txt").read_text("utf8"))[1]
        path = Path(os.environ.get("UNITY_EDITOR") or rf"C:\Program Files\Unity\Hub\Editor\{version}\Editor\Unity.exe")
        check(path.is_file(), f"Editor missing: {path}")
        return path

    def stop(self):
        return turn.playing(self.root)

    def next_number(self, kind):
        """Used numbers never come back, not even those of a build that failed."""
        file = self.data/"version.txt"
        used = [int(p.name) for p in self.builds.iterdir() if re.fullmatch(r"\d{4}", p.name)]
        number = max([0, *used, int(file.read_text()) if file.is_file() else 0])+STEP[kind]
        check(number <= 9999, "After 0.9999, decide how the version goes on")
        file.write_text(f"{number}\n")
        return number


@contextmanager
def alone(game):
    """One delivery of each game at a time."""
    with open(game.logs/"deliver.lock", "a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise Failed("Another delivery of this game is running") from None
        yield


@contextmanager
def synced(game, clone, sha):
    """The clone at that commit. What Unity rewrites meanwhile is kept as a patch, and the clone is left clean."""
    slot = re.fullmatch(re.escape(game.slug)+r"-([2-5])", clone.name)
    game.storage.preflight(game.folder, int(slot[1]) if slot else None)
    if not clone.exists():
        git(game.root, "clone", "--quiet", "--no-hardlinks", "--", str(game.folder), str(clone))
    check(not git(clone, "status", "--porcelain"), f"Somebody left changes in {clone}")
    git(game.folder, "cat-file", "-e", git(clone, "rev-parse", "HEAD"))       # a commit made only there would be lost
    git(clone, "fetch", "--quiet", "origin", "+refs/heads/*:refs/remotes/origin/*")
    git(clone, "checkout", "--quiet", "--detach", sha)
    try:
        yield
    finally:
        changed = git(clone, "status", "--porcelain")
        if changed:
            git(clone, "add", "--all")
            patch = game.logs/f"unity-changes-{sha[:12]}.patch"
            git(clone, "diff", "--cached", "--binary", f"--output={patch}")
            git(clone, "reset", "--quiet", "--hard")
            print(f"Unity changed {len(changed.splitlines())} files. If they belong in the game, commit them: {patch}")


def editor(game, clone, lane, log, *args):
    os.environ["DOTNET_PROCESSOR_COUNT"] = "4"
    code = hidden.run([game.unity(clone), "-batchmode", "-nographics", "-mute", "-job-worker-count", "3",
                       "-projectPath", clone, "-logFile", log, *args], clone, 4*3600, log, lane=lane, stop=game.stop)
    if code == hidden.STOPPED:
        raise SystemExit(code)
    text = log.read_text("utf8", "replace") if log.is_file() else ""
    found = BROKEN.search(text)
    check(not found, f"{found and text[found.start():].splitlines()[0][:200]}\nCheck {log}")
    return code


def build(game, sha, kind, wanted):
    with turn.hold(game.folder, f"delivery {sha[:8]}", wanted) as (clone, lane), synced(game, clone, sha):
        number = game.next_number(kind)
        print(f"Building 0.{number:04d} from {sha[:12]} in {clone.name}", flush=True)
        stage, log = game.builds/f".staging/{number:04d}", game.logs/f"build-{number:04d}.log"
        stage.mkdir(parents=True)
        try:
            exe = stage/(game.name+".exe")
            code = editor(game, clone, lane, log, "-buildWindows64Player", exe, "-quit")
            check(not code and exe.is_file(), f"Unity ended with {code}. Check {log}")
            if (clone/"Tools/batch/player").is_dir():
                shutil.copytree(clone/"Tools/batch/player", stage, dirs_exist_ok=True)
            code = game.publisher.publish(game.folder, number, sha[:12], stage, no_latest=True, version=f"0.{number:04d}")
            check(not code, "The build could not be archived")
        finally:
            shutil.rmtree(stage, ignore_errors=True)
    return number


@contextmanager
def registry(exe):
    """Unity keeps the window and the options of a game in the registry: leave the user's as they were."""
    info = exe.with_name(exe.stem+"_Data")/"app.info"
    lines = info.read_text("utf8").splitlines() if info.is_file() else []
    if len(lines) < 2 or not lines[0].strip() or not lines[1].strip():
        yield
        return
    place = rf"Software\{lines[0].strip()}\{lines[1].strip()}"

    def values():
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, place) as key:
                return {n: (v, t) for n, v, t in (winreg.EnumValue(key, i) for i in range(winreg.QueryInfoKey(key)[1]))}
        except FileNotFoundError:
            return None
    before = values()
    try:
        yield
    finally:
        after = values()
        if after is not None and after != before:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, place, 0, winreg.KEY_SET_VALUE) as key:
                for name in after.keys()-(before or {}).keys():
                    winreg.DeleteValue(key, name)
                for name, (value, kind) in (before or {}).items():
                    winreg.SetValueEx(key, name, 0, kind, value)
            if before is None:
                try:
                    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, place)
                except OSError:
                    pass        # it has other keys inside


def settings(game, sha):
    file = "Tools/batch/playtest.json"
    check(git(game.folder, "ls-tree", "--name-only", sha, file), f"That commit has no {file}. See references/delivery.md")
    how = json.loads(git(game.folder, "show", f"{sha}:{file}"))
    check(how.get("steps"), f"{file} has no steps")
    for step in how["steps"]:
        line = " ".join(step.get("run") or [*how.get("args", []), *step.get("args", [])])
        check("{saves}" in line, f"'{step['name']}' must receive {{saves}}, or it would use the player's own saves")
    return how


def playtest(game, how, number):
    """The final test, on the finished build and with saves of its own."""
    while turn.machine(game.root)["own"]:
        print("Waiting: the user is playing this game or another one made here", flush=True)
        time.sleep(60)
    exe = game.builds/f"{number:04d}"/(game.name+".exe")
    work, kept = game.data/"Playtest/run", game.data/"Playtest/saves"
    shutil.rmtree(work, ignore_errors=True)
    for step in how["steps"]:
        name, old = step["name"], step.get("saves") == "previous"
        saves = work/("previous" if old else "saves")
        if old and not saves.exists():
            if not kept.is_dir():
                print(f"  skipped: {name}, there is no earlier version yet")
                continue
            shutil.copytree(kept, saves)
        saves.mkdir(parents=True, exist_ok=True)
        log = work/(re.sub(r"\W+", "-", name)+".log")
        words = {"{saves}": saves, "{exe}": exe, "{log}": log, "{version}": f"0.{number:04d}", "{game}": game.folder}

        def fill(text):
            for word, value in words.items():
                text = text.replace(word, str(value))
            return text
        command = [fill(a) for a in step["run"]] if "run" in step else [
            exe, "-logFile", log, "-screen-fullscreen", "0", "-screen-width", "1280", "-screen-height", "800",
            *[fill(a) for a in [*how.get("args", []), *step.get("args", [])]]]
        with registry(exe):
            code = hidden.run(command, game.folder, step.get("seconds", 180), stop=game.stop)
        if code == hidden.STOPPED:
            raise SystemExit(code)
        text = log.read_text("utf8", "replace") if log.is_file() else ""
        found = EXCEPTION.search(text)
        check(not found, f"Final test, {name}: {found and text[found.start():].strip().splitlines()[0][:200]}\nCheck {log}")
        check(not code, f"Final test, {name}: "+("it did not finish in time" if code == hidden.TIMEOUT else f"ended with {code}")+f"\nCheck {log}")
        check("run" in step or text, f"Final test, {name}: the game wrote no log")
        check(fill(step.get("expect", "")) in text, f"Final test, {name}: '{fill(step.get('expect', ''))}' is not in {log}")
        check(any(p.is_file() and p.stat().st_size for p in saves.rglob(how.get("save", "*"))),
              f"Final test, {name}: nothing saved in {saves}")
        print(f"  passed: {name}", flush=True)
    if (work/"saves").is_dir():
        shutil.rmtree(kept, ignore_errors=True)
        shutil.copytree(work/"saves", kept)


def install(game, number):
    code = game.publisher.publish(game.folder, number)
    if code:
        print(f"0.{number:04d} is ready, but Builds/latest could not change. When the game is closed: --install {number}")
        return code
    kept = subprocess.run([sys.executable, "-B", str(SKILL/"assets/storage.py"), "after-build", "--game", str(game.folder)],
                          capture_output=True, encoding="utf8", errors="replace")
    if kept.returncode:
        print("Installed. Check the storage maintenance:", kept.stderr.strip()[-300:])
    return 0


def deck(game, how, number):
    """The `steam-deck` skill copies the game. A failure here never undoes what is already on the PC."""
    place = how.get("deck")
    if not place:
        return "not sent: playtest.json does not say that it can be played with a controller"
    homes = [SKILL.parent, *(Path.home()/h/"skills" for h in (".claude", ".codex", ".agents"))]
    script = next((p for p in (h/"steam-deck/scripts/deck.py" for h in homes) if p.is_file()), None)
    if not script:
        return "not sent: the steam-deck skill is not installed"
    if not re.fullmatch(r"~/[\w./ -]+", place) or ".." in place:
        return f"not sent: 'deck' is the folder of its saves there, such as ~/Games/saves, and not {place}"
    tool = load(script)
    host = tool.HOST_FILE.read_text().strip() if tool.HOST_FILE.is_file() else tool.PINNED
    here, copy = f'"$HOME/{place[2:]}"', f'"$HOME/Games/save-copies/{game.slug}-before-{number:04d}"'
    # A copy without files is not a copy. The first time there is nothing to copy yet.
    safe = (f'[ -e {here} ] || exit 0; mkdir -p "$HOME/Games/save-copies" && {{ [ -e {copy} ] || cp -a {here} {copy}; }} '
            f'&& diff -r {here} {copy} && [ -n "$(find {copy} -type f -size +0 | head -1)" ]')
    try:
        if tool.ssh(host, "true", capture_output=True, timeout=30).returncode:
            return "not sent: it is off or out of reach"
        if tool.ssh(host, safe, capture_output=True, timeout=300).returncode:
            return "not sent: its saves could not be copied first"
    except subprocess.TimeoutExpired:
        return "not sent: it does not answer"
    done = subprocess.run([sys.executable, "-B", str(script), game.slug, "--root", str(game.root), "--build",
                           str(game.builds/"latest"), "--apply"], capture_output=True, encoding="utf8", errors="replace")
    return "sent" if not done.returncode else "not sent: "+(done.stderr or done.stdout).strip()[-300:]


def suite(game, sha, wanted):
    stamp = f"{time.strftime('%Y%m%d-%H%M%S')}-{sha[:8]}"
    result, log = game.logs/f"suite-{stamp}.xml", game.logs/f"suite-{stamp}.log"
    with turn.hold(game.folder, f"suite {sha[:8]}", wanted) as (clone, lane), synced(game, clone, sha):
        code = editor(game, clone, lane, log, "-runTests", "-testPlatform", "EditMode", "-testResults", result)
        check(result.is_file(), f"Unity ended with {code} and no results. Check {log}")
        run = xml.parse(result).getroot()
        for case in run.iter("test-case"):
            if case.get("result") == "Failed":
                print("  failed:", case.get("fullname"))
        check(not code and run.get("result") == "Passed" and int(run.get("passed")), f"{run.get('failed')} failed. Check {result}")
    print(f"{run.get('passed')} passed at {sha[:12]}")


def deliver(game, sha, kind, wanted):
    how = settings(game, sha)
    number = build(game, sha, kind, wanted)
    try:
        playtest(game, how, number)
    except BaseException:
        # Out of the way, so that nothing can install it. Only the last one is kept.
        failed = game.builds/".failed"
        shutil.rmtree(failed, ignore_errors=True)
        failed.mkdir()
        (game.builds/f"{number:04d}").rename(failed/f"{number:04d}")
        print(f"0.{number:04d} is not installed. It is in {failed}", file=sys.stderr)
        raise
    code = install(game, number)
    if not code:
        print(f"Installed 0.{number:04d}: {game.builds/'latest'/(game.name+'.exe')}", flush=True)
        print("Steam Deck", deck(game, how, number))
    return code


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("game", type=Path)
    parser.add_argument("commit", nargs="?")
    parser.add_argument("kind", nargs="?", choices=[*STEP, "suite"])
    parser.add_argument("--install", type=int, metavar="NUMBER")
    parser.add_argument("--clone", help="Use this clone instead of the warmest free one")
    args = parser.parse_args(argv)
    if bool(args.install) == bool(args.kind) or (args.install and args.commit):
        parser.error("Give a commit and fix, feature or suite, or only --install NUMBER")
    try:
        game = Game(args.game.resolve())
        with alone(game):
            if args.install:
                return install(game, args.install)
            sha = git(game.folder, "rev-parse", "--verify", args.commit+"^{commit}")
            if args.kind == "suite":
                suite(game, sha, args.clone)
                return 0
            return deliver(game, sha, args.kind, args.clone)
    except (Failed, OSError, ValueError, KeyError) as error:
        print(f"FAILED: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    sys.exit(main())
