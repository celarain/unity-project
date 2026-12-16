"""Verify journal copies before retiring explicit, finished capture folders."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import stat
import subprocess

ROOT = Path(__file__).resolve().parents[1]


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
            size += tree_size(child)
        else:
            require(stat.S_ISREG(item.st_mode) and child.suffix.lower() not in
                    (".exe", ".dll", ".zip", ".msi", ".unity", ".blend", ".psd"),
                    f"unexpected file: {child}")
            size += item.st_size
    return size


def validate(card, folder, pages):
    n = folder.name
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
    return tree_size(folder)


def clean(numbers, apply=False):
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
            folder = base/f"{i:04d}"
            if not folder.exists() and not folder.is_symlink():
                continue
            size = validate(cards.get(i), folder, rendered)
            plan.append((folder, size))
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
    args = parser.parse_args()
    clean(args.cards, args.apply)
