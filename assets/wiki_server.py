"""Local, bilingual project handbook and task journal."""
import argparse
import runpy
from functools import lru_cache
from io import BytesIO
from html import escape as h, unescape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import hashlib
from pathlib import Path
import re
from threading import Lock
from urllib.parse import unquote, urljoin, urlsplit
import markdown

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
CONFIG = json.loads((ROOT / "config.json").read_text("utf8"))
LANG = CONFIG.get("language", "en")
NAME = h(CONFIG["name"])
IDENTITY = ROOT/"identity.json"
render_identity = runpy.run_path(str(TOOLS/"identity.py"))["render"]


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


def archived_review(c):
    return c["state"] == "review" and bool(c.get("seen"))


def state_name(c):
    return tr("Reviewed", "Revisada") if archived_review(c) else STATES[c["state"]]


def viewed(c):
    if archived_review(c):
        return ""
    if c.get("seen"):
        return '<span class="tag">' + tr("Viewed", "Vista") + '</span>'
    if c["state"] != "review":
        return ""
    num = f'{c["id"]:04d}'
    label = tr("Mark as viewed", "Marcar como vista")
    return (f'<label class="view-label"><input type="checkbox" class="view-toggle" '
            f'data-number="{num}" aria-label="{label} · {num}">{tr("Viewed","Vista")}</label>')


def mark_all():
    return '<button type="button" class="view-all" hidden></button>'


def picture(path):
    return Path(path).suffix.lower() in (".png",".jpg",".webp",".jpeg")


def gallery(c, compact=False):
    labels = c.get("captions", {})
    refs = c.get("captures", [])
    photos = list(dict.fromkeys([p for p in c.get("proofs", []) if picture(p)] + refs))
    if not photos:
        return ""
    def frame(src, index):
        name = labels.get(src) or (tr("Reference","Referencia") if src in refs else tr("Screenshot","Captura")) + f' {index}'
        label = h(name + " · " + c["title"])
        return (f'<a class="frame" href="/{h(src)}" data-label="{h(name)}" title="{label}">'
                f'<img src="/{h(src)}?thumb=1" loading="lazy" decoding="async" alt="{label}"></a>')
    count = len(photos)
    caption = labels.get(photos[0],tr("Reference","Referencia") if photos[0] in refs else "")
    count_label = f'{count} ' + (tr("image","imagen") if count==1 else tr("images","imágenes"))
    if compact:
        return f'<div class="frames tile-shot">{frame(photos[0],1)}<small>{count_label}</small></div>'
    shots = "".join(frame(p,i) for i,p in enumerate(photos[1:],2))
    strip = f'<div class="reel">{shots}</div>' if shots else ""
    return (f'<figure class="frames">{frame(photos[0],1)}'
            f'<figcaption><span>{h(caption)}</span><small>{count_label}</small></figcaption>{strip}</figure>')


def record(c, full=False):
    quotes = "".join(f'<blockquote>{h(quote)}</blockquote>' for quote in c.get("quotes", []))
    notes = list(reversed(c.get("notes", [])))
    def note(n):
        return f'<div class="note"><small>{h(n["time"][:16].replace("T"," "))}</small><p>{h(n["text"])}</p></div>'
    latest = note(notes[0]) if notes else ""
    files = [p for p in c.get("proofs", []) if not picture(p)]
    def report(i,p):
        name = c.get("captions",{}).get(p) or tr("Report","Informe")+f' {i} · {Path(p).suffix[1:].upper()}'
        if p.lower().endswith(".mp4"):
            if not full:
                return f'<a class="watch" href="/{card_path(c)}#film-{i}">▶ {h(name)}</a>'
            image = next((f for f in c.get("proofs", []) if picture(f)), None)
            poster = f' poster="/{h(image)}"' if image else ""
            return (f'<div class="recording" id="film-{i}">{link(p,name)}'
                    f'<video controls playsinline preload="none"{poster} aria-label="{h(name)}" src="/{h(p)}"></video></div>')
        if p.lower().endswith((".wav",".mp3")):
            return f'<div class="recording">{link(p,name)}<audio controls preload="none" aria-label="{h(name)}" src="/{h(p)}"></audio></div>'
        return link(p,name)
    files = "".join(report(i,p) for i,p in enumerate(files,1))
    if files:
        files = '<div class="reports">'+files+'</div>'
    prior = "".join(note(n) for n in notes[1:])
    if not full and (prior or quotes):
        prior = '<details class="history"><summary>'+tr("History", "Historial")+'</summary>'+quotes+prior+'</details>'
        quotes = ""
    if not (latest or quotes or files or prior):
        return ""
    return '<div class="record">'+latest+files+quotes+prior+'</div>'


