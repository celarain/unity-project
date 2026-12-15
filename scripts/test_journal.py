"""Run the starter's complete journal workflow in temporary English and Spanish projects."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

GEN = Path(__file__).with_name("project.py").resolve()


def run(cwd, *args, ok=True):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if (result.returncode == 0) != ok:
        raise RuntimeError(f"{args} returned {result.returncode}\n{result.stdout}\n{result.stderr}")
    return result.stdout + result.stderr


def check(root, lang):
    name = "test-journal-" + lang
    game, wiki, data = [root / (name + suffix) for suffix in ("", "-wiki", "-data")]
    create = (sys.executable, GEN, "create", name, "--language", lang, "--root", root, "--brief", "Review")
    run(root, *create)
    for repo in (game, wiki, data):
        assert Path(run(repo, "git", "rev-parse", "--show-toplevel").strip()).resolve() == repo.resolve()
        run(repo, "git", "add", ".")
    assert "Already exists" in run(root, *create, ok=False)
    for command in ("status", "handoff"):
        assert name in run(root, sys.executable, GEN, command, game)
    for repo in (game, wiki, data):
        run(repo, "git", "diff", "--exit-code")
        assert not run(repo, "git", "ls-files", "--others", "--exclude-standard")
    proof = data / "Captures/0001/test.txt"
    proof.write_text("Test", encoding="utf8")
    card = (sys.executable, "tools/card.py")
    run(wiki, *card, "move", "1", "review", ok=False)
    run(wiki, *card, "move", "1", "review", "--proof", proof)
    before = (wiki / "cards.json").read_bytes()
    run(wiki, sys.executable, "-c", """
import sys, threading
from urllib.request import urlopen
sys.path.insert(0,'tools')
from wiki_server import Wiki, ThreadingHTTPServer
with ThreadingHTTPServer(('127.0.0.1',0), Wiki) as httpd:
    thread = threading.Thread(target=httpd.serve_forever,daemon=True)
    thread.start()
    try:
        for path in ['', 'journal/index.html','journal/board.html','journal/cards/0001.html',
                     'Docs/ShipBoard.html','wiki.js','wiki.css']:
            with urlopen(f'http://127.0.0.1:{httpd.server_port}/'+path,timeout=10) as page:
                body=page.read()
                assert page.status==200 and body, path
                if path.startswith('journal/'):
                    assert b'data-number="0001"' in body
    finally:
        httpd.shutdown()
        thread.join()
""")
    output = run(wiki, sys.executable, "tools/test_reviews.py")
    assert "OK - browser" in output
    assert (wiki / "cards.json").read_bytes() == before
    run(wiki, *card, "seen", "1")
    entry = json.loads((wiki / "cards.json").read_bytes())["cards"][0]
    assert entry["seen"] and entry["state"] == "review"
    run(wiki, *card, "move", "1", "closed")
    entry = json.loads((wiki / "cards.json").read_bytes())["cards"][0]
    assert entry["seen"] and entry["state"] == "closed" and (wiki / entry["proofs"][0]).exists()
    for repo in (data, game):
        run(repo, "git", "diff", "--exit-code")
        assert not run(repo, "git", "ls-files", "--others", "--exclude-standard")
    print(lang, "OK - create, collision, resume, links, Chrome review controls, proof, seen, close, Git boundaries")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        for language in ("es", "en"):
            check(Path(temp), language)
