"""Build the local project journal and serve its rendered pages on loopback."""
import argparse
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import mimetypes
from pathlib import Path
from urllib.parse import unquote, urlsplit
import markdown

ROOT=Path(__file__).resolve().parents[1]
CONFIG=json.loads((ROOT/"config.json").read_text("utf8"))
LANG = CONFIG.get("language", "en")
EN = LANG == "en"
HOME = "Board and journal" if EN else "Tablero y diario"
JOURNAL = "Journal" if EN else "Diario"
PROOF = "View evidence" if EN else "Ver prueba"
STATES = dict(doing="In progress", waiting="Waiting for input", review="Ready for review",
              queued="Queued", later="Later", closed="Closed") if EN else dict(doing="En marcha",waiting="Esperan respuesta",review="Para revisar",
            queued="En cola",later="Después",closed="Cerrado")
STYLE="""body{font:17px/1.6 system-ui;margin:auto;max-width:1060px;padding:3vw;background:#f6f4ec;color:#162f32}
header,nav{display:flex;flex-wrap:wrap;gap:1em;align-items:center}header{justify-content:space-between}
a{color:#00665d;text-underline-offset:4px}header b{font:700 2em Georgia}
nav{padding:1em 0;border-bottom:1px solid #acbdb8}
article{background:white;border-left:4px solid #007366;padding:1em;margin:.7em 0;overflow-wrap:anywhere}
h1,h2{font-family:Georgia}small{color:#765124}main{max-width:80ch}img{max-width:100%}"""


def pages():
    docs=sorted((ROOT/"docs").rglob("*.md"))
    links=[]
    result={}
    for path in docs:
        rel=path.relative_to(ROOT/"docs").with_suffix(".html").as_posix()
        source=path.read_text("utf-8-sig")
        links.append('<a href="/Docs/'+escape(rel)+'">'+escape(source.splitlines()[0].lstrip("# "))+'</a>')
        result["Docs/"+rel]=markdown.markdown(source.replace(".md)",".html)"), extensions=["tables","fenced_code"])
    cards=json.loads((ROOT/"cards.json").read_text("utf8"))["cards"]
    board=""
    for state,label in STATES.items():
        group=[c for c in cards if c["state"]==state]
        board+=f"<h2>{label} · {len(group)}</h2>"
        for c in group:
            board+=f'<article id="c{c["id"]}"><small>#{c["id"]:04d} · {escape(c["lane"])} · {escape(c["milestone"])}</small><br><b>{escape(c["title"])}</b>'
            for line in c["quotes"]+[n["text"] for n in c["notes"]]:
                board+="<p>"+escape(line)+"</p>"
            for proof in c["proofs"]:
                board+='<a href="/'+escape(proof)+'">'+PROOF+'</a> '
            board+="</article>"
    result["index.html"]=result["Docs/ShipBoard.html"]+f"<h1>{JOURNAL}</h1>"+board
    title=escape(CONFIG["name"])
    header=f'<!doctype html><html lang="{LANG}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{STYLE}</style><header><b>{title}</b><a href="/">{HOME}</a></header><nav>{" ".join(links)}</nav>'
    return {k:(header+"<main>"+v+"</main></html>").encode() for k,v in result.items()}


def build():
    for key,value in pages().items():
        target=ROOT/"site"/key
        target.parent.mkdir(exist_ok=True,parents=True)
        target.write_bytes(value)


class Wiki(BaseHTTPRequestHandler):
    def do_GET(self):
        key=unquote(urlsplit(self.path).path).lstrip("/") or "index.html"
        content=pages().get(key)
        kind="text/html; charset=utf-8"
        if key.startswith("img/"):
            path=(ROOT/key).resolve()
            if path.parent==ROOT/"img" and path.is_file():
                content=path.read_bytes()
                kind=mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if content is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(content)))
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Security-Policy","default-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(content)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("port",type=int,nargs="?",default=CONFIG["port"])
    p.add_argument("--build",action="store_true")
    args=p.parse_args()
    build()
    if not args.build:
        HTTPServer(("127.0.0.1",args.port),Wiki).serve_forever()
