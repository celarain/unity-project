"""Journal updates are serialized across local workers."""
import argparse
import datetime
import json
import os
from pathlib import Path
import shutil
import hashlib

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT/"cards.json"
STATES = ["doing","queued","review","waiting","later","closed"]
LANES = "ceo motor sim red gameplay arte historia audio qa diario".split()


MEDIA = (".png",".jpg",".webp",".jpeg")
PROOFS = MEDIA + (".xml",".txt",".pdf",".wav",".mp3",".mp4")


def attachments(c, args):
    # Supplementary evidence keeps the reader's acknowledgement. A new review resets it.
    pictures = args.capture or []
    files = args.proof or []
    labels = args.caption or []
    if labels and len(labels) != len(files):
        raise SystemExit("Supply one --caption per --proof")
    if args.cmd == "attach" and not pictures and not files:
        raise SystemExit("Supply --capture or --proof")
    for paths, allowed in ((pictures, MEDIA), (files, PROOFS)):
        for p in paths:
            if not p.is_file() or p.suffix.lower() not in allowed:
                raise SystemExit(f"Unsupported or missing evidence: {p}")
    if args.cmd == "move" and args.state == "review" and not (files or c.get("proofs")):
        raise SystemExit("Review requires evidence")
    cover = args.front or (args.cmd == "move" and args.state == "review")
    for key, items in (("captures", pictures), ("proofs", files)):
        for i, p in enumerate(items):
            dest = ROOT/"img"
            dest.mkdir(exist_ok=True)
            if p.resolve().parent == dest.resolve():
                target = p
            else:
                hasher = hashlib.sha256()
                with p.open("rb") as source:
                    for part in iter(lambda:source.read(1024*1024),b""):
                        hasher.update(part)
                digest = hasher.hexdigest()[:20]
                target = dest/f"{c['id']:04d}-{digest}{p.suffix.lower()}"
                # Reuse only verified copies. Each card keeps its own labels.
                for prior in sorted(dest.glob("[0-9][0-9][0-9][0-9]*-"+digest+p.suffix.lower())):
                    if prior.resolve() != prior or not prior.is_file() or not prior.name.split("-")[0].isdigit():
                        continue
                    check = hashlib.sha256()
                    with prior.open("rb") as existing:
                        for part in iter(lambda:existing.read(1024*1024),b""):
                            check.update(part)
                    if check.digest() == hasher.digest():
                        target = prior
                        break
                else:
                    if os.path.lexists(target):
                        raise SystemExit("Existing proof has unexpected content")
                    shutil.copyfile(p,target)
            rel = "img/" + target.name
            entries = c.setdefault(key,[])
            if rel not in entries:
                entries.append(rel)
            if cover and key == "proofs" and p.suffix.lower() in MEDIA:
                entries.remove(rel)
                entries.insert(0,rel)
                cover = False
            if key == "proofs" and labels:
                c.setdefault("captions",{})[rel] = labels[i]


def update(args):
    db = json.loads(FILE.read_text("utf8")) if FILE.exists() else {"version":1,"next":1,"cards":[]}
    if args.cmd == "new":
        card = dict(id=db["next"],title=args.title,lane=args.lane,state=args.state,
                    milestone=args.milestone,quotes=[args.quote] if args.quote else [],notes=[],proofs=[])
        db["next"] += 1
        db["cards"].append(card)
    else:
        card = next((c for c in db["cards"] if c["id"]==args.id),None)
        if card is None:
            raise SystemExit("Unknown card")
        if args.cmd=="retitle":
            if card["state"] not in ("queued","doing","waiting","later") or card.get("delivery") or not args.title.strip():
                raise SystemExit("Only retitle an unsubmitted task")
            card["title"] = args.title.strip()
        if args.cmd=="seen":
            card["seen"]=True
        if args.cmd in ("attach","move"):
            attachments(card,args)
        if args.cmd=="move":
            if args.state=="review":
                # A resubmission can reuse both the proof and the timestamp.
                card["delivery"] = card.get("delivery",0) + 1
                card.pop("seen",None)
            card.pop("marked",None)
            if args.state=="review" and getattr(args,"marked",False):
                card["marked"]=True
            card["state"]=args.state
    card["changed"]=datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    if getattr(args,"note",None):
        card["notes"].append(dict(time=card["changed"],text=args.note))
    temp=FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(db,ensure_ascii=False,indent=2)+"\n","utf8")
    os.replace(temp,FILE)
    print(card["id"],card["state"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    n=sub.add_parser("new")
    n.add_argument("--lane",choices=LANES,required=True)
    n.add_argument("--title",required=True)
    n.add_argument("--milestone",default="H0")
    n.add_argument("--quote")
    n.add_argument("--state",choices=["queued","doing","waiting","later"],default="queued")
    n.add_argument("--note")
    m=sub.add_parser("move")
    m.add_argument("id",type=int)
    m.add_argument("state",choices=STATES)
    m.add_argument("--marked",action="store_true",help="Restore a lost browser check when moving to review")
    a=sub.add_parser("attach",help="Add evidence to an existing record without changing its state or seen flag")
    a.add_argument("id",type=int)
    for parser in (a,m):
        parser.add_argument("--front","--cover",action="store_true",help="Show the first image before existing proof")
        parser.add_argument("--proof",type=Path,action="append")
        parser.add_argument("--caption",action="append")
        parser.add_argument("--capture",type=Path,action="append",help="User-provided reference")
        parser.add_argument("--note")
    r=sub.add_parser("retitle", help="Update the scope of an unsubmitted task")
    r.add_argument("id",type=int)
    r.add_argument("--title",required=True)
    r.add_argument("--note")
    t=sub.add_parser("note")
    t.add_argument("id",type=int)
    t.add_argument("note")
    sub.add_parser("seen").add_argument("id",type=int)
    sub.add_parser("list")
    m.add_argument("--clean", action="store_true", help="Finish a review and remove verified temporary captures")
    args=p.parse_args()
    if getattr(args, "clean", False) and args.state not in ("review", "closed"):
        p.error("--clean requires review or closed")
    if args.cmd=="list":
        for c in json.loads(FILE.read_text("utf8"))["cards"]:
            print(c["id"],c["state"],c["lane"],c["title"])
    else:
        lock=FILE.with_suffix(".lock")
        lock.touch(exist_ok=False)
        try:
            update(args)
        finally:
            lock.unlink()
        from wiki_server import build
        build()
        if args.cmd == "move" and args.clean:
            from clean_captures import clean
            clean([args.id], apply=True)
        elif args.cmd == "move" and args.state in ("review", "closed"):
            # The journal already owns the evidence. A failed cleanup never undoes the move.
            try:
                from clean_captures import clean
                clean([args.id], apply=True, lighten=True)
            except Exception as error:
                print(f"Captures/{args.id:04d} not emptied: {error}")
