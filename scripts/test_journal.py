"""Exercise the generated bilingual journal using only disposable projects."""
import base64
import hashlib
import json
import runpy
import struct
import subprocess
import sys
import tempfile
import threading
import zipfile
import zlib
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path

GEN = Path(__file__).with_name("project.py").resolve()
CARD = (sys.executable, "tools/card.py")
DETAIL = "/journal/cards/0001.html"
ARCHIVE = "/journal/closed.html"
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
# One red 16x16 H.264 frame. Keep the tests independent of local codecs.
MP4 = zlib.decompress(base64.b64decode(
    "eNqVUkFr1EAUfrNri0gPOWxtEQ9r2YOg1qYsKQUPwlbYQ69KBSmkO4kJzWzCzNuwLSgIHgTBYw/+A8UfUbA3Dz17"
    "LAURLEgv0ku7vplk6WzAgi+ZfPPevDfz5XsDAK0Qd7JYpQKgBhppeDSW/bzniqztUvxEpGkOAInIIw4TVv9pgJn3"
    "0thkVtV/DFdajQp+o/S3af4Ct82Z9St2/79znXIAey947NOkKXj1vwqGTw8MPIh4IscrecwDO/MZ+WnX7/Mk0DnM"
    "E3E/pEkjF2ZTm0KLF2u3uQxCi+LMQCbNcv5H4VZC+Fmh4lbOR92Qfwrg0NMl7I4zZtcp33MX3dVFd2mpmcRbw2Wv"
    "bVXMj0b0bVNWh3G4MTqCuZeEX75v7q9pua/pz/VH3b0NBtPRr+NvC/vnZ2fmrMxXWclCD0chKpsLMe9ZfoP83Spf"
    "hb3U8u+KPBjqVqA0CNb+tvkDjrplz0VgUNsduz3UUulnWWIX3Y8ThVr+T5imRn7fFJvNSaeQdFrRMpGb0V3XrXFE"
    "GNnyb9B91PEWFvHVS3J1p7wvt1gRaWDIscJ8HuWgTzhV1g1rRXxBEBnCm8G7tzA7ujg5fD3lRT8efj19oj68ekMr"
    "HRFKzfYeErLJC1A5pO4wQ4HIy7G6nb96bYqL"
))


