"""Local, bilingual project handbook and task journal."""
import argparse
from html import escape as h, unescape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import re
from threading import Lock
from urllib.parse import unquote, urlsplit
import markdown

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
CONFIG = json.loads((ROOT / "config.json").read_text("utf8"))
LANG = CONFIG.get("language", "en")
NAME = h(CONFIG["name"])


def tr(en, es):
    return es if LANG == "es" else en


HOME, JOURNAL, PROJECT, IDEAS, RULES = tr(
    ("Home", "Journal", "Project", "Proposals", "Rules"),
    ("Portada", "Diario", "Proyecto", "Propuestas", "Reglas"))
STATES = dict(zip(("waiting", "review", "doing", "queued", "later", "closed"), tr(
    ("Waiting for input", "Ready for review", "In progress", "Queued", "Later", "Closed"),
    ("Esperan respuesta", "Para revisar", "En marcha", "En cola", "Después", "Cerradas"))))
LANES = dict(zip("ceo motor sim red gameplay arte historia audio qa diario".split(), tr(
    ("CEO", "Engine", "Simulation", "Networking", "Gameplay", "Art", "Story", "Audio", "QA", "Journal"),
    ("CEO", "Motor", "Simulación", "Red", "Jugabilidad", "Arte", "Historia", "Audio", "QA", "Diario"))))
CARDS, BOARD, TEAMS, ARCHIVE = tr(
    ("Cards", "Board", "Departments", "Archive"),
    ("Tarjetas", "Tablero", "Por departamento", "Archivo"))
J = "journal/index.html"
B = "journal/board.html"
T = "journal/lanes/index.html"
A = "journal/closed.html"
SHIP = "Docs/ShipBoard.html"
ROAD = "Docs/Roadmap.html"
ORDER = ["ShipBoard", "Status", "Roadmap", "Vision", "Open_Questions",
         "Decisions", "Decisiones", "CEO", "Git", "Code", "Sim", "Net", "Art", "Folders"]


def plain(html):
    return " ".join(unescape(re.sub("<[^>]+>", " ", html)).split())


def link(path, label, active=False):
    selected = ' aria-current="page"' if active else ""
    return f'<a href="/{h(path)}"{selected}>{h(label)}</a>'


def card_path(c):
    return f'journal/cards/{c["id"]:04d}.html'


def viewed(c):
    if c.get("seen") and c["state"] != "review":
        return '<span class="tag">' + tr("Viewed", "Vista") + '</span>'
    if c["state"] != "review":
        return ""
    num = f'{c["id"]:04d}'
    label = tr("Mark as viewed", "Marcar como vista")
    return (f'<label class="view-label"><input type="checkbox" class="view-toggle" '
            f'data-number="{num}" aria-label="{label} · {num}">{tr("Viewed","Vista")}</label>')


def mark_all():
    return '<button type="button" class="view-all" hidden></button>'


def row(c):
    lane = h(LANES.get(c["lane"], c["lane"]))
    return (f'<div class="ticket"><a class="ticket-link" href="/{card_path(c)}"><small>#{c["id"]:04d} · {lane} · '
            f'{h(c["milestone"])}</small><strong>{h(c["title"])}</strong>'
            f'<span class="tag {c["state"]}">{STATES[c["state"]]}</span></a>{viewed(c)}</div>')


def detail(c):
    body = (f'<small>#{c["id"]:04d} · {h(LANES.get(c["lane"], c["lane"]))} · {h(c["milestone"])}</small>'
            f'<h1>{h(c["title"])}</h1><span class="tag {c["state"]}">{STATES[c["state"]]}</span>')
    body += viewed(c)
    for quote in c.get("quotes", []):
        body += f'<blockquote>{h(quote)}</blockquote>'
    if c.get("notes"):
        body += f'<h2>{tr("Activity","Actividad")}</h2>'
        for note in c["notes"]:
            body += f'<small>{h(note["time"][:16].replace("T"," "))}</small><p>{h(note["text"])}</p>'
    if c.get("proofs"):
        body += f'<h2>{tr("Evidence","Pruebas")}</h2>'
        for i, proof in enumerate(c["proofs"], 1):
            ext = Path(proof).suffix[1:].upper()
            label = tr("Evidence", "Prueba") + f" {i} · {ext}"
            body += f'<p>{link(proof, label)}</p>'
            if ext in ("PNG","JPG","WEBP","JPEG"):
                body += f'<a href="/{h(proof)}"><img alt="{label}" loading="lazy" src="/{h(proof)}"></a>'
    return body


