"""Give a project its own wiki identity when its idea and concept are ready."""
import argparse
import colorsys
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
FONTS = {"technical": 'Bahnschrift,"Segoe UI",sans-serif', "editorial": 'Georgia,serif',
         "rounded": '"Trebuchet MS",system-ui,sans-serif'}


def color(h, s, v):
    return "#" + "".join(f"{round(c*255):02x}" for c in colorsys.hsv_to_rgb(h, s, v))


def palette(source, digest):
    hue = int(digest[:6], 16)/0xffffff
    try:
        from PIL import Image
        with Image.open(source) as image:
            image.thumbnail((96, 96))
            colors = image.convert("RGB").quantize(12).convert("RGB").getcolors()
            samples = [(n, *colorsys.rgb_to_hsv(*(c/255 for c in rgb))) for n, rgb in colors]
            hue = max(samples, key=lambda x: x[0]*x[2]*x[3])[1]
    except ImportError:
        pass
    return color(hue, .69, .21), color((hue+.48)%1, .53, 1)


def validate(source, tagline, focus):
    source = source.resolve(strict=True)
    suffix = source.suffix.lower()
    if suffix not in (".png", ".webp", ".jpg", ".jpeg") or not source.is_file() or source.stat().st_size == 0:
        raise ValueError("Provide the approved game concept as a local image")
    if not tagline.strip() or len(tagline)>88 or not 0 <= focus <= 100:
        raise ValueError("Use a short project tagline and a focal point from 0 to 100")
    with source.open("rb") as stream:
        head = stream.read(12)
    if not ((suffix == ".png" and head.startswith(b"\x89PNG\r\n\x1a\n")) or
            (suffix in (".jpg", ".jpeg") and head.startswith(b"\xff\xd8\xff")) or
            (suffix == ".webp" and head.startswith(b"RIFF") and head[8:] == b"WEBP")):
        raise ValueError("Check the concept image type")
    try:
        from PIL import Image
        with Image.open(source) as image:
            image.verify()
    except ImportError:
        pass
    return source


def apply(source, tagline, style, sky, accent, focus):
    source = validate(source, tagline, focus)
    suffix = source.suffix.lower()
    digest = sha256(source.read_bytes()).hexdigest()
    img = ROOT/"img"
    img.mkdir(exist_ok=True)
    if img.resolve() != img:
        raise ValueError("Linked image folder")
    if source.parent == img and re.fullmatch(r"[a-zA-Z0-9_-]+\.[a-zA-Z]+", source.name):
        owned = source
    else:
        owned = img/("concept-"+digest[:20]+suffix)
        if not owned.exists():
            shutil.copyfile(source, owned)
    if owned.resolve() != owned or sha256(owned.read_bytes()).hexdigest() != digest:
        raise ValueError("Check the concept copy")
    base, highlight = palette(owned,digest)
    identity = dict(image="img/"+owned.name, tagline=tagline.strip(), style=style,
                    sky=sky or base, accent=accent or highlight, focus=focus, sha256=digest)
    render(ROOT, identity)
    target = ROOT/"identity.json"
    temp = target.with_suffix(".tmp")
    temp.write_text(json.dumps(identity,indent=2,ensure_ascii=False)+"\n","utf8")
    temp.replace(target)
    return identity


def render(root, obj):
    if not obj:
        return "", ""
    image = obj["image"]
    if not (re.fullmatch(r"img/[a-zA-Z0-9_-]+\.(png|jpe?g|webp)", image, re.I)
            and (root/image).is_file() and (root/image).resolve()==root/image):
        raise ValueError("Missing or invalid concept")
    if sha256((root/image).read_bytes()).hexdigest() != obj["sha256"]:
        raise ValueError("Concept image changed")
    sky, accent = obj["sky"], obj["accent"]
    if not all(re.fullmatch(r"#[a-fA-F0-9]{6}", x) for x in (sky,accent)):
        raise ValueError("Use six-digit hex colors")
    font, focus = FONTS[obj["style"]], int(obj["focus"])
    css = f"""
:root {{ --sky:{sky}; --amber:{accent}; --display:{font}; --art-focus:{focus}%; }}
.hero {{ --art:url(/{image}); }}
:root:not([data-theme=dark]) {{ --link:color-mix(in srgb,{sky} 80%,{accent}); --soft:color-mix(in srgb,{accent} 22%,var(--paper)); --heading:{sky}; }}
:root[data-theme=dark] {{ --soft:color-mix(in srgb,{accent} 15%,{sky}); --gold:{accent}; --link:color-mix(in srgb,{accent} 75%,white); }}
.hero small {{ overflow-wrap:anywhere; }}
"""
    return obj["tagline"], css


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--concept", type=Path, required=True)
    p.add_argument("--tagline", required=True)
    p.add_argument("--style", choices=FONTS, default="technical")
    p.add_argument("--focus", type=int, default=72)
    p.add_argument("--sky")
    p.add_argument("--accent")
    args = p.parse_args()
    apply(args.concept, args.tagline, args.style, args.sky, args.accent, args.focus)
    if (ROOT/"cards.json").is_file():
        from wiki_server import build
        build()
