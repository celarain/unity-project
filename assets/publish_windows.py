"""Publish a verified player by card number. No Unity or Captures needed for recovery."""
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

GAME = Path(__file__).resolve().parents[2]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(stream):
    h = sha256()
    for part in iter(lambda: stream.read(1024 * 1024), b""):
        h.update(part)
    return h.hexdigest()


def read(path):
    return json.loads(path.read_text("utf-8-sig"))


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", "utf8")


def number(card):
    check(type(card) is int and 1 <= card <= 9999, "Expected card 0001..9999")
    return f"{card:04d}"


def package_name(name, rev):
    check(isinstance(rev, str) and re.fullmatch("[a-f0-9]{7,40}", rev), "Invalid revision")
    return f"{name}-{rev}-Windows.zip"


def check_path(path):
    check(path.resolve() == path, f"Unexpected link or junction: {path}")


def files(folder):
    check_path(folder)
    for path in folder.rglob("*"):
        check_path(path)
        if path.is_file():
            yield path.relative_to(folder).as_posix(), path


def verify_files(root, name, info, archive, latest=False):
    """The ZIP and the playable folder must have identical runtime files."""
    with archive.open("rb") as stream:
        check(digest(stream) == info["sha256"], f"ZIP checksum mismatch: {archive}")
    skip = {"BUILD.json", "FROM.txt" if latest else archive.name}
    entries = {key: p for key, p in files(root) if key not in skip}
    for key in (name+".exe", "UnityPlayer.dll", name+"_Data/globalgamemanagers"):
        check(key in entries and entries[key].stat().st_size, f"Missing or empty {key}")
    prefix = f"{name}-{info['revision']}/"
    with ZipFile(archive) as z:
        check(sorted(z.namelist()) == sorted(prefix+k for k in entries), f"File list mismatch: {root}")
        for key, path in entries.items():
            with path.open("rb") as raw, z.open(prefix+key) as packed:
                check(digest(raw) == digest(packed), f"File mismatch: {path}")


def verify(folder, name, card, latest=None):
    check_path(folder)
    info = read(folder/"BUILD.json")
    check(info["number"] == number(card), "Build number mismatch")
    archive = folder/package_name(name, info["revision"])
    verify_files(folder, name, info, archive)
    if latest is not None:
        check(read(latest/"BUILD.json") == info, "latest metadata mismatch")
        check((latest/"FROM.txt").read_text("utf8").strip() == str(folder), "latest origin mismatch")
        verify_files(latest, name, info, archive, latest=True)
    return info


def archive_player(folder, name, card, rev, player, package, version=None):
    """Stage next to the destination. Never overwrite another numbered delivery."""
    filename = package_name(name, rev)
    check(player.is_dir() and not folder.is_relative_to(player), "Invalid player directory")
    with tempfile.TemporaryDirectory(dir=folder.parent, prefix=".archive-") as tmp:
        stage = Path(tmp)/"player"
        stage.mkdir()
        for key, source in files(player):
            if any("DontShip" in p or "DoNotShip" in p for p in Path(key).parts):
                continue
            if source.suffix.lower() in (".pdb", ".binlog"):
                continue
            check(key.lower() not in ("from.txt", "build.json", filename.lower()), f"Reserved file: {key}")
            dest = stage/key
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, dest)
        archive = stage/filename
        if package is None:
            contents = sorted(files(stage))
            with ZipFile(archive, "x", ZIP_DEFLATED, compresslevel=5) as z:
                for key, path in contents:
                    z.write(path, f"{name}-{rev}/{key}")
        else:
            shutil.copy2(package, archive)
        with archive.open("rb") as stream:
            info = dict(number=number(card), revision=rev, sha256=digest(stream))
        if version:
            info["version"] = version
        write(stage/"BUILD.json", info)
        verify(stage, name, card)
        if folder.exists():
            check(verify(folder, name, card) == info, f"Number already in use: {folder}")
        else:
            stage.rename(folder)


def ensure_idle(exe):
    if os.name == "nt":
        from ctypes import wintypes as w
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        handle = kernel.CreateFileW
        handle.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, w.LPVOID, w.DWORD, w.DWORD, w.HANDLE]
        handle.restype = w.HANDLE
        # Exclusive read/write access fails for an image mapped by a running player.
        h = handle(str(exe), 0xC0000000, 0, None, 3, 0, None)
        if h == w.HANDLE(-1).value:
            raise OSError(f"{exe} is open or locked ({ctypes.get_last_error()})")
        kernel.CloseHandle(w.HANDLE(h))


