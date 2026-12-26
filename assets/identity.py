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


def own(source, prefix):
    """Keep a wiki-owned copy of a local image in img/ and return it with its digest."""
    digest = sha256(source.read_bytes()).hexdigest()
    img = ROOT/"img"
    img.mkdir(exist_ok=True)
    if img.resolve() != img:
        raise ValueError("Linked image folder")
    if source.parent == img and re.fullmatch(r"[a-zA-Z0-9_-]+\.[a-zA-Z]+", source.name):
        owned = source
    else:
        owned = img/(prefix+"-"+digest[:20]+source.suffix.lower())
        if not owned.exists():
            shutil.copyfile(source, owned)
    if owned.resolve() != owned or sha256(owned.read_bytes()).hexdigest() != digest:
        raise ValueError("Check the image copy")
    return owned, digest


def validate_icon(source):
    """A square PNG of at least 32 px serves as favicon and as the masthead mark."""
    source = source.resolve(strict=True)
    with source.open("rb") as stream:
        head = stream.read(24)
    if source.suffix.lower() != ".png" or not head.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Provide the project icon as a local PNG")
    width, height = int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
    if width != height or width < 32:
        raise ValueError("Use a square icon of at least 32 px")
    return source


def apply(source, tagline, style, sky, accent, focus, icon=None):
    source = validate(source, tagline, focus)
    owned, digest = own(source, "concept")
    base, highlight = palette(owned,digest)
    identity = dict(image="img/"+owned.name, tagline=tagline.strip(), style=style,
                    sky=sky or base, accent=accent or highlight, focus=focus, sha256=digest)
    if icon:
        mark, mark_digest = own(validate_icon(icon), "icon")
        identity.update(icon="img/"+mark.name, icon_sha256=mark_digest)
    elif (ROOT/"identity.json").is_file():
        # Changing the cover or the colors keeps the icon already chosen.
        previous = json.loads((ROOT/"identity.json").read_text("utf8"))
        if previous.get("icon"):
            identity.update(icon=previous["icon"], icon_sha256=previous.get("icon_sha256"))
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
    icon = obj.get("icon")
    if icon:
        if not (re.fullmatch(r"img/[a-zA-Z0-9_-]+\.png", icon) and (root/icon).is_file()
                and (root/icon).resolve()==root/icon):
            raise ValueError("Missing or invalid icon")
        if sha256((root/icon).read_bytes()).hexdigest() != obj.get("icon_sha256"):
            raise ValueError("Icon image changed")
        css += f".brand i {{ font-size:0; color:transparent; background:url(/{icon}) center / contain no-repeat; }}\n"
    return obj["tagline"], css


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--concept", type=Path, required=True)
    p.add_argument("--tagline", required=True)
    p.add_argument("--style", choices=FONTS, default="technical")
    p.add_argument("--focus", type=int, default=72)
    p.add_argument("--sky")
    p.add_argument("--accent")
    p.add_argument("--icon", type=Path, help="Square PNG for the browser tab and the masthead mark")
    args = p.parse_args()
    apply(args.concept, args.tagline, args.style, args.sky, args.accent, args.focus, args.icon)
    if (ROOT/"cards.json").is_file():
        from wiki_server import build
        build()
