"""Create independent Unity workspaces or inspect their current state."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import runpy
import socket
import subprocess
import sys
import uuid

ASSETS = Path(__file__).resolve().parents[1] / "assets"
SYSTEMS = {
    "Core": [], "Sim": ["Core"], "Bot": ["Sim"], "Net": ["Core"],
    "Net.Transports": ["Net"], "Camera": ["Core"], "Interaction": ["Core", "Sim", "Text"],
    "Rendering": ["Core", "Sim"], "Text": [], "Audio": ["Core"], "UI": ["Core", "Text", "Interaction"],
    "Flow": ["Sim"], "Game": ["Core", "Sim", "Text", "Audio", "Flow", "UI", "Rendering", "Interaction"]
}
PACKAGES = {"Interaction": ["Unity.InputSystem"], **{s: ["UnityEngine.UI", "Unity.InputSystem"] for s in ("UI", "Game")}}


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(text.rstrip() + "\n")


def dump(path, obj):
    write(path, json.dumps(obj, indent=2, ensure_ascii=False))


def git(path, *args):
    return subprocess.check_output(["git", "-C", str(path), *args], encoding="utf8").strip()


def choose_port(root):
    reserved = set()
    for path in root.glob("*/.claude/launch.json"):
        try:
            reserved.update(int(p) for p in re.findall(r'"port"\s*:\s*(\d+)', path.read_text("utf-8-sig")))
        except (OSError, UnicodeError):
            continue
    for port in range(8871, 10000):
        if port in reserved:
            continue
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise SystemExit("No available wiki port")


def unity(game, slug, name):
    package = slug.replace("-", "_")
    tokens = {"__GUID__": uuid.uuid4().hex, "__NAME__": name, "__PACKAGE__": package}
    for path in (ASSETS / "unity").rglob("*"):
        if path.is_file():
            text = path.read_text("utf8")
            for key, value in tokens.items():
                text = text.replace(key, value)
            write(game / path.relative_to(ASSETS / "unity"), text)
    code = game / "Assets/_Project/Code"
    for system, refs in SYSTEMS.items():
        asm = name + "." + system
        dump(code / "Runtime" / system / (asm + ".asmdef"), {
            "name": asm, "rootNamespace": asm, "references": [name+"."+r for r in refs] + PACKAGES.get(system, []),
            "noEngineReferences": system in ("Core", "Sim", "Bot", "Net")})
    tests = code / "Tests/EditMode"
    dump(tests / (name+".Tests.asmdef"), {"name": name+".Tests", "includePlatforms":["Editor"],
         "references":["UnityEngine.TestRunner","UnityEditor.TestRunner","Unity.InputSystem",*(name+"."+s for s in SYSTEMS)],
         "overrideReferences":True,"precompiledReferences":["nunit.framework.dll"],
         "autoReferenced":False,"defineConstraints":["UNITY_INCLUDE_TESTS"]})
    write(tests / "LayoutTests.cs", (ASSETS / "LayoutTests.cs").read_text().replace("__NS__", name))
    for item in sorted((game / "Assets").rglob("*")):
        meta = Path(str(item)+".meta")
        if item.suffix == ".meta" or meta.exists():
            continue
        header = "fileFormatVersion: 2\nguid: "+uuid.uuid4().hex+"\n"
        if item.is_dir():
            header += "folderAsset: yes\nDefaultImporter:\n  externalObjects: {}\n"
        write(meta, header)
    write(game / ".gitignore", "/[Ll]ibrary/\n/[Tt]emp/\n/[Ll]ogs/\n/obj/\n/UserSettings/\n/Builds/\n.vs/\n.idea/\n*.csproj\n*.sln*\n*.user\n*.unitypackage\n__pycache__/")
    write(game / ".gitattributes", "*.cs text eol=lf\n*.unity text eol=lf\n*.meta text eol=lf\n*.asset text eol=lf")


def create(args):
    slug = args.slug
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", slug) or len(slug)>48 or re.fullmatch(
            r"con|aux|nul|prn|com\d|lpt\d", slug):
        raise SystemExit("Use a short lowercase folder name starting with a letter, optionally hyphenated.")
    root = Path(os.path.abspath(args.root))
    game, wiki, data = [root / (slug+s) for s in ("","-wiki","-data")]
    queue = root / ("cola_editores_"+slug+".txt")
    for p in [game, wiki, data, queue, *list((root/"_worktrees").glob(slug+"-[0-9]*"))]:
        if os.path.lexists(p):
            raise SystemExit("Already exists. Inspect before resuming: "+str(p))
    if not shutil.which("git") or not importlib.util.find_spec("markdown"):
        raise SystemExit("Requires Git and Python Markdown.")
    if args.concept and not args.concept.is_file():
        raise SystemExit("Missing concept image")
    if args.tagline and not args.concept:
        raise SystemExit("--tagline requires --concept")
    if args.concept:
        runpy.run_path(str(ASSETS/"identity.py"))["validate"](args.concept, args.tagline or slug, 72)
    port = choose_port(root)
    name = "".join(t.capitalize() for t in slug.split("-"))
    if name.lower() in ("system","unityengine","unityeditor","nunit","microsoft"):
        name = "Game"+name
    for repo in (game, wiki):
        repo.mkdir()
        git(repo,"init","-b","main")
    data.mkdir()
    queue.touch(exist_ok=False)
    for folder in ("Captures/0001","Builds","Logs"):
        (data/folder).mkdir(parents=True)
    # Also keep this folder out of any enclosing Git working tree.
    write(data/".gitignore", "*")
    storage = (
        "Carpeta local sin versionar. Builds/NNNN/ conserva el juego y el ZIP por tarjeta. Abre Builds/latest/"+name+".exe para jugar. Logs/ guarda registros. "
        "Captures/NNNN/ es temporal. Copia las pruebas útiles a la wiki con tools/card.py."
        if args.language == "es" else
        "Local storage outside version control. Builds/NNNN/ keeps each numbered player and ZIP. Play Builds/latest/"+name+".exe. Logs/ holds logs. "
        "Captures/NNNN/ is temporary. Copy selected evidence to the wiki with tools/card.py."
    )
    write(data/"README.md", "# "+name+"\n\n"+storage)
    write(wiki/".gitattributes","img/** -text")
    write(wiki/".gitignore","site/\n__pycache__/\n*.lock\n*.tmp")
    for tool in ("card.py","wiki_server.py","wiki.css","wiki.js","test_reviews.py","landscape.svg","identity.py","clean_captures.py"):
        write(wiki/"tools"/tool,(ASSETS/tool).read_text("utf8"))
    dump(wiki/"config.json",{"name":name,"port":port,"slug":slug,"language":args.language})
    dump(game/".claude/launch.json",{"version":"0.0.1","configurations":[
        {"name":"wiki","runtimeExecutable":"python","runtimeArgs":["../"+slug+"-wiki/tools/wiki_server.py",str(port)],"port":port}]})
    docs = json.loads((ASSETS/f"wiki.{args.language}.json").read_text("utf8"))
    for rel, text in docs.items():
        text = text.replace("__SLUG__",slug).replace("__NAME__",name).replace("__PORT__",str(port))
        write((game if rel=="AGENTS.md" else wiki/"docs")/rel,text)
    write(game/"CLAUDE.md", "@AGENTS.md")
    if args.concept:
        subprocess.run([sys.executable, "-B", "tools/identity.py", "--concept", str(args.concept.resolve()),
                        "--tagline", args.tagline or name], cwd=wiki, check=True)
    title = "Set up and verify the project" if args.language == "en" else "Preparar y verificar el proyecto"
    subprocess.run([sys.executable,"tools/card.py","new","--lane","motor","--state","doing",
                    "--title",title,"--quote",args.brief],cwd=wiki,check=True)
    unity(game,slug,name)
    for tool in ("publish_windows.py", "test_publish.py", "playtest.json", "storage.py", "storage.json", "test_storage.py"):
        write(game/"Tools/batch"/tool, (ASSETS/tool).read_text("utf8"))
    subprocess.run([sys.executable,"tools/wiki_server.py","--build"],cwd=wiki,check=True)
    handoff(game)


def windows_release(wiki, data, config):
    """Report durable local files. Verification of the archive is a delivery step."""
    try:
        info = json.loads((wiki/"windows.json").read_text("utf-8-sig"))
    except (OSError, ValueError):
        return None
    revision = info.get("revision") if isinstance(info, dict) else None
    name = config.get("name")
    if not (isinstance(revision, str) and re.fullmatch(r"[a-f0-9]{7,40}", revision)
            and isinstance(name, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,47}", name)):
        return None
    stem = f"{name}-{revision}"
    folder = data / "Builds" / stem
    exe = folder / "Windows" / (name+".exe")
    archive = folder / (stem+"-Windows.zip")
    def available(path):
        return str(path) if path.is_file() and path.resolve() == path else None
    if "number" in info:
        number = info["number"]
        if not isinstance(number, str) or not re.fullmatch(r"[0-9]{4}", number) or number == "0000":
            return None
        folder = data / "Builds" / number
        latest = folder.parent / "latest"
        result = dict(number=number, revision=revision, archive=available(folder/(stem+"-Windows.zip")),
                      numbered=available(folder/(name+".exe")), player=None)
        try:
            origin = (latest/"FROM.txt").read_text("utf8").strip()
            marker = json.loads((latest/"BUILD.json").read_text("utf8"))
            if origin == str(folder) and all(marker[k] == info[k] for k in ("revision","number","sha256")):
                result["player"] = available(latest/(name+".exe"))
        except (OSError, KeyError, TypeError, ValueError):
            pass
        return result
    return {"revision": revision, "player": available(exe), "archive": available(archive)}


def active_card(card):
    return card["state"] in ("doing", "waiting", "queued") or (
        card["state"] == "review" and not card.get("seen"))


def identity_state(wiki):
    if not (wiki/"identity.json").is_file():
        return "pending"
    try:
        theme = json.loads((wiki/"identity.json").read_text("utf8"))
        if not theme or not theme["tagline"].strip():
            return "invalid"
        runpy.run_path(str(ASSETS/"identity.py"))["render"](wiki.resolve(), theme)
        return "ready"
    except (KeyError, OSError, TypeError, AttributeError, ValueError):
        return "invalid"


def handoff(game):
    """Emit local context for the host. This command never starts a chat."""
    game = Path(os.path.abspath(game))
    wiki = game.with_name(game.name + "-wiki")
    data = game.with_name(game.name + "-data")
    for path in (game/"ProjectSettings/ProjectVersion.txt", game/"AGENTS.md",
                 wiki/"config.json", wiki/"cards.json", wiki/"docs/ShipBoard.md"):
        if not path.is_file():
            raise SystemExit(f"Missing workspace file: {path}")
    if not data.is_dir():
        raise SystemExit(f"Missing data directory: {data}")
    config = json.loads((wiki/"config.json").read_text("utf-8-sig"))
    port = config.get("port")
    if config.get("slug") != game.name or type(port) is not int or not 1 <= port <= 65535:
        raise SystemExit("Check the project slug and local wiki port.")
    cards = json.loads((wiki/"cards.json").read_text("utf-8-sig"))["cards"]
    print(json.dumps({
        "game": str(game), "wiki": str(wiki), "data": str(data), "port": port,
        "builds": str(data / "Builds"), "captures": str(data / "Captures"),
        "windows": windows_release(wiki, data, config),
        "identity": identity_state(wiki),
        "free_bytes": shutil.disk_usage(game).free,
        "wiki_url": f"http://127.0.0.1:{port}/", "language": config.get("language"),
        "board": str(wiki/"docs/ShipBoard.md"),
        "cards": [{k: c[k] for k in ("id", "state", "milestone", "lane")}
                  for c in cards if active_card(c)]
    }))


def status(game):
    game = Path(os.path.abspath(game))
    root = game.parent
    if root.name == "_worktrees":
        game = root.parent / re.sub(r"-\d+$","",game.name)
        root = game.parent
    wiki, data = [root/(game.name+s) for s in ("-wiki","-data")]
    for repo in (game, wiki):
        if (repo/".git").exists():
            print(repo, git(repo,"status","--short","--branch")[:1600])
        else:
            print("Check repository:", repo)
    print("Local data" if data.is_dir() else "Missing data folder", data)
    print("Disk free (GB)", round(shutil.disk_usage(game).free / 1e9, 2))
    print("Wiki identity", identity_state(wiki))
    print("Builds", data / "Builds")
    print("Captures (temporary)", data / "Captures")
    if (wiki / "config.json").is_file():
        cfg = json.loads((wiki / "config.json").read_text("utf-8-sig"))
        release = windows_release(wiki, data, cfg)
        if release:
            print("Windows", json.dumps(release, ensure_ascii=False))
    for p in [game/"ProjectSettings/ProjectVersion.txt",game/".claude/launch.json",
              wiki/"docs/ShipBoard.md",root/("cola_editores_"+game.name+".txt")]:
        if p.is_file():
            text = p.read_text("utf-8-sig",errors="replace")
            print(p, text[-500:] if p.suffix==".txt" else text[:1200])
    if (wiki/"cards.json").exists():
        for c in json.loads((wiki/"cards.json").read_text("utf-8-sig"))["cards"]:
            if active_card(c):
                print(c["id"],c["state"],c["lane"],c["title"])


if __name__ == "__main__":
    # PowerShell can redirect status output through a legacy code page.
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command",required=True)
    new = commands.add_parser("create")
    new.add_argument("slug")
    new.add_argument("--root",type=Path,required=True)
    new.add_argument("--language", choices=("en","es"), default="en", help="Wiki language (default: en)")
    new.add_argument("--brief",required=True)
    new.add_argument("--concept", type=Path, help="Local concept image for the wiki")
    new.add_argument("--tagline", help="Short game premise for the wiki")
    for mode in ("storage", "clean"):
        disk = commands.add_parser(mode, help="Inspect or maintain local disk usage")
        disk.add_argument("game", type=Path)
        disk.add_argument("options", nargs=argparse.REMAINDER)
    commands.add_parser("status").add_argument("game",type=Path)
    commands.add_parser("handoff", help="Print local project and wiki context").add_argument("game", type=Path)
    args = parser.parse_args()
    if args.command=="create":
        create(args)
    elif args.command in ("storage", "clean"):
        if any(opt.startswith("--g") for opt in args.options):
            parser.error("Use the explicit game path")
        cmd = "audit" if args.command=="storage" else "clean"
        subprocess.run([sys.executable, "-B", str(ASSETS/"storage.py"), cmd,
                        "--game", str(args.game.resolve()), *args.options], check=True)
    elif args.command=="handoff":
        handoff(args.game)
    else:
        status(args.game)