def groups(cards, states):
    parts = []
    for state in states:
        group = [c for c in cards if c["state"] == state]
        opened = " open" if group else ""
        parts.append(f'<details id="s-{state}"{opened}><summary>{STATES[state]} <b>{len(group)}</b></summary>'
                     + (mark_all() if state=="review" and group else "")
                     + ("".join(map(row, group)) or tr("No cards", "Sin tarjetas")) + "</details>")
    return "".join(parts)


def render():
    pages = {}
    menus = {HOME: [], JOURNAL: [J,B,T,A], PROJECT: [], IDEAS: [], RULES: []}
    index = []

    def add(key, section, title, body, selected=None, toc=""):
        pages[key] = (section, title, body, selected or key, toc)
        index.append([key, section, title, plain(body)])

    def order(p):
        return (ORDER.index(p.stem) if p.stem in ORDER else len(ORDER), str(p))

    for path in sorted((ROOT/"docs").rglob("*.md"), key=order):
        rel = path.relative_to(ROOT/"docs").with_suffix(".html")
        key = "Docs/" + rel.as_posix()
        section = {"Proposals": IDEAS, "Rules": RULES}.get(rel.parts[0], PROJECT)
        source = path.read_text("utf-8-sig")
        md = markdown.Markdown(extensions=["tables","fenced_code","toc"])
        body = md.convert(re.sub(r"\.md(?=[#)])", ".html", source))
        heading = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
        title = plain(heading.group(1)) if heading else path.stem
        add(key, section, title, body, toc=md.toc if "<h2" in body else "")
        menus[section].append(key)

    cards = json.loads((ROOT/"cards.json").read_text("utf8"))["cards"]
    active = [c for c in cards if c["state"] != "closed"]
    closed = [c for c in cards if c["state"] == "closed"]
    for c in cards:
        add(card_path(c), JOURNAL, f'#{c["id"]:04d} · {c["title"]}', detail(c), A if c in closed else J)
    add(J,JOURNAL,CARDS, f'<h1>{CARDS}</h1>'+groups(active, list(STATES)[:-1]))
    add(A,JOURNAL,ARCHIVE,f'<h1>{ARCHIVE}</h1>'+groups(closed, ["closed"]))

    teams = ""
    for lane, title in LANES.items():
        subset = [c for c in cards if c["lane"] == lane]
        path = f"journal/lanes/{lane}.html"
        teams += f'<li>{link(path, title)}<b>{len(subset)}</b></li>'
        add(path,JOURNAL,title,f'<h1>{h(title)}</h1>'+groups(subset,STATES),T)
    add(T,JOURNAL,TEAMS,f'<h1>{TEAMS}</h1><ul class="teams">{teams}</ul>')

    columns = ""
    for state in ("queued","doing","review","waiting","later","closed"):
        group = [c for c in cards if c["state"] == state]
        entries = "".join(f'<div data-lane="{h(c["lane"])}">{row(c)}</div>' for c in group)
        columns += f'<section><h3>{STATES[state]} <b>{len(group)}</b></h3>{entries}</section>'
    options = "".join(f'<option value="{k}">{v}</option>' for k,v in LANES.items())
    selector = f'<select id="lane" aria-label="{TEAMS}"><option value="">{tr("All departments","Todos los departamentos")}</option>{options}</select>'
    progress = ""
    for milestone in sorted({c["milestone"] for c in cards}):
        total = sum(c["milestone"] == milestone for c in cards)
        done = sum(c["milestone"] == milestone for c in closed)
        progress += f'<span>{h(milestone)} · {done}/{total} {STATES["closed"].lower()}</span>'
    add(B,JOURNAL,BOARD,f'<h1>{BOARD}</h1><div class="filters">{selector}{progress}{mark_all()}</div><div class="board">{columns}</div>')

    if not menus[IDEAS]:
        menus[IDEAS].append("ideas.html")
        add("ideas.html", IDEAS, IDEAS, f"<h1>{IDEAS}</h1>")
    targets = {key: items[0] if items else "index.html" for key,items in menus.items()}
    counters = [(J, len(active), tr("Open cards","Abiertas")),
                (J+"#s-doing",sum(c["state"]=="doing" for c in cards),STATES["doing"]),
                (A,len(closed),STATES["closed"]),
                (SHIP,sum(len(menus[k]) for k in (PROJECT,IDEAS,RULES)),tr("Documents","Documentos"))]
    stats = "".join(f'<a href="/{url}"><strong>{num}</strong>{label}</a>' for url,num,label in counters)
    now = re.split(r"<h2\b", pages[SHIP][2], maxsplit=2)
    current = "<h2"+now[1] if len(now)>1 else now[0]
    focus = [c for state in ("waiting", "review") for c in active if c["state"] == state]
    home = (f'<section class="hero"><small>{tr("Project wiki","Wiki del proyecto")}</small><h1>{NAME}</h1>'
            f'<div class="shortcuts">{link(B,BOARD)}{link(ROAD,pages[ROAD][1])}{link(targets[IDEAS],IDEAS)}</div></section>'
            f'<div class="stats">{stats}</div><div class="split"><section>{current}{link(SHIP,pages[SHIP][1]+" →")}</section>'
            f'<section><h2>{tr("Needs your input","Pendiente de ti")}</h2>'
            + mark_all() + ("".join(map(row,focus)) or tr("Nothing pending","Nada pendiente"))+"</section></div>")
    add("index.html",HOME,HOME,home)

    # Include the entire review index even on filtered pages. Never edit cards from a browser.
    review = {f'{c["id"]:04d}': [c["title"], c.get("marked", False)]
              for c in active if c["state"] == "review"}
    encoded = h(json.dumps(review, ensure_ascii=False))
    store_key = h(CONFIG["slug"])
    output = {"search.json": json.dumps(index,ensure_ascii=False).encode()}
    for file in ("wiki.css","wiki.js","landscape.svg"):
        output[file] = (TOOLS/file).read_bytes()
    search = tr("Search the wiki", "Buscar en la wiki")
    for key,(section,title,body,selected,toc) in pages.items():
        top = "".join(link(path,label,label==section) for label,path in targets.items())
        sidebar = ""
        if section != HOME:
            items = "".join(link(path,pages[path][1],path==selected) for path in menus[section])
            sidebar = f'<aside><small>{section}</small>{items}</aside>'
        outline = f'<aside class="outline"><small>{tr("On this page","En esta página")}</small>{toc}</aside>' if toc else ""
        layout = "home" if section==HOME else "layout" + (" withtoc" if toc else "")
        crumb = f'<div class="crumb">{link(targets[section],section)} / {h(title)}</div>' if sidebar else ""
        page = f'''<!doctype html><html lang="{LANG}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(title)} · {NAME}</title><link rel="stylesheet" href="/wiki.css">
<script src="/wiki.js" defer></script></head><body data-wiki="{store_key}" data-review="{encoded}">
<header><div class="bar"><a href="/" class="brand"><i>✦</i>{NAME} <span> / Wiki</span></a>
<button id="theme" aria-label="{tr("Toggle theme","Cambiar tema")}">◐</button>
<div class="search"><input id="find" type="search" aria-label="{search}" placeholder="{search}   /" autocomplete="off">
<div id="results" aria-live="polite" hidden></div></div></div>
<nav>{top}</nav></header><main class="{layout}">{sidebar}<article>{crumb}{body}</article>{outline}</main></body></html>'''
        output[key] = page.encode()
    return output


