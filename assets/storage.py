"""Read-only inventory by default. Scope all writes to a verified local Unity workspace."""
import argparse
from contextlib import contextmanager
from datetime import datetime
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile

GB = 10**9
DAY = 86400
# Do not remove Library itself. It can contain project data, undo history, local
# package edits, assistant checkpoints and databases coupled to the artifact store.
CACHES = ("Bee", "ShaderCache", "BurstCache", "PlayerDataCache", "TempArtifacts", "il2cpp_cache")
DEFAULTS = dict(cache_hours=72, review_days=7, keep_builds=3, keep_archives=None, log_days=30, pins=[])


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    Path(f.name).replace(path)


def git(repo, *args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(repo), *args],
                                   encoding="utf8", errors="replace", stderr=subprocess.PIPE).strip()


def plain(path):
    st = path.lstat()
    return not (stat.S_ISLNK(st.st_mode) or
                getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def inside(root, path):
    check(path.is_absolute() and path.is_relative_to(root) and path != root, str(path))
    check(path.resolve(strict=True) == path and plain(path), f"Unexpected link: {path}")
    return path


def measure(path, tally=None):
    """Return logical bytes, last write and number of links or inaccessible entries."""
    total, last, skipped = 0, 0, 0
    pending = [path]
    while pending:
        p = pending.pop()
        try:
            if not plain(p):
                skipped += 1
                continue
            # Git status briefly creates index.lock, changing only the directory
            # timestamp. Use the actual index, refs, reflogs and file writes.
            if ".git" not in p.parts and not (tally is not None and p == path/"Library"):
                last = max(last, os.stat(p).st_mtime)
            if tally is not None:
                parts = p.relative_to(path).parts
                under_library = bool(parts and parts[0] == "Library")
                under_cache = under_library and len(parts) > 1 and parts[1] in CACHES
            with os.scandir(p) as items:
                for entry in items:
                    st = entry.stat(follow_symlinks=False)
                    if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                        skipped += 1
                    elif stat.S_ISDIR(st.st_mode):
                        pending.append(Path(entry.path))
                    elif stat.S_ISREG(st.st_mode):
                        if tally is not None and under_library:
                            tally[0] += st.st_size
                            if under_cache:
                                tally[1] += st.st_size
                        total += st.st_size
                        last = max(last, st.st_mtime)
                    else:
                        skipped += 1
        except OSError:
            skipped += 1
    return total, last, skipped


def pressure(free):
    return "critical" if free < 25*GB else "low" if free < 50*GB else "watch" if free < 100*GB else "normal"


def processes():
    if os.name == "nt":
        command = ("$ErrorActionPreference='Stop';[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
                   "Get-CimInstance Win32_Process | Where-Object {$_.ProcessId -ne $PID} | ForEach-Object {"
                   "if($_.Name -match '^(Unity|UnityShaderCompiler|bee_backend|UnityPackageManager)\\.exe$')"
                   "{'UNITY_ACTIVE'}; $_.CommandLine}")
        return subprocess.check_output(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                                       encoding="utf8", errors="replace", timeout=30).lower().replace("\\", "/")
    return subprocess.check_output(["ps", "-eo", "args"], text=True).replace("\\", "/").lower()


def busy(path, commands):
    if "unity_active" in commands.splitlines() or re.search(r"/(?:editor|macos)/unity(?:\s|$)", commands, re.M):
        return True
    return (path.as_posix().lower() in commands or (path/"Temp/UnityLockfile").exists()
            or (path/".git/index.lock").exists() or (path/"Temp/__Backupscenes").exists())


def git_state(path):
    status = git(path, "status", "--porcelain", "--untracked-files=normal")
    return dict(changes=len(status.splitlines()), stashes=len(git(path, "stash", "list").splitlines()),
                local=int(git(path, "rev-list", "--count", "HEAD", "--branches", "--not", "--remotes")),
                revision=git(path, "rev-parse", "--short", "HEAD"),
                branches=len(git(path, "branch", "--format=%(refname)").splitlines()))


def workspace(game):
    game = game.absolute()
    check(game.resolve(strict=True) == game and (game/"ProjectSettings/ProjectVersion.txt").is_file(), game)
    wiki, data = (game.with_name(game.name+s) for s in ("-wiki", "-data"))
    for path in (wiki, data, data/"Builds", data/"Logs"):
        inside(game.parent, path)
    cfg = read(wiki/"config.json")
    check(cfg["slug"] == game.name and re.fullmatch(r"[a-z][a-z0-9-]*", game.name), "Wrong project")
    policy = dict(DEFAULTS)
    if (game/"Tools/batch/storage.json").is_file():
        policy.update(read(game/"Tools/batch/storage.json"))
    for key in ("cache_hours", "review_days", "keep_builds", "log_days"):
        check(type(policy[key]) is int and policy[key] >= 1, key)
    check(policy["keep_archives"] is None or (type(policy["keep_archives"]) is int and policy["keep_archives"] >= 0),
          "keep_archives")
    check(isinstance(policy["pins"], list) and all(isinstance(n, str) and re.fullmatch("[0-9]{4}", n)
          for n in policy["pins"]), "Use a list of four-digit strings for pins")
    return wiki, data, cfg, policy


def profile_root():
    return Path(os.environ.get("LOCALAPPDATA", Path.home()/".local/state"))


def audit_folder(game, shared):
    if not shared:
        return game.with_name(game.name+"-data")/"Logs"
    # Cross-project inventory stays local to the operator, outside the game and wiki.
    home = profile_root()
    key = sha256(os.path.normcase(str(game.parent)).encode()).hexdigest()[:16]
    return home/"unity-project"/"storage"/key


def local_origin(path, project):
    try:
        origin = Path(git(path, "remote", "get-url", "origin"))
        return origin.is_absolute() and origin.resolve(strict=True) == project
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def project_of(path):
    # Slugs may contain hyphens. Exclude unrelated folders and real linked Git worktrees.
    candidates = [p for p in path.parent.parent.iterdir() if path.name.startswith(p.name+"-")
                  and (p/"ProjectSettings/ProjectVersion.txt").is_file()]
    if candidates:
        return max(candidates, key=lambda p: len(p.name))


QUEUE_DONE = re.compile(r"terminado|finished|complete|released|libre|sale\b", re.I)
QUEUE_OPEN = re.compile(r"en curso|running|in progress", re.I)


def open_turns(game):
    """Open editor turns as (clone, line). A turn opens with a line such as
    "<time> ceo 0012 tests en curso (game-2)" and closes with a later line of
    the same task that says it is done. Several clones may be busy at once.
    An untagged open turn, or a last line that neither opens nor closes one,
    keeps every clone busy."""
    queue = game.parent/f"cola_editores_{game.name}.txt"
    if not queue.is_file():
        return []
    lines = [l.strip() for l in queue.read_text("utf-8-sig", errors="replace").splitlines() if l.strip()]
    tag = re.compile(r"\(?\b(" + re.escape(game.name) + r"-\d+)\b\)?", re.I)
    turns = {}
    for i, line in enumerate(lines[-400:]):
        body = re.sub(r"^\d{4}-\d\d-\d\dT\S+\s+", "", line)
        done, opened = QUEUE_DONE.search(body), QUEUE_OPEN.search(body)
        if not done and not opened:
            if i == len(lines[-400:]) - 1:
                turns[body.lower()] = ("", line[:120])
            continue
        cut = done or opened
        key = re.sub(r"\s+", " ", tag.sub("", body[:cut.start()])).strip().lower()
        if done:
            turns.pop(key, None)
        else:
            m = tag.search(body)
            turns[key] = (m.group(1).lower() if m else "", line[:120])
    return list(turns.values())


def last_queue(game, path):
    """The open turn that blocks a clone, or any open turn for the game itself."""
    turns = open_turns(game)
    if Path(path) == Path(game):
        return turns[-1][1] if turns else ""
    for clone, line in reversed(turns):
        if not clone or clone == Path(path).name.lower():
            return line
    return ""


def cache_dirs(path):
    library = path/"Library"
    return [library/k for k in CACHES if (library/k).is_dir()]


def inspect_clone(path, project, commands, policy):
    library = path/"Library"
    owner = last_queue(project, path)
    marker = path/".git/unity-owner"
    if marker.is_file():
        owner = marker.read_text("utf8").strip()[:80] or "reserved"
    row = dict(name=path.name, project=project.name, owner=owner, reasons=[], cache=0, library=0,
               last=0, total=0, changes=0, stashes=0, local=0, branches=0, revision="", links=0)
    if not plain(path) or not (path/".git").is_dir() or not plain(path/".git"):
        row["reasons"].append("linked")
        return row
    if not (path/"ProjectSettings/ProjectVersion.txt").is_file() or not local_origin(path, project):
        row["reasons"].append("unknown")
        return row
    tally = [0, 0]
    row["total"], last, row["links"] = measure(path, tally)
    row["library"], row["cache"] = tally
    if owner or busy(path, commands):
        row["reasons"].append("active")
    if library.exists() and (not plain(library) or any(measure(p)[2] for p in cache_dirs(path))):
        row["reasons"].append("linked")
    try:
        row.update(git_state(path))
        if git(path, "ls-files", "Library"):
            row["reasons"].append("tracked")
    except (OSError, ValueError, subprocess.SubprocessError):
        row["reasons"].append("unknown")
    row["last"] = int(last)
    if time.time()-last < policy["cache_hours"]*3600:
        row["reasons"].append("recent")
    return row


def clones(game, shared, commands, policy):
    root = game.parent/"_worktrees"
    if not root.is_dir():
        return []
    inside(game.parent, root)
    rows = []
    for path in sorted(root.iterdir()):
        if not path.is_dir() or not re.fullmatch(r"[a-z][a-z0-9-]*-[A-Za-z0-9_]+", path.name):
            continue
        project = project_of(path)
        if project is None or (not shared and game != project):
            continue
        rows.append(inspect_clone(path, project, commands, policy))
    for group in {r["project"] for r in rows}:
        used = [r for r in rows if r["project"] == group and r["library"]]
        if used:
            max(used, key=lambda r: r["last"])["reasons"].append("primary")
    for row in rows:
        row["eligible"] = row["cache"] if not row["reasons"] else 0
        row["review"] = bool(row["last"] and time.time()-row["last"] >= policy["review_days"]*DAY
                             and not any((row["reasons"], row["changes"], row["stashes"],
                                          row["local"], row["links"], row["branches"] != 1)))
    return rows


def checked_cache(path, policy):
    size, last, skipped = measure(path)
    check(not skipped and time.time()-last >= policy["cache_hours"]*3600, f"Unsafe or recent: {path}")
    for base, dirs, names in os.walk(path, followlinks=False):
        for item in dirs + names:
            p = Path(base)/item
            check(plain(p) and item not in (".git", ".keep"), f"Protected: {p}")
    return size


def remove_cache(root, row, policy):
    path = inside(root, root/row["name"])
    check(path.parent == root and row["eligible"] and (path/".git").is_dir(), path)
    library = inside(path, path/"Library")
    check(not git(path, "ls-files", "Library"), "Tracked Library")
    candidates = []
    for p in cache_dirs(path):
        inside(library, p)
        check(p.parent == library and p.name in CACHES, p)
        candidates.append((p, checked_cache(p, policy)))
    check(sum(n for _, n in candidates) == row["eligible"], "Changed since inspection")
    project = project_of(path)
    check(project and local_origin(path, project) and not last_queue(project, path) and not busy(path, processes())
          and not (path/".git/unity-owner").exists(), "Workspace in use")
    check(not git(path, "ls-files", "Library"), "Tracked Library")
    for p, size in candidates:
        inside(library, p)
        check(checked_cache(p, policy) == size, "Cache changed")
        shutil.rmtree(p)
    return sum(size for _, size in candidates)


def rotate(logs, days, apply):
    saved = 0
    for p in logs.rglob("*.log"):
        if not plain(p) or p.resolve() != p or not p.is_file():
            continue
        st = p.stat()
        target = p.with_suffix(".log.gz")
        if st.st_nlink != 1 or target.exists() or time.time()-st.st_mtime < days*DAY:
            continue
        if apply:
            with p.open("rb") as src, gzip.open(target, "xb", compresslevel=5) as out:
                shutil.copyfileobj(src, out)
            with p.open("rb") as src, gzip.open(target, "rb") as dst:
                while True:
                    part = src.read(1048576)
                    check(part == dst.read(1048576), f"Compressed log mismatch: {p}")
                    if not part:
                        break
            now = p.stat()
            if target.stat().st_size >= st.st_size or (now.st_size, now.st_mtime_ns, now.st_ino) != (st.st_size, st.st_mtime_ns, st.st_ino):
                target.unlink()
                continue
            saved += st.st_size-target.stat().st_size
            p.unlink()
    return saved


def releases(wiki, depot, cfg, policy):
    numbers = [p for p in depot.iterdir() if re.fullmatch("[0-9]{4}", p.name) and p.is_dir()
               and plain(p) and (p/"BUILD.json").is_file() and plain(p/"BUILD.json")]
    numbers.sort(key=lambda p: (p/"BUILD.json").stat().st_mtime_ns, reverse=True)
    protected = {p.name for p in numbers[:policy["keep_builds"]]} | set(policy["pins"])
    current = wiki/"windows.json"
    if current.is_file():
        protected.add(read(current).get("number"))
    latest = depot/"latest"
    if latest.exists():
        inside(depot, latest)
        protected.add(read(latest/"BUILD.json")["number"])
        protected.add(Path((latest/"FROM.txt").read_text("utf8").strip()).name)
    rows, older = [], 0
    for p in numbers:
        info = read(p/"BUILD.json")
        zipped = p/f"{cfg['name']}-{info['revision']}-Windows.zip"
        if not re.fullmatch("[0-9a-f]{7,40}", str(info["revision"])) or not zipped.is_file():
            continue
        size, _, links = measure(p)
        archived = not (p/(cfg["name"]+".exe")).is_file()
        keep = bool(p.name in protected or (p/".keep").exists() or links)
        older += not keep
        drop = not keep and policy["keep_archives"] is not None and older > policy["keep_archives"]
        rows.append(dict(number=p.name, total=size, archived=archived, keep=keep, drop=drop,
                         eligible=size if drop else 0 if keep or archived else max(0, size-zipped.stat().st_size-(p/"BUILD.json").stat().st_size)))
    return rows


def change_release(depot, name, num, restore):
    """Swap on the same volume only after checking every ZIP member and the complete player."""
    from publish_windows import verify, package_name, ensure_idle, digest
    check(re.fullmatch(r"[0-9]{4}", num), "Invalid build number")
    folder = inside(depot, depot/num)
    info = read(inside(folder, folder/"BUILD.json"))
    archive = inside(folder, folder/package_name(name, info["revision"]))
    check(info["number"] == num, "Build number mismatch")
    with archive.open("rb") as stream:
        check(digest(stream) == info["sha256"], "Damaged archive")
    if restore:
        check(set(folder.iterdir()) == {archive, folder/"BUILD.json"}, "Unexpected files")
    else:
        verify(folder, name, int(num))
        ensure_idle(folder/(name+".exe"))
    with tempfile.TemporaryDirectory(dir=depot, prefix=".storage-") as tmp:
        staged = Path(tmp)/num
        staged.mkdir()
        shutil.copy2(archive, staged/archive.name)
        shutil.copy2(folder/"BUILD.json", staged/"BUILD.json")
        with (staged/archive.name).open("rb") as stream:
            check(digest(stream) == info["sha256"], "Copy failed")
        if restore:
            prefix = f"{name}-{info['revision']}/"
            with ZipFile(archive) as z:
                for key in z.namelist():
                    parts = key.removeprefix(prefix).split("/")
                    check(key.startswith(prefix) and all(t not in ("", ".", "..") and "\\" not in t
                          and ":" not in t and not Path(t).is_reserved() for t in parts), key)
                    out = staged.joinpath(*parts)
                    check(out.resolve().is_relative_to(staged), key)
                    out.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(key) as src, out.open("xb") as dst:
                        shutil.copyfileobj(src, dst)
            verify(staged, name, int(num))
        old = Path(tmp+".previous")
        folder.rename(old)
        try:
            staged.rename(folder)
        except BaseException:
            old.rename(folder)
            raise
        old.rename(Path(tmp)/"previous")


def drop_release(depot, name, num):
    """Remove an older build, ZIP included. Only what the publisher wrote: with any other file inside it stays."""
    from publish_windows import verify, package_name, ensure_idle
    check(re.fullmatch(r"[0-9]{4}", num), "Invalid build number")
    folder = inside(depot, depot/num)
    if (folder/(name+".exe")).is_file():
        verify(folder, name, int(num))
        ensure_idle(folder/(name+".exe"))
    else:
        info = read(inside(folder, folder/"BUILD.json"))
        check(info["number"] == num and {p.name for p in folder.iterdir()}
              == {"BUILD.json", package_name(name, info["revision"])}, "Unexpected files")
    with tempfile.TemporaryDirectory(dir=depot, prefix=".storage-") as tmp:
        folder.rename(Path(tmp)/num)


def disk(root):
    usage = shutil.disk_usage(root)
    return dict(total=usage.total, free=usage.free, state=pressure(usage.free))


def project_sizes(game, shared):
    items = []
    for root in sorted(game.parent.iterdir()) if shared else [game]:
        if not plain(root) or not (root/"ProjectSettings/ProjectVersion.txt").is_file():
            continue
        item = dict(name=root.name, source=measure(root)[0])
        for kind in ("data", "wiki"):
            sibling = root.with_name(root.name+"-"+kind)
            item[kind] = measure(sibling)[0] if sibling.is_dir() else 0
        items.append(item)
    return items


def report(game, shared=False):
    wiki, data, cfg, policy = workspace(game)
    rows = clones(game, shared, processes(), policy)
    components = {}
    for key in ["Builds", "Captures", "Logs"]:
        components[key] = measure(data/key)[0]
    for key in ["img", ".git"]:
        components[key] = measure(wiki/key)[0]
    for key, repo in (("wiki", wiki), ("game", game)):
        components["git_"+key] = measure(repo/".git")[0]
    items = project_sizes(game, shared)
    for project in items:
        project["clones"] = sum(r["total"] for r in rows if r["project"] == project["name"])
    history = audit_folder(game, shared)/"storage-history.json"
    return dict(updated=datetime.now().isoformat(timespec="seconds"), disk=disk(game),
                project=game.name, parts=components, clones=rows, shared=shared, projects=items,
                builds=releases(wiki, data/"Builds", cfg, policy),
                history=read(history) if history.is_file() else [], policy=policy)


def describe(info):
    space = info["disk"]
    print(f'{space["free"]/GB:.2f} GB free / {space["total"]/GB:.2f} GB · {space["state"]}')
    for r in info["clones"]:
        print(r["name"], r["total"], "library", r["library"], "recoverable", r["eligible"],
              "changes", r["changes"], "stash", r["stashes"], "local", r["local"], r["reasons"])
    print("Recoverable bytes", sum(r["eligible"] for r in info["clones"] + info["builds"]))


@contextmanager
def lock(path):
    path.mkdir()
    try:
        yield
    finally:
        path.rmdir()


def maintain(game, info, selected, restore=None, after_build=False):
    wiki, data, cfg, policy = workspace(game)
    depot = data/"Builds"
    root = game.parent/"_worktrees"
    history = audit_folder(game, info.get("shared", False))/"storage-history.json"
    commands = processes()
    # After a build, other editors may still run in their own clones.
    running = busy(game, commands.replace(game.as_posix().lower(), "SELF"))
    check(after_build or not running, "Unity or this project is running")
    check(after_build or not last_queue(game, game), "Editor queue occupied")
    actions = []
    with lock(depot/".publish.lock"):
        if restore:
            check(not selected, "Restore separately")
            change_release(depot, cfg["name"], restore, True)
            actions.append(["restore", restore, 0])
        else:
            if selected:
                available = {r["name"] for r in info["clones"] if r["eligible"]}
                check(set(selected) <= available, "Protected, missing or active clone")
            for row in info["clones"]:
                if selected and row["name"] not in selected:
                    continue
                if not after_build and row["eligible"] and (selected or row["project"] == game.name):
                    saved = remove_cache(root, row, policy)
                    actions.append(["cache", row["name"], saved])
            if not selected:
                saved = rotate(data/"Logs", policy["log_days"], True)
                if saved:
                    actions.append(["logs", game.name, saved])
                for b in releases(wiki, depot, cfg, policy):
                    if b["drop"]:
                        drop_release(depot, cfg["name"], b["number"])
                        actions.append(["remove", b["number"], b["eligible"]])
                    elif b["eligible"]:
                        change_release(depot, cfg["name"], b["number"], False)
                        actions.append(["archive", b["number"], b["eligible"]])
                for repo in (() if after_build else (game, wiki)):
                    if (repo/".git").is_dir():
                        git(repo, "maintenance", "run", "--task=commit-graph")
        if actions:
            log = read(history) if history.is_file() else []
            log.append(dict(at=datetime.now().isoformat(timespec="seconds"), actions=actions))
            save(history, log[-100:])
    return actions


def preferred(game):
    candidates = []
    empty = []
    for i in range(2, 6):
        path = game.parent/"_worktrees"/f"{game.name}-{i}"
        if not os.path.lexists(path):
            empty.append(i)
        if path.is_dir() and plain(path) and (path/".git").is_dir() and plain(path/".git"):
            if busy(path, "") or (path/".git/unity-owner").exists() or not local_origin(path, game):
                continue
            lib = path/"Library"
            tracked = [path/".git/index", lib/"SourceAssetDB", lib/"ArtifactDB"]
            stamp = max([p.stat().st_mtime for p in tracked if p.is_file()] or [path.stat().st_mtime])
            clean = not git(path, "status", "--porcelain")
            current = git(path, "rev-parse", "HEAD") == git(game, "rev-parse", "HEAD")
            candidates.append((clean, current, lib.is_dir(), stamp, i))
    if candidates:
        return max(candidates)[-1]
    check(empty, "No available editor slot")
    return empty[0]


def preflight(game, slot=None):
    wiki, data, _, _ = workspace(game)
    space = disk(game)
    if space["state"] != "normal":
        print(f'Storage {space["state"]}: {space["free"]/GB:.1f} GB free', file=sys.stderr)
        check(space["state"] != "critical", "Under 25 GB. Run storage.py clean before a heavy build.")
        if space["state"] == "low" and slot:
            check((game.parent/"_worktrees"/f"{game.name}-{slot}").is_dir(),
                  "Under 50 GB. Reuse an existing editor clone.")
    if slot:
        target = game.parent/"_worktrees"/f"{game.name}-{slot}"
        if os.path.lexists(target.parent):
            inside(game.parent, target.parent)
        if os.path.lexists(target):
            inside(game.parent, target)
            check((target/".git").is_dir() and plain(target/".git") and local_origin(target, game)
                  and not (target/".git/unity-owner").exists() and not busy(target, ""),
                  "Linked, foreign or reserved clone")
        elif slot != preferred(game):
            print(f"Additional editor slot {slot}. Prefer slot {preferred(game)}.", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["audit", "clean", "restore", "preflight", "slot", "after-build"])
    parser.add_argument("--slot", choices=range(2, 6), type=int)
    parser.add_argument("--game", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--shared", action="store_true", help="Include other local projects in the report")
    parser.add_argument("--cache", action="append", default=[], help="Limit cleanup to this clone's caches")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--number")
    parser.add_argument("--report", action="store_true", help="Save a private JSON report")
    args = parser.parse_args()
    game = args.game.absolute()
    wiki, data, cfg, policy = workspace(game)
    if args.command == "slot":
        print(preferred(game))
        return
    if args.command == "preflight":
        preflight(game, args.slot)
        return
    if args.command == "after-build":
        maintain(game, {"clones":[]}, [], after_build=True)
        save(audit_folder(game, False)/"storage.json", report(game))
        return
    check((args.command == "restore") == bool(args.number), "Use restore --number NNNN")
    check(not args.apply or args.command in ("clean", "restore"), "Use clean or restore")
    check(not args.shared or args.command == "audit" or (args.command == "clean" and args.cache),
          "Shared maintenance requires a named --cache")
    check(not args.cache or args.command == "clean", "Use clean --cache")
    info = report(game, args.shared)
    describe(info)
    if args.apply:
        actions = maintain(game, info, args.cache, restore=args.number)
        print("Maintenance:", actions)
        info = report(game, args.shared)
        describe(info)
    if args.report or args.apply:
        target = audit_folder(game, args.shared)/"storage.json"
        save(target, info)
        print("Private report:", target)


if __name__ == "__main__":
    main()
