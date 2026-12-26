"""Emptying a finished card's captures removes heavy output only. Runs on throwaway folders."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import types

HERE = Path(__file__).resolve().parent
TOOL = next(p for p in (HERE/"clean_captures.py", HERE.parent/"assets/clean_captures.py") if p.is_file())

GONE = """shot.png clip.mp4 frames/0001.jpg sound.wav game/Demo.exe game/UnityPlayer.dll game/Demo_Data/level0
game/Demo_Data/boot.config game/MonoBleedingEdge/etc/config tests/out-a/tests.dll tests/out-a/tests.xml
tests/out-a/tests.deps.json tests/out-a/Assets/art.bytes tests/obj-a/project.assets.json tests/obj-a/tests.cache
tests/bin/Release/tool.pdb""".split()
KEPT = """run.py run.ps1 notes.md table.csv saves/voyage.txt game/saves/voyage.txt tests/tests.csproj tests/out-a/Assets/Probe.cs
tests/clases-a/result.trx tests/clases-a/result.txt out/drawing.svg output/list.bin refs/NO-VACIAR.txt
refs/face.png refs/deep/face.png""".split()


def fill(folder):
    for name in GONE+KEPT:
        path = folder/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x"*10)


def left(folder):
    return {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file()}


with tempfile.TemporaryDirectory() as temp:
    root = Path(temp).resolve()
    wiki, base = root/"demo-wiki", root/"demo-data/Captures"
    (wiki/"tools").mkdir(parents=True)
    (wiki/"img").mkdir()
    base.mkdir(parents=True)
    shutil.copyfile(TOOL, wiki/"tools/clean_captures.py")
    proof = b"proof"
    name = f"img/0001-{hashlib.sha256(proof).hexdigest()[:20]}.png"
    (wiki/name).write_bytes(proof)
    (wiki/"config.json").write_text('{"slug":"demo"}', "utf8")
    cards = [dict(id=1, state="review", proofs=[name]), dict(id=2, state="doing", proofs=[name]),
             dict(id=3, state="closed", proofs=[])]
    (wiki/"cards.json").write_text(json.dumps({"cards":cards}), "utf8")
    sys.modules["wiki_server"] = types.SimpleNamespace(
        pages=lambda: {f"journal/cards/{i:04d}.html": name.encode() for i in (1, 2, 3)})
    tool = runpy.run_path(str(wiki/"tools/clean_captures.py"))
    clean, tree = tool["clean"], tool["lighten_tree"]

    def refused(*args, **options):
        try:
            clean(*args, **options)
        except ValueError:
            return True

    for folder in ("0001", "0001b", "0002", "0003"):
        fill(base/folder)
    everything = set(GONE+KEPT)
    clean([1], lighten=True)
    assert left(base/"0001") == everything, "a preview must not remove anything"
    assert refused([2], apply=True, lighten=True) and refused([3], apply=True, lighten=True)
    assert left(base/"0002") == left(base/"0003") == everything
    (wiki/name).write_bytes(b"damaged")
    assert refused([1], apply=True, lighten=True) and left(base/"0001") == everything
    (wiki/name).write_bytes(proof)

    outside = root/"outside"
    fill(outside)
    linked = False
    if os.name == "nt":
        linked = subprocess.run(["cmd", "/c", "mklink", "/J", str(base/"0001/link"), str(outside)],
                                capture_output=True).returncode == 0
    clean([1], apply=True, lighten=True)
    for folder in ("0001", "0001b"):
        got = {p for p in left(base/folder) if not p.startswith("link/")}
        assert got == set(KEPT), got ^ set(KEPT)
    assert left(outside) == everything, "links must not be followed"
    if linked:
        os.rmdir(base/"0001/link")
    assert refused([1], apply=True), "a kept folder blocks the full removal"
    assert left(base/"0001") == set(KEPT)

    fresh = base/"0002"
    assert tree(fresh, apply=True, older=6)[0] == 0 and left(fresh) == everything
    if os.name == "nt":
        with (fresh/"shot.png").open("rb"):
            assert len(tree(fresh, apply=True)[2]) == 1
        assert left(fresh) == set(KEPT) | {"shot.png"}
    assert not (wiki/"cards.lock").exists()
print("OK - emptied captures keep scripts, text, saves and marked folders")
