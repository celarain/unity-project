"""Journal updates are serialized across local workers."""
import argparse
import datetime
import json
import os
from pathlib import Path
import shutil
import uuid

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT/"cards.json"
STATES = ["doing","queued","review","waiting","later","closed"]
LANES = "ceo motor sim red gameplay arte historia audio qa diario".split()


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
        if args.cmd=="seen":
            card["seen"]=True
        if args.cmd=="move":
            if args.proof:
                suffix = args.proof.suffix.lower()
                if suffix not in (".png",".jpg",".webp",".xml",".txt",".pdf"):
                    raise SystemExit("Unsupported proof type")
                rel = "img/%04d-%s%s" % (card["id"],uuid.uuid4().hex,suffix)
                (ROOT/"img").mkdir(exist_ok=True)
                shutil.copyfile(args.proof,ROOT/rel)
                card["proofs"].append(rel)
            if args.state=="review" and not card["proofs"]:
                raise SystemExit("Review requires evidence")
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
    m.add_argument("--proof",type=Path)
    m.add_argument("--note")
    t=sub.add_parser("note")
    t.add_argument("id",type=int)
    t.add_argument("note")
    sub.add_parser("seen").add_argument("id",type=int)
    sub.add_parser("list")
    args=p.parse_args()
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