def square_png(size):
    """A plain red square PNG, the smallest valid project icon."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\x00" + b"\xc0\x2d\x22\xff" * size for _ in range(size))
    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


ICON = square_png(32)


def run(cwd, *args, ok=True):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if (result.returncode == 0) != ok:
        raise RuntimeError(f"{args} returned {result.returncode}\n{result.stdout}\n{result.stderr}")
    return result.stdout + result.stderr


@contextmanager
def serve(wiki):
    # Load each project's generated server with its own config and cache.
    module = runpy.run_path(str(wiki / "tools/wiki_server.py"))
    class QuietWiki(module["Wiki"]):
        def log_message(self, *args):
            pass

    with module["ThreadingHTTPServer"](("127.0.0.1", 0), QuietWiki) as server:
        thread = threading.Thread(target=server.serve_forever, args=(.05,), daemon=True)
        thread.start()

        def get(path, status=200):
            conn = HTTPConnection("127.0.0.1", server.server_port, timeout=10)
            try:
                conn.request("GET", path)
                response = conn.getresponse()
                body = response.read()
                assert response.status == status, (path, response.status, status)
                if status == 200 and path.endswith(".mp4"):
                    assert response.headers.get_content_type() == "video/mp4"
                if status == 200:
                    assert body, path
                return body
            finally:
                conn.close()

        try:
            yield get
        finally:
            server.shutdown()
            thread.join()


def resume(game, data, lang, cards):
    status = run(game.parent, sys.executable, GEN, "status", game)
    info = json.loads(run(game.parent, sys.executable, GEN, "handoff", game))
    assert game.name in status and Path(info["game"]) == game
    assert "Check repository:" not in status and "Missing data folder" not in status
    assert info["language"] == lang and Path(info["data"]) == data
    for folder in ("Captures", "Builds"):
        assert Path(info[folder.lower()]) == data / folder
    assert {c["id"] for c in info["cards"]} == set(cards), info
    for card in json.loads((Path(info["wiki"]) / "cards.json").read_bytes())["cards"]:
        line = f'{card["id"]} {card["state"]} {card["lane"]} {card["title"]}'
        assert (line in status) == (card["id"] in cards), (line, status)


def evidence(wiki, data):
    folder = data / "Captures/0001"
    text, image, clip = folder / "result.txt", folder / "cover.png", folder / "play.mp4"
    text.write_bytes(b"Proof from the temporary project")
    image.write_bytes(PNG)
    clip.write_bytes(MP4)
    run(wiki, sys.executable, "-B", "tools/clean_captures.py", "--apply", "1", ok=False)
    assert image.is_file()
    run(wiki, *CARD, "move", "1", "review", ok=False)
    run(wiki, *CARD, "attach", "1", "--proof", text)
    run(wiki, *CARD, "move", "1", "review", "--proof", image)
    # The journal owns its copies, so the move empties the media and keeps the text.
    assert text.is_file() and not image.exists() and not clip.exists()
    image.write_bytes(PNG)
    clip.write_bytes(MP4)
    review = json.loads((wiki / "cards.json").read_bytes())["cards"][0]
    assert [Path(rel).suffix for rel in review["proofs"]] == [".png", ".txt"]
    run(wiki, *CARD, "attach", "1", "--proof", clip, "--caption", "Video sample")
    cover = folder / "second.png"
    cover.write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+ip1sAAAAASUVORK5CYII="))
    run(wiki, *CARD, "attach", "1", "--proof", cover, "--cover", "--caption", "Cover sample")
    card = json.loads((wiki / "cards.json").read_bytes())["cards"][0]
    assert card["state"] == "review"
    proofs = card["proofs"]
    assert len(proofs) == len(set(proofs)) == 4 and proofs[1:3] == review["proofs"], proofs
    originals = [p.read_bytes() for p in (cover, image, text, clip)]
    for source in (text, image, clip, cover):
        source.unlink()
    folder.rmdir()
    (data / "Captures").rmdir()
    run(wiki, sys.executable, "tools/wiki_server.py", "--build")
    with serve(wiki) as get:
        for path in ("/", "/Docs/ShipBoard.html", "/wiki.js", "/wiki.css"):
            get(path)
        for path in ("/journal/index.html", "/journal/board.html", DETAIL):
            body = get(path)
            assert b'data-number="0001"' in body, path
        detail = get(DETAIL)
        assert b"<video" in detail and b"Video sample" in detail and b"Cover sample" in detail
        for rel, expected in zip(proofs, originals, strict=True):
            file = (wiki / rel).resolve()
            assert file.parent == wiki / "img" and rel.encode() in detail, rel
            assert get("/" + rel) == file.read_bytes() == expected
    return next(Path(p).name for p in proofs if p.endswith(".mp4"))


def downloads(wiki, data, config, clip):
    revision = "01abc2345def"
    stem = f'{config["name"]}-{revision}'
    builds = data / "Builds"
    filename = stem + "-Windows.zip"
    url = "/builds/" + filename
    metadata = wiki / "windows.json"
    assert not metadata.exists()
    folder = builds / stem
    folder.mkdir()
    archive = folder / filename
    with zipfile.ZipFile(archive, "w") as package:
        package.writestr("fixture.txt", config["slug"])
    player = folder / "Windows" / (config["name"] + ".exe")
    player.parent.mkdir()
    player.write_bytes(b"test marker")
    payload = archive.read_bytes()
    release = dict(revision=revision, sha256=hashlib.sha256(payload).hexdigest())
    with serve(wiki) as get:
        assert url.encode() not in get("/")
        get(url, 404)
    metadata.write_text(json.dumps(release), encoding="utf8")
    game = wiki.parent / config["slug"]
    def handoff():
        return json.loads(run(game.parent, sys.executable, GEN, "handoff", game))["windows"]
    assert handoff() == dict(revision=revision, player=str(player), archive=str(archive))
    with serve(wiki) as get:
        assert get(url) == payload
        get("/builds/fixture.txt", 404)
        get("/builds/" + stem + "/" + filename, 404)
    # A byte-identical ZIP in the wrong directory must never be substituted.
    archive.rename(builds / filename)
    assert handoff()["archive"] is None
    release["clip"] = clip
    metadata.write_text(json.dumps(release), encoding="utf8")
    with serve(wiki) as get:
        get(url, 404)
        assert ("/img/" + clip).encode() in get("/")
    (builds / filename).rename(archive)
    with serve(wiki) as get:
        for path in ("/", "/journal/index.html"):
            page = get(path)
            assert url.encode() in page and ("/img/" + clip).encode() in page
        assert get("/img/" + clip) == MP4 and get(url) == payload
        archive.write_bytes(payload + b"changed")
        get(url, 409)
    archive.write_bytes(payload)
    release["sha256"] = "0" * 64
    metadata.write_text(json.dumps(release), encoding="utf8")
    with serve(wiki) as get:
        get(url, 409)
    metadata.unlink()


def deliveries(game, wiki, data, config, clip):
    run(game, sys.executable, "-B", "Tools/batch/test_publish.py")
    build = game/"Tools/batch/build_windows.ps1"
    assert "__NAME__" not in build.read_text("utf8") and "__SLUG__" not in build.read_text("utf8")
    if sys.platform == "win32":
        run(game, "powershell.exe", "-NoProfile", "-Command",
            "$err=$null;[System.Management.Automation.Language.Parser]::ParseFile("
            "(Get-Item Tools/batch/build_windows.ps1).FullName,[ref]$null,[ref]$err)|Out-Null;"
            "if($err){throw $err[0]}")
    publisher = [sys.executable, "-B", "Tools/batch/publish_windows.py"]
    revision = "1234abcd"
    name = config["name"]
    src = data.parent/("fixture-"+config["language"])
    for path in (src/(name+".exe"), src/(name+"_Data/globalgamemanagers"), src/"UnityPlayer.dll"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fixture")
    run(game, *publisher, "--card", "35", "--player", src, "--revision", revision)
    run(game, *publisher, "--verify", "0035")
    if sys.platform == "win32":
        run(game, "powershell.exe", "-NoProfile", "-File", build, "-LatestOnly", "35")
    win = json.loads(run(game.parent, sys.executable, GEN, "handoff", game))["windows"]
    assert win["number"] == "0035" and win["revision"] == revision
    assert Path(win["player"]) == data/"Builds/latest"/(name+".exe")
    assert Path(win["numbered"]) == data/"Builds/0035"/(name+".exe")
    archive = Path(win["archive"])
    assert archive.parent == data/"Builds/0035"
    metadata = wiki/"windows.json"
    saved = metadata.read_bytes()
    with serve(wiki) as get:
        assert get("/builds/"+archive.name) == archive.read_bytes()
        assert b"0035" in get("/journal/index.html")
        for bad in ("../0035", "latest", "0000", 35):
            metadata.write_text(json.dumps({**json.loads(saved), "number":bad}), "utf8")
            get("/builds/"+archive.name, 404)
    metadata.write_bytes(saved)
    cleanup = [sys.executable, "-B", "tools/clean_captures.py"]
    proof = data/"Captures/0001"
    proof.mkdir(parents=True)
    (proof/"spare.txt").write_text("temporary", "utf8")
    run(wiki, *cleanup, "1")
    assert proof.is_dir()
    video = wiki/"img"/clip
    original = video.read_bytes()
    video.write_bytes(b"damaged")
    run(wiki, *cleanup, "--apply", "1", ok=False)
    assert proof.is_dir()
    video.write_bytes(original)
    (proof/"build.exe").write_bytes(b"never remove")
    run(wiki, *cleanup, "--apply", "1", ok=False)
    assert (proof/"build.exe").is_file()
    (proof/"build.exe").unlink()
    run(wiki, *cleanup, "--apply", "1")
    assert not proof.exists() and video.read_bytes() == original
    (data/"Captures").rmdir()
    with serve(wiki) as get:
        assert get("/builds/"+archive.name) == archive.read_bytes()
        assert get("/img/"+clip) == original
    print(config["language"], "OK - numbered delivery, latest, download, cleanup, retained evidence")


def clean(repo):
    run(repo, "git", "diff", "--exit-code")
    assert not run(repo, "git", "ls-files", "--others", "--exclude-standard")


def check(root, lang):
    slug = "test-journal-" + lang
    game, wiki, data = [root / (slug + suffix) for suffix in ("", "-wiki", "-data")]
    create = (sys.executable, GEN, "create", slug, "--language", lang, "--root", root, "--brief", "Review")
    concept = root/(slug+".png")
    concept.write_bytes(b"invalid")
    run(root, *create, "--concept", concept, ok=False)
    assert not any(repo.exists() for repo in (game,wiki,data))
    concept.write_bytes(PNG)
    if lang == "es":
        create += ("--concept", str(concept), "--tagline", "A test world")
    run(root, *create)
    if lang == "en":
        assert not (wiki/"identity.json").exists()
        run(wiki, sys.executable, "-B", "tools/identity.py", "--concept", concept,
            "--tagline", "A test world", "--style", "editorial")
        assert "icon" not in json.loads((wiki/"identity.json").read_bytes())
        mark = root/(slug+"-icon.png")
        mark.write_bytes(PNG)
        run(wiki, sys.executable, "-B", "tools/identity.py", "--concept", concept,
            "--tagline", "A test world", "--icon", mark, ok=False)
        mark.write_bytes(ICON)
        run(wiki, sys.executable, "-B", "tools/identity.py", "--concept", concept,
            "--tagline", "A test world", "--style", "editorial", "--icon", mark)
        mark.unlink()
        # A later change of cover or colors keeps the chosen icon.
        run(wiki, sys.executable, "-B", "tools/identity.py", "--concept", concept,
            "--tagline", "A test world", "--style", "editorial")
    concept.unlink()
    theme = json.loads((wiki/"identity.json").read_bytes())
    assert ("icon" in theme) == (lang == "en")
    art = wiki/theme["image"]
    assert art.read_bytes() == PNG
    assert json.loads(run(root, sys.executable, GEN, "handoff", game))["identity"] == "ready"
    art.write_bytes(b"invalid")
    assert json.loads(run(root, sys.executable, GEN, "handoff", game))["identity"] == "invalid"
    with serve(wiki) as get:
        assert b"journal/" in get("/")
    art.write_bytes(PNG)
    run(game, sys.executable, "-B", "Tools/batch/test_storage.py")
    run(game.parent, sys.executable, GEN, "storage", game, "--report")
    with serve(wiki) as get:
        assert b"A test world" in get("/") and theme["image"].encode() in get("/wiki.css")
        assert b"storage.html" not in get("/journal/index.html") and b"storage.html" not in get("/")
        assert not (wiki/"site/storage.html").exists()
        get("/storage.html", 404)
        assert get("/"+theme["image"]) == PNG
        assert get("/"+theme["image"]+"?thumb=1")
        if "icon" in theme:
            assert f'<link rel="icon" type="image/png" href="/{theme["icon"]}">'.encode() in get("/")
            assert theme["icon"].encode() in get("/wiki.css") and get("/"+theme["icon"]) == ICON
        else:
            assert b'rel="icon"' not in get("/")
    config = json.loads((wiki / "config.json").read_bytes())
    assert config["slug"] == slug and config["language"] == lang
    for repo in (game, wiki):
        assert Path(run(repo, "git", "rev-parse", "--show-toplevel").strip()).resolve() == repo.resolve()
        run(repo, "git", "add", ".")
    assert not (data/".git").exists()
    assert "Already exists" in run(root, *create, ok=False)
    resume(game, data, lang, {1})
    for repo in (game, wiki):
        clean(repo)
    clip = evidence(wiki, data)
    downloads(wiki, data, config, clip)
    deliveries(game, wiki, data, config, clip)
    run(wiki, *CARD, "new", "--title", "Next task", "--lane", "qa")
    run(wiki, *CARD, "retitle", "2", "--title", "Next check")
    run(wiki, *CARD, "retitle", "1", "--title", "Wrong title", ok=False)
    resume(game, data, lang, {1, 2})
    journal = wiki / "cards.json"
    before = journal.read_bytes()
    with serve(wiki) as get:
        assert set(json.loads(get("/journal/reviews.json"))) == {"0001"}
        assert b'id="n0001"' in get("/journal/index.html")
    output = run(wiki, sys.executable, "tools/test_reviews.py")
    assert "OK - browser" in output
    assert journal.read_bytes() == before
    run(wiki, *CARD, "seen", "1")
    viewed = json.loads(journal.read_bytes())["cards"][0]
    assert viewed["seen"] and viewed["state"] == "review"
    reference = data / "reference.png"
    reference.write_bytes(PNG)
    run(wiki, *CARD, "attach", "1", "--capture", reference)
    reference.unlink()
    entry = json.loads(journal.read_bytes())["cards"][0]
    assert entry["proofs"] == viewed["proofs"] and len(entry["captures"]) == 1
    assert entry["seen"] and entry["state"] == "review"
    resume(game, data, lang, {2})
    with serve(wiki) as get:
        assert not json.loads(get("/journal/reviews.json"))
        for path in ("/journal/index.html", "/journal/board.html", DETAIL):
            body = get(path)
            assert b'data-number="0001"' not in body and b'id="n0001"' not in body, path
        archive = get(ARCHIVE)
        assert b'id="s-reviewed"' in archive and b'id="n0001"' in archive
        assert get("/" + entry["captures"][0]) == PNG
    staged = data/"Captures/0002"
    staged.mkdir(parents=True)
    (staged/"report.txt").write_text("finish", "utf8")
    (staged/"duplicate.png").write_bytes(PNG)
    run(wiki, *CARD, "attach", "2", "--capture", staged/"duplicate.png")
    second = json.loads(journal.read_bytes())["cards"][1]
    assert second["title"] == "Next check" and second["captures"] == entry["captures"]
    run(wiki, *CARD, "move", "2", "review", "--proof", staged/"report.txt", "--clean")
    assert not staged.exists()
    old = data/"Captures/0001"
    old.mkdir(parents=True)
    (old/"probe.py").write_text("print()", "utf8")
    (old/"last.png").write_bytes(PNG)
    kept = wiki/viewed["proofs"][0]
    original = kept.read_bytes()
    kept.write_bytes(b"damaged")
    assert "not emptied" in run(wiki, *CARD, "move", "1", "closed")
    assert (old/"last.png").is_file()
    kept.write_bytes(original)
    run(wiki, *CARD, "move", "1", "closed")
    assert (old/"probe.py").is_file() and not (old/"last.png").exists()
    (old/"probe.py").unlink()
    old.rmdir()
    (data/"Captures").rmdir()
    closed = json.loads(journal.read_bytes())["cards"][0]
    assert closed["seen"] and closed["state"] == "closed" and closed["proofs"] == entry["proofs"]
    assert not (data / "Captures").exists()
    clean(game)
    assert not (data/".git").exists()
    print(lang, "OK - create, collision, resume, links, Chrome, archive, attached evidence, ZIP, SHA, Git boundaries")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        for language in ("es", "en"):
            check(Path(temp), language)