def row(c, compact=False):
    lane = h(LANES.get(c["lane"], c["lane"]))
    num = f'{c["id"]:04d}'
    shot = gallery(c,compact)
    info = "" if compact else record(c)
    return (f'<div id="n{num}" class="ticket{" pictured" if shot else ""}">'
            f'<a class="ticket-link" href="/{card_path(c)}"><small>#{num} · {lane} · '
            f'{h(c["milestone"])}</small><strong>{h(c["title"])}</strong>'
            f'<span class="tag {c["state"]}">{state_name(c)}</span></a>{viewed(c)}{shot}{info}</div>')


def detail(c):
    back = A if c["state"]=="closed" or archived_review(c) else J
    return (f'<small>#{c["id"]:04d} · {h(LANES.get(c["lane"], c["lane"]))} · {h(c["milestone"])}</small>'
            f'<h1>{h(c["title"])}</h1><span class="tag {c["state"]}">{state_name(c)}</span>'
            + viewed(c) + gallery(c) + record(c,True)
            + link(back+f'#n{c["id"]:04d}',tr("Back to journal","Volver a la tarjeta en el diario")))


def entries_for(cards, state):
    entries = [c for c in cards if c["state"] == state]
    if state in ("review", "doing"):
        def newest(c):
            preview = any(picture(p) for p in c.get("proofs", []))
            return preview, c.get("changed", ""), c["id"]
        entries.sort(key=newest, reverse=True)
    return entries


def groups(cards, states):
    parts = []
    for state in states:
        group = entries_for(cards, state)
        opened = " open" if group else ""
        parts.append(f'<details id="s-{state}"{opened}><summary>{STATES[state]} <b>{len(group)}</b></summary>'
                     + (mark_all() if state=="review" and group else "")
                     + ('<div class="entries">'+"".join(map(row, group))+"</div>" if group else tr("No cards", "Sin tarjetas")) + "</details>")
    return "".join(parts)


def windows_info():
    try:
        data = json.loads((ROOT/"windows.json").read_text("utf-8-sig"))
    except (OSError,ValueError):
        return {}
    return data if isinstance(data,dict) else {}