def promote(folder, name, card, wiki):
    latest = folder.parent/"latest"
    manifest = wiki/"windows.json"
    previous = read(manifest) if manifest.exists() else {}
    info = verify(folder, name, card)
    archive = folder/package_name(name, info["revision"])
    check_path(latest)
    check_path(manifest)
    with tempfile.TemporaryDirectory(dir=folder.parent, prefix=".publish-") as tmp:
        stage = Path(tmp)/"player"
        shutil.copytree(folder, stage, ignore=lambda base, keys: [archive.name] if Path(base) == folder else [])
        (stage/"FROM.txt").write_text(str(folder)+"\n", "utf8")
        verify_files(stage, name, info, archive, latest=True)
        backup = Path(tmp+".previous")
        # A failed rollback must never leave the old copy inside a disposable folder.
        with tempfile.NamedTemporaryFile(dir=wiki, suffix=".tmp", delete=False) as file:
            pending = Path(file.name)
        try:
            write(pending, {**previous, **info})
            if latest.exists():
                ensure_idle(latest/(name+".exe"))
                # Only replace a managed copy. Never discard unknown files.
                old = read(latest/"BUILD.json")
                origin = folder.parent/number(int(old["number"]))
                verify(origin, name, int(old["number"]), latest)
                ensure_idle(latest/(name+".exe"))
                latest.rename(backup)
            try:
                stage.rename(latest)
                verify(folder, name, card, latest)
                pending.replace(manifest)
            except BaseException:
                if not stage.exists():
                    latest.rename(stage)
                if backup.exists():
                    backup.rename(latest)
                raise
            if backup.exists():
                try:
                    backup.rename(Path(tmp)/"previous")
                except OSError:
                    print(f"Previous copy retained: {backup}", file=sys.stderr)
        finally:
            pending.unlink(missing_ok=True)
    print(f"Latest: {latest/name}.exe (from {folder})")


def publish(game, card, rev=None, player=None, package=None, no_latest=False, verify_only=False, version=None):
    wiki = game.with_name(game.name+"-wiki")
    config = read(wiki/"config.json")
    name = config["name"]
    check(config["slug"] == game.name and re.fullmatch("[A-Za-z][A-Za-z0-9]{0,47}", name),
          "Project config mismatch")
    builds = game.with_name(game.name+"-data")/"Builds"
    folder = builds/number(card)
    check_path(builds)
    if verify_only:
        info = verify(folder, name, card, None if no_latest else builds/"latest")
        if not no_latest:
            current = read(wiki/"windows.json")
            check(all(current.get(k) == v for k,v in info.items()), "Wiki release mismatch")
        print(f"Verified {folder} {info['sha256']}")
        return 0
    lock = builds/".publish.lock"
    lock.mkdir()
    try:
        if player is not None:
            archive_player(folder, name, card, rev, player.resolve(), package, version)
        print(f"Build: {folder/(name+'.exe')}")
        if no_latest:
            print("Latest: skipped (--no-latest)")
        else:
            try:
                promote(folder, name, card, wiki)
            except Exception as exc:
                print(f"ERROR: Builds/latest not updated: {exc}. Check {folder} (exit 3).", file=sys.stderr)
                return 3
        return 0
    finally:
        lock.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--card", type=int)
    mode.add_argument("--latest-only", type=int, metavar="NUMBER")
    mode.add_argument("--verify", type=int, metavar="NUMBER")
    parser.add_argument("--player", type=Path)
    parser.add_argument("--revision")
    parser.add_argument("--no-latest", action="store_true", help="Numbered copy only")
    args = parser.parse_args()
    if args.card is not None:
        if not args.player or not args.revision:
            parser.error("--card requires --player and --revision")
        return publish(GAME, args.card, args.revision, args.player, no_latest=args.no_latest)
    if args.player or args.revision or (args.latest_only is not None and args.no_latest):
        parser.error("Unexpected player, revision or --no-latest")
    if args.verify is not None:
        return publish(GAME, args.verify, no_latest=args.no_latest, verify_only=True)
    return publish(GAME, args.latest_only)


if __name__ == "__main__":
    sys.exit(main())
