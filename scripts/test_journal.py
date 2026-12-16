"""Exercise the generated bilingual journal using only disposable projects."""
import base64
import hashlib
import json
import runpy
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
    run(wiki, *CARD, "move", "1", "review", ok=False)
    run(wiki, *CARD, "attach", "1", "--proof", text)
    run(wiki, *CARD, "move", "1", "review", "--proof", image)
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


def clean(repo):
    run(repo, "git", "diff", "--exit-code")
    assert not run(repo, "git", "ls-files", "--others", "--exclude-standard")


def check(root, lang):
    slug = "test-journal-" + lang
    game, wiki, data = [root / (slug + suffix) for suffix in ("", "-wiki", "-data")]
    create = (sys.executable, GEN, "create", slug, "--language", lang, "--root", root, "--brief", "Review")
    run(root, *create)
    config = json.loads((wiki / "config.json").read_bytes())
    assert config["slug"] == slug and config["language"] == lang
    for repo in (game, wiki, data):
        assert Path(run(repo, "git", "rev-parse", "--show-toplevel").strip()).resolve() == repo.resolve()
        run(repo, "git", "add", ".")
    assert "Already exists" in run(root, *create, ok=False)
    resume(game, data, lang, {1})
    for repo in (game, wiki, data):
        clean(repo)
    clip = evidence(wiki, data)
    downloads(wiki, data, config, clip)
    run(wiki, *CARD, "new", "--title", "Next task", "--lane", "qa")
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
    run(wiki, *CARD, "move", "1", "closed")
    closed = json.loads(journal.read_bytes())["cards"][0]
    assert closed["seen"] and closed["state"] == "closed" and closed["proofs"] == entry["proofs"]
    assert not (data / "Captures").exists()
    for repo in (data, game):
        clean(repo)
    print(lang, "OK - create, collision, resume, links, Chrome, archive, attached evidence, ZIP, SHA, Git boundaries")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        for language in ("es", "en"):
            check(Path(temp), language)