def release():
    # Only serve a named, checked archive from this project's local package depot.
    data = windows_info()
    revision = data.get("revision")
    name, slug = CONFIG["name"], CONFIG["slug"]
    for value, pattern in ((revision,r"[0-9a-f]{7,40}"), (data.get("sha256"),r"[0-9a-fA-F]{64}"),
                           (name,r"[A-Za-z][A-Za-z0-9]{0,47}"), (slug,r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")):
        if not isinstance(value,str) or not re.fullmatch(pattern,value):
            return None
    if len(slug)>48:
        return None
    stem = name + "-" + revision
    folder = data.get("number", stem)
    if "number" in data and (not isinstance(folder, str) or not re.fullmatch(r"[0-9]{4}", folder) or folder == "0000"):
        return None
    package = ROOT.parent/(slug+"-data")/"Builds"/folder/(stem+"-Windows.zip")
    if not package.is_file() or package.resolve() != package:
        return None
    data["sha256"] = data["sha256"].lower()
    return package, data


def release_clip():
    clip = windows_info().get("clip")
    if isinstance(clip,str) and re.fullmatch(r"[0-9]{4,}-[0-9a-f]{20}\.mp4",clip):
        path = ROOT/"img"/clip
        if path.is_file() and path.resolve() == path:
            return path
    return None


def quick_links(pages, journal=False):
    items = []
    order = ("Docs/Gallery.html","Docs/Galeria.html")
    for page in tr(order, order[::-1]):
        if page in pages:
            items.append(link(page,tr("Gallery","Galería")))
            break
    clip = release_clip()
    if clip:
        items.append(link("img/"+clip.name,tr("▶ Play video","▶ Vídeo")))
    current = release()
    if current:
        package, data = current
        items.append(link("builds/"+package.name,tr("↓ Windows ZIP","↓ ZIP de Windows")+(" · "+data["number"] if "number" in data else "")))
    if journal:
        items.append('<button type="button" class="quick-toggle" aria-pressed="false">'+tr("Quick view","Vista rápida")+'</button>')
    return '<div class="quick-links">' + "".join(items) + '</div>' if items else ""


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
        # Wide tables scroll sideways instead of breaking words.
        body = body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
        heading = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
        title = plain(heading.group(1)) if heading else path.stem
        add(key, section, title, body, toc=md.toc if "<h2" in body else "")
        menus[section].append(key)

    try:
        identity = json.loads(IDENTITY.read_text("utf8")) if IDENTITY.is_file() else {}
        tagline, identity_css = render_identity(ROOT, identity)
        # render_identity has checked the icon path and digest.
        favicon = f'<link rel="icon" type="image/png" href="/{h(identity["icon"])}">' if identity.get("icon") else ""
    except (OSError, KeyError, TypeError, ValueError):
        # A damaged theme must never make cards or build downloads inaccessible.
        tagline, identity_css, favicon = "", "", ""
    cards = json.loads((ROOT/"cards.json").read_text("utf8"))["cards"]
    reviewed = [c for c in cards if archived_review(c)]
    visible = [c for c in cards if not archived_review(c)]
    active = [c for c in visible if c["state"] != "closed"]
    closed = [c for c in cards if c["state"] == "closed"]
    for c in cards:
        add(card_path(c), JOURNAL, f'#{c["id"]:04d} · {c["title"]}', detail(c), A if c in closed or archived_review(c) else J)
    gallery = quick_links(pages,True)
    add(J,JOURNAL,CARDS, f'<h1>{CARDS}</h1>'+gallery+groups(active, list(STATES)[:-1]))
    history = f'<details id="s-reviewed" open><summary>{tr("Reviewed","Revisadas")} <b>{len(reviewed)}</b></summary>'
    history += "".join(map(row, reversed(reviewed))) + "</details>"
    add(A,JOURNAL,ARCHIVE,f'<h1>{ARCHIVE}</h1>'+history+groups(closed, ["closed"]))

    teams = ""
    for lane, title in LANES.items():
        subset = [c for c in visible if c["lane"] == lane]
        path = f"journal/lanes/{lane}.html"
        teams += f'<li>{link(path, title)}<b>{len(subset)}</b></li>'
        add(path,JOURNAL,title,f'<h1>{h(title)}</h1>'+groups(subset,STATES),T)
    add(T,JOURNAL,TEAMS,f'<h1>{TEAMS}</h1><ul class="teams">{teams}</ul>')

    columns = ""
    for state in ("queued","doing","review","waiting","later","closed"):
        group = entries_for(visible, state)
        entries = "".join(f'<div data-lane="{h(c["lane"])}">{row(c,True)}</div>' for c in group)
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
                (A,len(closed)+len(reviewed),ARCHIVE),
                (SHIP,sum(len(menus[k]) for k in (PROJECT,IDEAS,RULES)),tr("Documents","Documentos"))]
    stats = "".join(f'<a href="/{url}"><strong>{num}</strong>{label}</a>' for url,num,label in counters)
    now = re.split(r"<h2\b", pages[SHIP][2], maxsplit=2)
    current = "<h2"+now[1] if len(now)>1 else now[0]
    focus = [c for state in ("waiting", "review") for c in active if c["state"] == state]
    # The summary is shown outside the document, so resolve links against its actual location.
    current = re.split(r"<h3\b", current, maxsplit=1)[0]
    current = re.sub(r'(href|src)="([^"]+)"',lambda m: f'{m[1]}="{h(urljoin("/"+SHIP,unescape(m[2])))}"',current)
    home = (f'<section class="hero"><small>{h(tagline) if tagline else tr("Project wiki","Wiki del proyecto")}</small><h1>{NAME}</h1>'
            f'<div class="shortcuts">{link(B,BOARD)}{link(ROAD,tr("Roadmap","Hoja de ruta"))}{link(targets[IDEAS],IDEAS)}</div></section>'
            f'{quick_links(pages)}<div class="stats">{stats}</div><div class="split"><section>{current}{link(SHIP,pages[SHIP][1]+" →")}</section>'
            f'<section><h2>{tr("Needs your input","Pendiente de ti")}</h2>'
            + mark_all() + ("".join(row(c,True) for c in focus) or tr("Nothing pending","Nada pendiente"))+"</section></div>")
    add("index.html",HOME,HOME,home)

    # Include the entire review index even on filtered pages. Never edit cards from a browser.
    review = {f'{c["id"]:04d}': [c["title"], c.get("marked", False), c.get("delivery", 0)]
              for c in active if c["state"] == "review"}
    encoded = h(json.dumps(review, ensure_ascii=False))
    store_key = h(CONFIG["slug"])
    output = {"search.json": json.dumps(index,ensure_ascii=False).encode()}
    # The public index remains [title, marked]. Only the browser needs the delivery counter.
    public = {number: item[:2] for number,item in review.items()}
    output["journal/reviews.json"] = json.dumps(public,ensure_ascii=False).encode()
    for file in ("wiki.css","wiki.js","landscape.svg"):
        output[file] = (TOOLS/file).read_bytes()
    output["wiki.css"] += identity_css.encode()
    search = tr("Search the wiki", "Buscar en la wiki")
    digest = hashlib.sha256(Path(__file__).read_bytes())
    digest.update(encoded.encode())
    for content in output.values():
        digest.update(content)
    for page in pages.values():
        digest.update(page[2].encode())
    rev = digest.hexdigest()[:16]
    output["journal/revision.txt"]=rev.encode()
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
<title>{h(title)} · {NAME}</title><link rel="stylesheet" href="/wiki.css">{favicon}
<script src="/wiki.js" defer></script></head><body data-revision="{rev}" data-wiki="{store_key}" data-review="{encoded}">
<header><div class="bar"><a href="/" class="brand"><i>✦</i>{NAME} <span> / Wiki</span></a>
<button id="theme" aria-label="{tr("Toggle theme","Cambiar tema")}">◐</button>
<div class="search"><input id="find" type="search" aria-label="{search}" placeholder="{search}   /" autocomplete="off">
<div id="results" aria-live="polite" hidden></div></div></div>
<nav>{top}</nav></header><main class="{layout}">{sidebar}<article>{crumb}{body}</article>{outline}</main></body></html>'''
        # Load the leading evidence before the first paint, defer the rest of the journal.
        output[key] = page.replace('loading="lazy" decoding="async"','loading="eager" fetchpriority="high"',4).encode()
    return output


_lock = Lock()
_cached = None
_signature = None


def pages():
    global _cached, _signature
    with _lock:
        sources = [ROOT/"cards.json", *ROOT.glob("windows.json"), *sorted((ROOT/"docs").rglob("*.md")),
                   *(TOOLS/x for x in ("wiki.css","wiki.js","landscape.svg"))]
        if IDENTITY.is_file():
            sources.append(IDENTITY)
        # A build or clip may arrive independently of the manifest.
        current, clip = release(), release_clip()
        if current:
            sources.append(current[0])
        if clip:
            sources.append(clip)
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


@lru_cache(maxsize=64)
def thumbnail(filename, stamp):
    """Bounded memory cache. No persistent derivative files or edits to original art."""
    try:
        from PIL import Image, ImageOps
        with Image.open(filename) as image:
            if image.width*image.height > 42000000:
                return None
            image.thumbnail((560, 350))
            out = BytesIO()
            ImageOps.exif_transpose(image).save(out, "WEBP", quality=83)
            return out.getvalue()
    except (ImportError, OSError, ValueError, KeyError):
        return None


class Wiki(BaseHTTPRequestHandler):
    def video(self,path):
        size = path.stat().st_size
        start, end = 0, size-1
        segment = re.fullmatch(r"bytes=([0-9]{0,16})-([0-9]{0,16})", self.headers.get("Range",""))
        if segment:
            a,b = segment.groups()
            if a:
                start = int(a)
                if b:
                    end = min(end,int(b))
            else:
                start = max(0,size-int(b or 0))
            if start>end:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.send_header("Content-Length","0")
                self.end_headers()
                return
        self.send_response(206 if segment else 200)
        self.send_header("Content-Type",{".mp4":"video/mp4",".mp3":"audio/mpeg",".wav":"audio/wav",".ogg":"audio/ogg"}[path.suffix.lower()])
        self.send_header("Accept-Ranges","bytes")
        if segment:
            self.send_header("Content-Range",f"bytes {start}-{end}/{size}")
        remaining = end-start+1
        self.send_header("Content-Length",str(remaining))
        self.send_header("Cache-Control","private, max-age=86400")
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        try:
            with path.open("rb") as file:
                file.seek(start)
                while remaining:
                    data = file.read(min(remaining,128*1024))
                    if not data:
                        break
                    self.wfile.write(data)
                    remaining -= len(data)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):
            pass

    def do_GET(self):
        key = unquote(urlsplit(self.path).path).lstrip("/") or "index.html"
        if key.startswith("builds/"):
            current = release()
            if current and key=="builds/"+current[0].name:
                path, data = current
                with path.open("rb") as file:
                    digest = hashlib.sha256()
                    for block in iter(lambda: file.read(1024*1024),b""):
                        digest.update(block)
                    if digest.hexdigest()!=data["sha256"]:
                        self.send_error(409)
                        return
                    size = file.tell()
                    file.seek(0)
                    self.send_response(200)
                    self.send_header("Content-Type","application/zip")
                    self.send_header("Content-Disposition",f'attachment; filename="{path.name}"')
                    self.send_header("Content-Length",str(size))
                    self.send_header("X-Content-Type-Options","nosniff")
                    self.end_headers()
                    try:
                        for block in iter(lambda: file.read(128*1024),b""):
                            self.wfile.write(block)
                    except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):
                        pass
                return
            self.send_error(404)
            return
        content = pages().get(key)
        kind = {"wiki.js":"text/javascript","wiki.css":"text/css","landscape.svg":"image/svg+xml"}.get(key) or mimetypes.guess_type(key)[0] or "application/octet-stream"
        if key.startswith("img/"):
            path = (ROOT/key).resolve()
            if path.parent == ROOT/"img" and path == ROOT/key and path.is_file():
                if path.suffix.lower() in (".mp4",".mp3",".wav",".ogg"):
                    return self.video(path)
                if picture(key) and urlsplit(self.path).query == "thumb=1":
                    content = thumbnail(str(path), path.stat().st_mtime_ns)
                    if content:
                        kind = "image/webp"
                if not content:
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
