"""Verify journal copies before emptying or retiring explicit, finished capture folders."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import stat
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
KEEP = "NO-VACIAR.txt"  # A folder that holds this file is never emptied or removed.
MEDIA = set(".png .jpg .jpeg .webp .gif .bmp .tga .tif .tiff .exr .hdr .mp4 .mov .mkv .webm .avi "
            ".wav .ogg .mp3 .flac".split())
BINARY = {".dll", ".pdb", ".exe"}
SOURCE = set(".cs .py .ps1 .sh .bat .js .ts .csproj .props .targets .asmdef .shader .hlsl .compute .patch .diff "
             ".md .txt .csv .tsv .jsonl .json .xml .html .reg .sav .trx".split())
OUTPUT = re.compile(r"(?:out|obj|bin)(?:[A-Z0-9_.-].*)?|obj[a-z]-.*|clases-.*")
GENERATED = re.compile(r".*\.(?:deps|runtimeconfig|runtimeconfig\.dev|sourcelink)\.json|project\.assets\.json|"
                       r".*\.nuget\..*|.*\.csproj\.\w+\.txt|.*\.AssemblyInfo\.cs|.*AssemblyAttributes\.cs|.*\.g\.cs")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def ordinary(path):
    item = path.lstat()
    require(not (getattr(item, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
            and not stat.S_ISLNK(item.st_mode), f"link or junction: {path}")
    return item


def tree_size(folder):
    ordinary(folder)
    size = 0
    for child in folder.iterdir():
        item = ordinary(child)
        if stat.S_ISDIR(item.st_mode):
            require(child.name not in (".git", "Builds"), f"unexpected directory: {child}")
            require(not (child/KEEP).exists(), f"kept folder: {child}")
            size += tree_size(child)
        else:
            require(stat.S_ISREG(item.st_mode) and child.suffix.lower() not in
                    (".exe", ".dll", ".zip", ".msi", ".unity", ".blend", ".psd"),
                    f"unexpected file: {child}")
            size += item.st_size
    return size


def link(item):
    return stat.S_ISLNK(item.st_mode) or bool(getattr(item, "st_file_attributes", 0)
                                              & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def walk(folder):
    """Files below folder. Links are never followed and kept folders are left out."""
    if (folder/KEEP).exists():
        return
    for child in sorted(folder.iterdir()):
        try:
            item = child.lstat()
        except FileNotFoundError:
            continue  # Windows cannot reach names that end in a dot.
        if link(item):
            continue
        if stat.S_ISDIR(item.st_mode):
            if child.name != ".git":
                yield from walk(child)
        elif stat.S_ISREG(item.st_mode):
            yield child, item


def spare(folder):
    """What a finished card no longer needs: media, compiled output and copies of the game."""
    files = list(walk(folder))
    games = {p.parent for p, _ in files if p.name.lower() == "unityplayer.dll"}
    built = set()
    for p, _ in files:
        if p.suffix.lower() in BINARY | {".trx"} or p.name == "project.assets.json":
            built.update(d for d in p.relative_to(folder).parents if OUTPUT.fullmatch(d.name))
    for p, item in files:
        kind, above = p.suffix.lower(), p.relative_to(folder).parents
        if kind in MEDIA | BINARY:
            yield p, item
        elif any(d.name.endswith("_Data") and (folder/d).parent in games
                 or d.name in ("MonoBleedingEdge", "D3D12") and (folder/d).parent in games for d in above):
            yield p, item
        elif any(d in built for d in above) and (kind not in SOURCE or GENERATED.fullmatch(p.name)):
            yield p, item
        elif kind == ".xml" and p.with_suffix(".dll").exists():
            yield p, item


def lighten_tree(folder, apply=False, older=0, skip=lambda path: False):
    """Return (files, bytes, failures). A file in use stays and is counted as a failure."""
    now, count, size, failed, parents = time.time(), 0, 0, [], set()
    for p, item in list(spare(folder)):
        if skip(p) or older and now-max(item.st_mtime, item.st_ctime) < older*3600:
            continue
        if apply:
            try:
                try:
                    p.unlink()
                except PermissionError:
                    p.chmod(stat.S_IWRITE)
                    p.unlink()
            except OSError as error:
                failed.append(f"{p}: {error.strerror}")
                continue
            parents.add(p.parent)
        count, size = count+1, size+item.st_size
    for parent in sorted(parents, key=lambda d: -len(d.parts)):
        while parent != folder:
            try:
                parent.rmdir()
            except OSError:
                break
            parent = parent.parent
    return count, size, failed


def validate(card, folder, pages):
    """The journal holds every proof, unchanged, and nothing served still points to Captures."""
    n = folder.name[:4]
    require(card and card["state"] in ("review", "closed"), "unknown or active card")
    require(card.get("proofs"), "no journal evidence")
    detail = pages[f"journal/cards/{n}.html"]
    for path in card["proofs"] + card.get("captures", []):
        match = re.fullmatch(r"img/[0-9]{4,}-([a-f0-9]{20,64})\.[a-z0-9]+", path)
        require(match and path.encode() in detail, f"unlinked evidence: {path}")
        copy = ROOT/path
        require(copy.resolve(strict=True) == copy and copy.stat().st_size, f"invalid evidence: {copy}")
        digest = hashlib.sha256()
        with copy.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        if re.fullmatch(r"[a-f0-9]{12}4[a-f0-9]{3}[89ab][a-f0-9]{15}", match[1]):
            # Early journals used random UUIDs. Check these copies against the committed evidence.
            tracked = subprocess.check_output(["git", "show", "HEAD:"+path], cwd=ROOT)
            if copy.suffix in (".txt", ".xml"):
                require(copy.read_bytes().replace(b"\r\n", b"\n") == tracked.replace(b"\r\n", b"\n"),
                        f"changed legacy report: {path}")
            else:
                require(digest.digest() == hashlib.sha256(tracked).digest(), f"changed legacy evidence: {path}")
        else:
            require(digest.hexdigest().startswith(match[1]), f"changed evidence: {copy}")
    unsafe = re.compile(rb'''(?:href|src)=["'][^"']*captures[/\\]''' + n.encode() + rb'''(?:[/\\?#"'])''', re.I)
    require(not any(unsafe.search(body) for key, body in pages.items() if key.endswith(".html")),
            f"live links still use Captures/{n}")
    require(folder.resolve(strict=True) == folder, f"path changed: {folder}")
    ordinary(folder)


def clean(numbers, apply=False, lighten=False):
    from wiki_server import pages
    slug = json.loads((ROOT/"config.json").read_text("utf8"))["slug"]
    require(re.fullmatch(r"[a-z][a-z0-9-]*", slug) and ROOT.name == slug+"-wiki", "wrong project")
    base = ROOT.with_name(slug+"-data")/"Captures"
    if not base.exists():
        return 0
    require(base.resolve(strict=True) == base, "redirected Captures")
    ordinary(base)
    require(all(type(i) is int and 1 <= i <= 9999 for i in numbers), "invalid card")
    lock = ROOT/"cards.lock"
    lock.touch(exist_ok=False)
    try:
        db = json.loads((ROOT/"cards.json").read_text("utf8"))
        cards = {c["id"]: c for c in db["cards"]}
        rendered = pages()
        plan = []
        for i in sorted(set(numbers)):
            folders = [base/f"{i:04d}"]
            if lighten:
                folders += sorted(p for p in base.glob(f"{i:04d}[a-z]") if p.is_dir())
            for folder in folders:
                if not folder.exists() and not folder.is_symlink():
                    continue
                validate(cards.get(i), folder, rendered)
                if not lighten:
                    require(not (folder/KEEP).exists(), f"kept folder: {folder}")
                plan.append((folder, 0 if lighten else tree_size(folder)))
        if lighten:
            total = 0
            for folder, _ in plan:
                count, size, failed = lighten_tree(folder, apply)
                total += size
                print("Emptied" if apply else "Checked", folder, count, "files", size, "bytes")
                for line in failed:
                    print("Kept, in use:", line)
            print(f"{len(plan)} folders, {total} bytes")
            return len(plan)
        for folder, size in plan:
            if apply:
                require(folder.resolve(strict=True) == folder and folder.parent == base
                        and tree_size(folder) == size, f"changed during verification: {folder}")
                shutil.rmtree(folder)
            print("Removed" if apply else "Checked", folder, size)
        print(f"{len(plan)} folders, {sum(size for _, size in plan)} bytes")
        return len(plan)
    finally:
        lock.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cards", type=int, nargs="+", help="Finished cards only")
    parser.add_argument("--apply", action="store_true", help="Remove verified temporary folders")
    parser.add_argument("--lighten", action="store_true",
                        help="Remove only media, compiled output and game copies. Keep scripts, text and saves")
    args = parser.parse_args()
    clean(args.cards, args.apply, args.lighten)