_lock = Lock()
_cached = None
_signature = None


def pages():
    global _cached, _signature
    with _lock:
        sources = [ROOT/"cards.json", *sorted((ROOT/"docs").rglob("*.md")),
                   *(TOOLS/x for x in ("wiki.css","wiki.js","landscape.svg"))]
        signature = tuple((path,path.stat().st_mtime_ns) for path in sources)
        if signature != _signature:
            _cached = render()
            _signature = signature
        return _cached


def build():
    for key,value in pages().items():
        target = ROOT/"site"/key
        target.parent.mkdir(exist_ok=True,parents=True)
        target.write_bytes(value)


class Wiki(BaseHTTPRequestHandler):
    def do_GET(self):
        key = unquote(urlsplit(self.path).path).lstrip("/") or "index.html"
        content = pages().get(key)
        kind = {"wiki.js":"text/javascript","wiki.css":"text/css","landscape.svg":"image/svg+xml"}.get(key) or mimetypes.guess_type(key)[0] or "application/octet-stream"
        if key.startswith("img/"):
            path = (ROOT/key).resolve()
            if path.parent == ROOT/"img" and path.is_file():
                content = path.read_bytes()
        if content is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type",kind+("; charset=utf-8" if kind.startswith("text/") else ""))
        self.send_header("Content-Length",str(len(content)))
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'self'; frame-ancestors 'none'; object-src 'none'")
        self.end_headers()
        self.wfile.write(content)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("port",type=int,nargs="?",default=CONFIG["port"])
    p.add_argument("--build",action="store_true")
    args=p.parse_args()
    build()
    if not args.build:
        ThreadingHTTPServer(("127.0.0.1",args.port),Wiki).serve_forever()
