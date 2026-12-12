#!/usr/bin/env python3
"""
graphic_engine.py : moteur de rendu des visuels, bannières et carrousels de Motivy Studio.

Principes :
- typographie embarquée (Poppins, IBM Plex Mono) : rendu identique sous Windows et Linux ;
- icônes vectorielles dessinées en suréchantillonnage (aucun emoji, aucun glyphe système) ;
- mise en page calculée selon le format (bannière ou vertical) et les zones masquées
  par chaque plateforme ;
- le texte est ajusté (taille, puis éléments secondaires) pour ne jamais déborder.
"""

import math, os, re
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
from motivy_local.config import DONNEES_STUDIO

BASE_DIR = Path(__file__).parent
ASSETS_DIR = BASE_DIR / "assets"
OUTPUTS_DIR = (DONNEES_STUDIO or BASE_DIR) / "outputs"
FONTS_DIR = BASE_DIR / "fonts"
OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

# Tailles officielles par plateforme
PLATFORM_SIZES = {
    # Visuels & Carrousels
    "square_post":       (1080, 1080),  # 1:1 Instagram / LinkedIn / Facebook
    "portrait_post":     (1080, 1350),  # 4:5 Post Carrousel / Affiche
    "story_vertical":    (1080, 1920),  # 9:16 Story / Reel / TikTok
}

# Aucun contenu imposé : surtitre, tags et bouton d'appel viennent de la demande (ou du profil).
WHITE = (255, 255, 255)
SS = 4  # facteur de suréchantillonnage des formes et icônes

# ─────────────────────────────────────────────────────────────────────────────
# Polices
# ─────────────────────────────────────────────────────────────────────────────

FONT_FILES = {
    "light":     "Poppins-Light.ttf",
    "regular":   "Poppins-Regular.ttf",
    "medium":    "Poppins-Medium.ttf",
    "semibold":  "Poppins-SemiBold.ttf",
    "bold":      "Poppins-Bold.ttf",
    "black":     "Poppins-ExtraBold.ttf",
    "heavy":     "Poppins-Black.ttf",
    "mono":      "IBMPlexMono-Medium.ttf",
    "mono_bold": "IBMPlexMono-SemiBold.ttf",
}
_WIN = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
_LNX = Path("/usr/share/fonts/truetype")
_SYSTEM_FALLBACK = {
    "sans": [_WIN / "segoeuib.ttf", _WIN / "arialbd.ttf", _LNX / "liberation/LiberationSans-Bold.ttf",
             _LNX / "dejavu/DejaVuSans-Bold.ttf"],
    "mono": [_WIN / "consola.ttf", _LNX / "liberation/LiberationMono-Regular.ttf",
             _LNX / "dejavu/DejaVuSansMono.ttf"],
}


@lru_cache(maxsize=512)
def font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    size = max(8, int(size))
    family = "mono" if weight.startswith("mono") else "sans"
    for p in [FONTS_DIR / FONT_FILES.get(weight, FONT_FILES["regular"])] + _SYSTEM_FALLBACK[family]:
        if p.exists():
            try:
                return ImageFont.truetype(str(p), size)
            except OSError:
                pass
    return ImageFont.load_default(size)

# Police des titres : Poppins par défaut, Fredoka (ronde) pour le style creme_ambre
TITLE_FAMILY: ContextVar[str] = ContextVar("title_family", default="sans")
# Contour du portrait : "" (aucun) ou "marker" (trait de feutre blanc), choisi par visuel
AVATAR_OUTLINE: ContextVar[str] = ContextVar("avatar_outline", default="")
# Logo clair sur fond sombre : variante « _white » du logo si elle existe
LOGO_ON_DARK: ContextVar[bool] = ContextVar("logo_on_dark", default=False)
ROUND_FONT = FONTS_DIR / "Fredoka.ttf"
JAKARTA_FONT = FONTS_DIR / "PlusJakartaSans.ttf"
_JAKARTA_WEIGHTS = {"light": b"Regular", "regular": b"Medium", "medium": b"SemiBold", "semibold": b"Bold",
                    "bold": b"Bold"}
_ROUND_WEIGHTS = {"light": b"Regular", "regular": b"Medium", "medium": b"SemiBold"}


@lru_cache(maxsize=256)
def _round_font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(ROUND_FONT), max(8, int(size)))
    f.set_variation_by_name(_ROUND_WEIGHTS.get(weight, b"Bold"))
    return f


@lru_cache(maxsize=256)
def _jakarta_font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(JAKARTA_FONT), max(8, int(size)))
    f.set_variation_by_name(_JAKARTA_WEIGHTS.get(weight, b"ExtraBold"))
    return f


def title_font(weight: str, size: int) -> ImageFont.FreeTypeFont:
    """Police des titres selon le style en cours de rendu."""
    family = TITLE_FAMILY.get()
    if family == "round" and ROUND_FONT.exists():
        return _round_font(weight, int(size))
    if family == "jakarta" and JAKARTA_FONT.exists():
        return _jakarta_font(weight, int(size))
    return font(weight, size)


def styled(render):
    """Applique la police de titre du style (slug en 1er argument) pendant le rendu."""
    def wrapper(slug, *args, **kwargs):
        cfg = args[0] if args and isinstance(args[0], dict) else {}
        family = "round" if slug in ROUND_TITLE_STYLES else "jakarta" if slug in JAKARTA_TITLE_STYLES else "sans"
        token = TITLE_FAMILY.set(family)
        outline = AVATAR_OUTLINE.set(cfg.get("outline") or "")
        dark = LOGO_ON_DARK.set(slug not in LIGHT_STYLES)
        try:
            return render(slug, *args, **kwargs)
        finally:
            TITLE_FAMILY.reset(token)
            AVATAR_OUTLINE.reset(outline)
            LOGO_ON_DARK.reset(dark)
    return wrapper

# ─────────────────────────────────────────────────────────────────────────────
# Couleurs & texte
# ─────────────────────────────────────────────────────────────────────────────

def hex_rgb(c, default=None):
    try:
        c = str(c).lstrip("#")
        if len(c) == 3:
            c = "".join(2 * x for x in c)
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    except (ValueError, TypeError):
        return default


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def rgba(c, a=255):
    return (*c[:3], a)


def tw(f, text):
    return f.getlength(text)


FR_PUNCT = re.compile(r" ([?!:;»])|(«) ")


def nbsp(text):
    """Typographie française : espace insécable avant ? ! : ; » et après « (évite un signe
    seul en début de ligne)."""
    return FR_PUNCT.sub(lambda m: f" {m.group(1)}" if m.group(1) else f"{m.group(2)} ", str(text))


def wrap(f, text, max_w):
    lines = []
    for paragraph in str(text or "").splitlines():
        cur = ""
        for word in nbsp(paragraph).split(" "):
            if not word:
                continue
            trial = f"{cur} {word}".strip()
            if not cur or tw(f, trial) <= max_w:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def ellipsize(f, text, max_w):
    if tw(f, text) <= max_w:
        return text
    while text and tw(f, text + "…") > max_w:
        text = text[:-1].rstrip()
    return text + "…"


def clamp_lines(f, lines, max_lines, max_w):
    if len(lines) <= max_lines:
        return lines
    kept = lines[:max_lines - 1]
    kept.append(ellipsize(f, " ".join(lines[max_lines - 1:]), max_w))
    return kept


def tracked_len(f, text, tracking):
    return sum(f.getlength(ch) for ch in text) + tracking * max(0, len(text) - 1)


def draw_tracked(d, x, y, text, f, fill, tracking, anchor="lm"):
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill, anchor=anchor)
        x += f.getlength(ch) + tracking

# ─────────────────────────────────────────────────────────────────────────────
# Formes anticrénelées & icônes vectorielles
# ─────────────────────────────────────────────────────────────────────────────

def paste_layer(img, layer, x, y):
    """alpha_composite tolérant aux coordonnées hors cadre."""
    x, y = int(round(x)), int(round(y))
    if x < 0:
        layer = layer.crop((-x, 0, layer.width, layer.height)); x = 0
    if y < 0:
        layer = layer.crop((0, -y, layer.width, layer.height)); y = 0
    if layer.width <= 0 or layer.height <= 0 or x >= img.width or y >= img.height:
        return
    img.alpha_composite(layer, (x, y))


def rounded_box(img, box, radius, fill=None, outline=None, width=0):
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    layer = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        [0, 0, w * SS - 1, h * SS - 1], radius=int(radius * SS),
        fill=fill, outline=outline, width=int(width * SS))
    paste_layer(img, layer.resize((w, h), Image.LANCZOS), x0, y0)


def polygon_aa(img, points, color):
    W, H = img.size
    mask = Image.new("L", (W * 2, H * 2), 0)
    ImageDraw.Draw(mask).polygon([(x * 2, y * 2) for x, y in points], fill=255)
    layer = Image.new("RGBA", (W, H), rgba(color))
    layer.putalpha(mask.resize((W, H), Image.LANCZOS))
    img.alpha_composite(layer)


def icon(img, name, cx, cy, size, color, weight=0.1):
    """Icônes dessinées en coordonnées normalisées [0, 1], puis réduites (bords nets)."""
    s = max(6, int(round(size)))
    S_ = s * SS
    layer = Image.new("RGBA", (S_, S_), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    col = rgba(color)
    w = max(SS, int(S_ * weight))

    def P(x, y):
        return (x * S_, y * S_)

    def box(x0, y0, x1, y1):
        return [x0 * S_, y0 * S_, x1 * S_, y1 * S_]

    def stroke(*pts):
        d.line([P(*p) for p in pts], fill=col, width=w, joint="curve")
        r = w / 2
        for p in (pts[0], pts[-1]):
            x, y = P(*p)
            d.ellipse([x - r, y - r, x + r, y + r], fill=col)

    if name == "arrow_right":
        stroke((.14, .5), (.86, .5)); stroke((.56, .2), (.86, .5), (.56, .8))
    elif name == "arrow_up_right":
        stroke((.22, .78), (.78, .22)); stroke((.36, .22), (.78, .22), (.78, .64))
    elif name == "check":
        stroke((.18, .54), (.42, .76), (.84, .28))
    elif name == "globe":
        d.ellipse(box(.1, .1, .9, .9), outline=col, width=w)
        d.ellipse(box(.32, .1, .68, .9), outline=col, width=w)
        d.line([P(.1, .5), P(.9, .5)], fill=col, width=w)
    elif name == "phone":
        d.rounded_rectangle(box(.27, .06, .73, .94), radius=int(.12 * S_), outline=col, width=w)
        stroke((.44, .8), (.56, .8))
    elif name == "user":
        d.ellipse(box(.33, .08, .67, .42), outline=col, width=w)
        d.arc(box(.15, .52, .85, 1.2), 180, 360, fill=col, width=w)
    elif name == "star":
        pts = []
        for i in range(10):
            r = .48 if i % 2 == 0 else .2
            a = -math.pi / 2 + i * math.pi / 5
            pts.append(P(.5 + r * math.cos(a), .52 + r * math.sin(a)))
        d.polygon(pts, fill=col)
    elif name == "dot":
        d.ellipse(box(.3, .3, .7, .7), fill=col)
    elif name == "linkedin":
        d.rounded_rectangle(box(.06, .06, .94, .94), radius=int(.2 * S_), fill=col)
        cut = (0, 0, 0, 0)
        d.ellipse(box(.22, .2, .38, .36), fill=cut)
        d.rectangle(box(.23, .43, .37, .8), fill=cut)
        d.rectangle(box(.45, .43, .58, .8), fill=cut)
        d.rounded_rectangle(box(.45, .41, .8, .62), radius=int(.15 * S_), fill=cut)
        d.rectangle(box(.67, .52, .8, .8), fill=cut)
    elif name == "shield":
        d.polygon([P(.5, .05), P(.88, .2), P(.84, .56), P(.5, .95), P(.16, .56), P(.12, .2)], outline=col, width=w)
        stroke((.33, .52), (.46, .65), (.68, .38))
    elif name == "zap":
        d.polygon([P(.6, .04), P(.18, .56), P(.47, .56), P(.38, .96), P(.82, .42), P(.53, .42), P(.64, .04)], fill=col)
    elif name == "chart":
        for x0, top in ((.12, .58), (.4, .36), (.68, .14)):
            d.rounded_rectangle(box(x0, top, x0 + .2, .9), radius=int(.05 * S_), fill=col)
    elif name == "clip":
        # trombone : deux boucles imbriquées
        d.rounded_rectangle(box(.3, .02, .7, .98), radius=int(.2 * S_), outline=col, width=w)
        d.rounded_rectangle(box(.4, .2, .6, .8), radius=int(.1 * S_), outline=col, width=w)
        d.rectangle(box(.55, .7, .75, .99), fill=(0, 0, 0, 0))

    paste_layer(img, layer.resize((s, s), Image.LANCZOS), cx - s / 2, cy - s / 2)


def pill_size(f, text, icon_name=None):
    ph = int(f.size * 2.15)
    padx = int(f.size * 0.95)
    extra = int(f.size * 1.45) if icon_name else 0
    return int(padx * 2 + tw(f, text) + extra), ph


def pill(img, x, y, text, f, bg, fg, icon_name=None, icon_left=False, border=None):
    pw, ph = pill_size(f, text, icon_name)
    rounded_box(img, (x, y, x + pw, y + ph), ph / 2, fill=rgba(bg) if bg else None,
                outline=rgba(border) if border else None, width=max(1, f.size * 0.07) if border else 0)
    padx = int(f.size * 0.95)
    isz = int(f.size * 0.95)
    tx = x + padx + (int(f.size * 1.45) if icon_name and icon_left else 0)
    ImageDraw.Draw(img).text((tx, y + ph / 2), text, font=f, fill=fg, anchor="lm")
    if icon_name:
        ix = x + padx + isz / 2 if icon_left else tx + tw(f, text) + f.size * 0.5 + isz / 2
        icon(img, icon_name, ix, y + ph / 2, isz, fg)
    return (x, y, x + pw, y + ph)

# ─────────────────────────────────────────────────────────────────────────────
# Dégradés
# ─────────────────────────────────────────────────────────────────────────────

def add_radial(img, cx, cy, r, color, strength, gamma=2.0):
    r = max(4, int(r))
    g = ImageOps.invert(Image.radial_gradient("L")).resize((2 * r, 2 * r), Image.BILINEAR)
    g = g.point(lambda v: int(255 * strength * (v / 255) ** gamma))
    layer = Image.new("RGBA", (2 * r, 2 * r), rgba(color))
    layer.putalpha(g)
    paste_layer(img, layer, cx - r, cy - r)


def add_linear(img, color, strength, horizontal=True, start=0.0, gamma=1.6):
    W, H = img.size
    g = Image.linear_gradient("L")
    if horizontal:
        g = g.rotate(90)
        g = ImageOps.mirror(g)
    g = g.resize((W, H), Image.BILINEAR)
    g = g.point(lambda v: int(255 * strength * max(0.0, (v / 255 - start) / (1 - start)) ** gamma))
    layer = Image.new("RGBA", (W, H), rgba(color))
    layer.putalpha(g)
    img.alpha_composite(layer)


def bottom_scrim(img, color, height_frac=0.24, strength=0.92):
    W, H = img.size
    h = int(H * height_frac)
    g = Image.linear_gradient("L").resize((W, h), Image.BILINEAR)
    g = g.point(lambda v: int(255 * strength * (v / 255) ** 1.4))
    layer = Image.new("RGBA", (W, h), rgba(color))
    layer.putalpha(g)
    paste_layer(img, layer, 0, H - h)

# ─────────────────────────────────────────────────────────────────────────────
# Avatar
# ─────────────────────────────────────────────────────────────────────────────

PORTRAIT_MAX_RATIO = 1.4  # hauteur / largeur maximale : cadrage de la tête à la taille


def frame_portrait(av: Image.Image) -> Image.Image:
    """Recadre une photo en pied à la façon d'un portrait (tête jusqu'à la taille environ).
    La coupe tombe en bas du visuel, où le portrait est toujours aligné : elle reste invisible."""
    max_h = int(av.width * PORTRAIT_MAX_RATIO)
    return av.crop((0, 0, av.width, max_h)) if av.height > max_h else av


def load_avatar(path=None) -> Image.Image | None:
    """Portrait détouré, ou None s'il n'y en a pas (le visuel se passe alors d'avatar)."""
    for c in ([Path(path)] if path else []) + [Path.home() / ".motivy" / "avatar" / "photo.png"]:
        if c.exists():
            try:
                av = Image.open(c).convert("RGBA")
                bbox = av.getchannel("A").getbbox()
                return frame_portrait(av.crop(bbox) if bbox else av)
            except OSError:
                pass
    return None


def scale_to(av, max_w, max_h):
    r = min(max_w / av.width, max_h / av.height)
    return av.resize((max(1, int(av.width * r)), max(1, int(av.height * r))), Image.LANCZOS)


def fit_avatar(raw, max_w, max_h):
    """Portrait mis à l'échelle, avec le contour feutre si le visuel le demande."""
    if AVATAR_OUTLINE.get() != "marker":
        return scale_to(raw, max_w, max_h)
    t = max(5, int(min(max_w, max_h) * 0.022))
    # Place réservée au contour : le portrait final tient dans la même boîte
    av = scale_to(raw, max(1, max_w - int(t * 4.4)), max(1, max_h - int(t * 2.2)))
    return marker_outline(av, t)


def circle_avatar(raw, d, ring, fill):
    side = min(raw.width, raw.height)
    left = (raw.width - side) // 2
    sq = raw.crop((left, 0, left + side, side)).resize((d, d), Image.LANCZOS)
    base = Image.new("RGBA", (d, d), rgba(fill))
    base.alpha_composite(sq)
    mask = Image.new("L", (d * SS, d * SS), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, d * SS - 1, d * SS - 1], fill=255)
    base.putalpha(mask.resize((d, d), Image.LANCZOS))

    pad = max(4, int(d * 0.05))
    out = Image.new("RGBA", (d + 2 * pad, d + 2 * pad), (0, 0, 0, 0))
    if ring:
        glow = Image.new("RGBA", out.size, (0, 0, 0, 0))
        rw = max(2, int(d * 0.012))
        ImageDraw.Draw(glow).ellipse([pad - rw, pad - rw, pad + d + rw, pad + d + rw], outline=rgba(ring), width=rw * 2)
        out.alpha_composite(glow.filter(ImageFilter.GaussianBlur(pad / 2.5)))
        rounded_box(out, (pad - rw, pad - rw, pad + d + rw, pad + d + rw), (d + 2 * rw) / 2,
                    outline=rgba(mix(ring, WHITE, .35)), width=rw)
    out.alpha_composite(base, (pad, pad))
    return out


def bw_avatar(av):
    gray = ImageOps.autocontrast(ImageOps.grayscale(av.convert("RGB")), cutoff=1)
    return Image.merge("RGBA", (gray, gray, gray, av.getchannel("A")))


def marker_outline(av, t):
    """Contour blanc façon feutre : épais, bord légèrement irrégulier, ombre douce dessous.
    Il recouvre le liseré clair laissé par le détourage au lieu de le laisser visible."""
    import random
    pad = int(t * 2.2)
    W, H = av.width + 2 * pad, av.height + pad
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.alpha_composite(av, (pad, 0 + pad))
    alpha = canvas.getchannel("A")

    def dilate(r):
        return alpha.filter(ImageFilter.GaussianBlur(r / 2)).point(lambda v: 255 if v > 10 else 0)

    thin, thick = dilate(t * 0.85), dilate(t * 1.3)
    # Bruit basse fréquence : par endroits le trait est plus épais, comme une main qui appuie
    rnd = random.Random(av.width * 7919 + av.height)
    cells = max(4, W // max(1, int(t * 6)))
    noise = Image.new("L", (cells, max(4, H * cells // W)))
    noise.putdata([rnd.randint(0, 255) for _ in range(noise.width * noise.height)])
    noise = noise.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(t))
    mask = Image.composite(thick, thin, noise.point(lambda v: 255 if v > 128 else 0))
    mask = mask.filter(ImageFilter.GaussianBlur(max(1, t * 0.12)))

    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow.putalpha(mask.point(lambda v: v * 0.35))
    out.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(t * 0.9)), (0, int(t * 0.35)))
    white = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    white.putalpha(mask)
    out.alpha_composite(white)
    out.alpha_composite(canvas)
    return out


def sticker_avatar(av, t):
    """Contour blanc type autocollant, épaisseur t (bas coupé au bord du visuel)."""
    pad = t * 2
    canvas = Image.new("RGBA", (av.width + 2 * pad, av.height + pad), (0, 0, 0, 0))
    canvas.alpha_composite(av, (pad, pad))
    a = canvas.getchannel("A").filter(ImageFilter.GaussianBlur(t / 2))
    a = a.point(lambda v: 255 if v > 12 else 0).filter(ImageFilter.GaussianBlur(1))
    out = Image.new("RGBA", canvas.size, (255, 255, 255, 255))
    out.putalpha(a)
    out.alpha_composite(canvas)
    return out

# ─────────────────────────────────────────────────────────────────────────────
# Styles
# ─────────────────────────────────────────────────────────────────────────────

def palette(slug, cfg):
    acc = hex_rgb(cfg.get("accent_color"))
    if slug == "amber_studio":
        a = acc or (234, 88, 12)
        return dict(bg=(22, 13, 8), fg=WHITE, muted=(238, 222, 210), accent=a, kicker=mix(a, WHITE, .5),
                    on_accent=WHITE, surface=WHITE, on_surface=(22, 13, 8), border=None, track=(70, 48, 36))
    if slug == "cyber_dark":
        a = acc or (79, 70, 229)
        return dict(bg=(8, 11, 22), fg=WHITE, muted=(152, 166, 190), accent=a, kicker=mix(a, WHITE, .45),
                    on_accent=WHITE, surface=(20, 27, 46), on_surface=(226, 232, 240), border=(52, 66, 98),
                    track=(36, 46, 72))
    if slug == "neon_lime":
        a = (163, 230, 53)
        return dict(bg=(11, 14, 19), fg=WHITE, muted=(203, 213, 225), accent=a, kicker=a, on_accent=(11, 14, 19),
                    surface=(28, 36, 50), on_surface=(226, 232, 240), border=(60, 74, 96), track=(40, 50, 66))
    if slug == "editorial_orange":
        a = (255, 69, 0)
        return dict(bg=(10, 10, 10), fg=WHITE, muted=(226, 226, 226), accent=a, kicker=WHITE, on_accent=WHITE,
                    surface=WHITE, on_surface=(10, 10, 10), border=(70, 70, 70), track=(48, 48, 48))
    if slug == "clean_light":
        a = acc or (22, 163, 74)
        return dict(bg=(246, 247, 249), fg=(14, 14, 16), muted=(75, 85, 99), accent=a, kicker=(75, 85, 99),
                    accent_text=mix(a, (0, 0, 0), .15), on_accent=WHITE, surface=WHITE, on_surface=(14, 14, 16),
                    border=(222, 226, 232), track=(225, 229, 235), bar=(17, 24, 39), on_bar=WHITE)
    if slug == "sunny":
        a = acc or (21, 128, 61)
        return dict(bg=(255, 238, 170), fg=(17, 17, 17), muted=(66, 60, 40), accent=a, kicker=(90, 80, 40),
                    accent_text=a, on_accent=WHITE, surface=(255, 252, 238), on_surface=(17, 17, 17),
                    border=(236, 210, 120), track=(240, 220, 150), bar=(17, 17, 17), on_bar=WHITE)
    if slug == "creme_ambre":
        # Crème, bleu nuit, ambre ; texte bleu nuit sur l'ambre pour rester lisible
        a = acc or (242, 163, 23)
        navy = (16, 22, 38)
        return dict(bg=(252, 247, 238), fg=navy, muted=(74, 78, 92), accent=a, kicker=mix(a, navy, .35),
                    accent_text=mix(a, (0, 0, 0), .08), on_accent=navy, surface=WHITE, on_surface=navy,
                    border=(238, 222, 190), track=(240, 226, 196), bar=navy, on_bar=WHITE)
    if slug == "bordeaux":
        # Bordeaux (#872323), corail et saumon (#ffc9c4 / #c2452f)
        bg = (105, 25, 25)           # #691919 bordeaux profond
        acc = (196, 66, 47)          # #c4422f corail chaleureux
        kicker_col = (255, 201, 196) # #ffc9c4 saumon doux
        return dict(bg=bg, fg=WHITE, muted=(245, 215, 215), accent=acc, kicker=kicker_col,
                    accent_text=kicker_col, on_accent=WHITE, surface=(135, 35, 35), on_surface=WHITE,
                    border=(180, 50, 50), track=(85, 18, 18), bar=bg, on_bar=WHITE)
    if slug == "creme_carmin":
        # Crème, encre, carmin #8B1E1E, doré #E0A33A
        a = acc or (139, 30, 30)
        ink = (23, 10, 9)
        return dict(bg=(252, 248, 246), fg=ink, muted=(107, 74, 74), accent=a, kicker=a,
                    accent_text=a, on_accent=WHITE, surface=WHITE, on_surface=ink,
                    border=(235, 221, 217), track=(243, 231, 228), bar=ink, on_bar=WHITE)
    if slug == "encre_carmin":
        a = acc or (179, 48, 43)
        return dict(bg=(23, 10, 9), fg=(248, 238, 236), muted=(195, 168, 164), accent=a, kicker=(240, 181, 82),
                    accent_text=(240, 138, 132), on_accent=WHITE, surface=(40, 22, 20), on_surface=(248, 238, 236),
                    border=(70, 40, 37), track=(48, 26, 24))
    # creator_green
    return dict(bg=(22, 40, 29), fg=WHITE, muted=(186, 212, 194), accent=(150, 210, 170), kicker=(186, 212, 194),
                on_accent=(22, 40, 29), surface=(226, 240, 230), on_surface=(22, 40, 29), border=(74, 112, 86),
                track=(44, 70, 54))


STYLES = {
    "amber_studio": dict(avatar="cutout", title_weight="black", title_upper=True, kicker_upper=True,
                         cta=("", "arrow_right", "surface")),
    "cyber_dark": dict(avatar="circle", title_weight="bold", kicker_mono=True, tags=True),
    "neon_lime": dict(avatar="cutout", title_weight="black", highlight=True, kicker_upper=True, phone=True,
                      cta=("", "arrow_right", "accent")),
    "editorial_orange": dict(avatar="bw", title_weight="black", title_upper=True, kicker_upper=True, band=True),
    "creator_green": dict(avatar="sticker", title_weight="bold", top_pill=True, badge=True),
    "clean_light": dict(avatar="cutout", title_weight="black", kicker_upper=True,
                        cta=("", "arrow_right", "accent")),
    "sunny": dict(avatar="cutout", title_weight="black", kicker_upper=True,
                  cta=("", "arrow_right", "accent")),
    "creme_ambre": dict(avatar="cutout", title_weight="black", title_upper=True, kicker_upper=True,
                   cta=("", "arrow_right", "accent")),
    "bordeaux": dict(avatar="sticker", title_weight="black", kicker_upper=True, badge=True,
                  cta=("", "arrow_right", "surface")),
    "creme_carmin": dict(avatar="cutout", title_weight="black", kicker_upper=True,
                    cta=("", "arrow_right", "accent")),
    "encre_carmin": dict(avatar="cutout", title_weight="black", kicker_mono=True,
                        cta=("", "arrow_right", "accent")),
}
LIGHT_STYLES = {"clean_light", "sunny", "creme_ambre", "creme_carmin"}
ROUND_TITLE_STYLES = {"creme_ambre"}
JAKARTA_TITLE_STYLES = {"creme_carmin", "encre_carmin"}


def _halftone(img, x0, y0, w, h, step, color, max_r, fade="right"):
    """Trame de points dégradée (motif d'imprimerie), discrète."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    y = y0
    while y < y0 + h:
        x = x0
        while x < x0 + w:
            t = (x - x0) / w if fade == "right" else 1 - (x - x0) / w
            r = max_r * (1 - t) * (1 - abs((y - y0) / h - .5))
            if r > 0.6:
                d.ellipse([x - r, y - r, x + r, y + r], fill=rgba(color, 150))
            x += step
        y += step
    img.alpha_composite(layer)


def paint_background(slug, img, ctx):
    W, H = img.size
    pal = ctx["pal"]
    ax, ay, aw, ah = ctx["avatar_box"]
    acx, acy = ax + aw / 2, ay + ah / 2
    if slug == "amber_studio":
        add_radial(img, W * 0.28, H * 0.38, max(W, H) * 0.85, pal["accent"], 0.7)
        add_radial(img, acx, acy, max(aw, ah) * 0.75, mix(pal["accent"], (255, 190, 140), .35), 0.35)
    elif slug == "cyber_dark":
        add_linear(img, pal["accent"], 0.32, start=0.35)
        grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g = ImageDraw.Draw(grid)
        step = max(24, int(ctx["S"] * 0.11))
        for x in range(0, W, step):
            g.line([(x, 0), (x, H)], fill=(255, 255, 255, 12))
        for y in range(0, H, step):
            g.line([(0, y), (W, y)], fill=(255, 255, 255, 12))
        img.alpha_composite(grid)
        add_radial(img, acx, acy, max(aw, ah) * 0.8, pal["accent"], 0.25)
    elif slug == "neon_lime":
        add_radial(img, acx, acy, max(aw, ah) * 0.78, pal["accent"], 0.3)
    elif slug == "editorial_orange":
        if ctx["kind"] == "banner":
            pts = [(ax + aw * 0.3, 0), (W, 0), (W, H), (ax - ctx["mx"] * 0.3, H)]
        else:
            pts = [(W * 0.34, 0), (W, 0), (W, H), (W * 0.12, H)]
        polygon_aa(img, pts, pal["accent"])
    elif slug == "clean_light":
        grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g = ImageDraw.Draw(grid)
        step = max(28, int(ctx["S"] * 0.1))
        for x in range(0, W, step):
            g.line([(x, 0), (x, H)], fill=(15, 23, 42, 13))
        for y in range(0, H, step):
            g.line([(0, y), (W, y)], fill=(15, 23, 42, 13))
        img.alpha_composite(grid)
        add_radial(img, W * 0.5, H * 0.35, max(W, H) * 0.55, WHITE, 0.85)
    elif slug == "sunny":
        add_radial(img, W * 0.5, H * 0.18, max(W, H) * 0.7, (255, 250, 222), 0.9)
        add_radial(img, acx, acy, max(aw, ah) * 0.7, (255, 214, 102), 0.45)
    elif slug == "creme_ambre":
        S = ctx["S"]
        add_radial(img, W * 0.2, H * 0.1, max(W, H) * 0.8, WHITE, 0.7)
        # Forme organique ambre derrière le portrait (deux ellipses fondues)
        blob = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        b = ImageDraw.Draw(blob)
        cx, cy = acx + aw * 0.08, ay + ah * 0.5
        b.ellipse([cx - aw * 0.62, cy - ah * 0.45, cx + aw * 0.7, cy + ah * 0.75], fill=rgba(pal["accent"]))
        b.ellipse([cx - aw * 0.2, cy - ah * 0.62, cx + aw * 0.95, cy + ah * 0.3], fill=rgba(pal["accent"]))
        blob = blob.filter(ImageFilter.GaussianBlur(S * 0.004))
        img.alpha_composite(blob)
        _halftone(img, 0, H * 0.62, W * 0.32, H * 0.22, max(8, S * 0.022), pal["accent"], S * 0.005, "right")
        _halftone(img, W * 0.86, ay - ah * 0.05, W * 0.14, ah * 0.4, max(8, S * 0.022), pal["accent"], S * 0.005, "left")
    elif slug == "creator_green":
        arcs = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(arcs)
        for i in range(5):
            r = (0.45 + i * 0.16) * max(W, H) * 2
            d.ellipse([W * 2 - r, H * 2 - r, W * 2 + r, H * 2 + r], outline=(255, 255, 255, 16), width=3)
        img.alpha_composite(arcs.resize((W, H), Image.LANCZOS))
    elif slug in ("creme_carmin", "encre_carmin"):
        S = ctx["S"]
        light = slug == "creme_carmin"
        add_radial(img, W * 0.92, H * 0.06, max(W, H) * 0.65, pal["accent"], 0.16 if light else 0.42)
        add_radial(img, acx, acy, max(aw, ah) * 0.7, (224, 163, 58) if light else pal["accent"], 0.18 if light else 0.3)
        grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g = ImageDraw.Draw(grid)
        step = max(22, int(S * 0.05))
        dot = (23, 10, 9, 22) if light else (255, 255, 255, 20)
        for x in range(step // 2, W, step):
            for y in range(step // 2, H, step):
                g.ellipse([x - 1, y - 1, x + 1, y + 1], fill=dot)
        img.alpha_composite(grid)
    elif slug == "bordeaux":
        S = ctx["S"]
        # Dégradé bordeaux / carmin profond (#5c1418 vers #872323 et #c4422f)
        add_radial(img, W * 0.1, H * 0.1, max(W, H) * 0.85, (92, 20, 24), 0.85)
        add_radial(img, W * 0.85, H * 0.9, max(W, H) * 0.9, (196, 66, 47), 0.45)
        add_radial(img, acx, acy, max(aw, ah) * 0.75, (135, 35, 35), 0.4)
        # Trame de points fins élégante 
        grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g = ImageDraw.Draw(grid)
        step = max(24, int(S * 0.08))
        for x in range(0, W, step):
            for y in range(0, H, step):
                g.ellipse([x - 1, y - 1, x + 1, y + 1], fill=(255, 255, 255, 18))
        img.alpha_composite(grid)

# ─────────────────────────────────────────────────────────────────────────────
# Composition du bloc texte (ajustement automatique)
# ─────────────────────────────────────────────────────────────────────────────

# ─────────────────────────────────────────────────────────────────────────────
# Texte enrichi : **gras display**, ==surligné==, __couleur d'accent__
# Une ligne entièrement en gras devient une ligne « display » deux fois plus grande.
# ─────────────────────────────────────────────────────────────────────────────

RICH_TOKEN = re.compile(r"\*\*(.+?)\*\*|==(.+?)==|__(.+?)__")
DISPLAY_SCALE = 2.0


def has_markup(text):
    return bool(RICH_TOKEN.search(text or ""))


def strip_markup(text):
    return RICH_TOKEN.sub(lambda m: next(g for g in m.groups() if g is not None), text or "")


def rich_parse(text):
    """-> [(mots, display)] avec mots = [(mot, style, espace_avant)]"""
    out = []
    for raw in nbsp(text).split("\n"):
        runs, pos = [], 0
        for m in RICH_TOKEN.finditer(raw):
            if m.start() > pos:
                runs.append((raw[pos:m.start()], "base"))
            style = "bold" if m.group(1) is not None else "mark" if m.group(2) is not None else "accent"
            runs.append((next(g for g in m.groups() if g is not None), style))
            pos = m.end()
        if pos < len(raw):
            runs.append((raw[pos:], "base"))
        words, space = [], True
        for txt, st in runs:
            for piece in re.split(r"([ \t]+)", txt):
                if not piece:
                    continue
                if piece.isspace():
                    space = True
                    continue
                words.append((piece, st, space))
                space = False
        if words:
            out.append((words, all(st == "bold" for _, st, _ in words)))
    return out


def rich_layout(text, width, size, weights, max_rows):
    rows = []
    for words, display in rich_parse(text):
        s = size * (DISPLAY_SCALE if display else 1)
        fonts = {st: title_font(weights[st], s) for st in ("base", "bold", "mark", "accent")}
        pad = s * 0.2
        space_w = tw(fonts["base"], " ")
        cur, cur_w, prev = [], 0.0, None

        def flush():
            nonlocal cur, cur_w, prev
            if cur:
                end_pad = pad if prev == "mark" else 0
                rows.append(dict(runs=cur, size=s, w=cur_w + end_pad, pad=pad,
                                 h=s * (0.98 if display else 1.18)))
            cur, cur_w, prev = [], 0.0, None

        def gap_for(st, sp, prev_st, first):
            g = space_w if (not first and sp) else 0
            if st == "mark" and prev_st != "mark":
                g += pad
            if st != "mark" and prev_st == "mark" and not first:
                g += pad
            return g

        for word, st, sp in words:
            f = fonts[st]
            gap = gap_for(st, sp, prev, not cur)
            ww = tw(f, word)
            if cur and cur_w + gap + ww + (pad if st == "mark" else 0) > width:
                carried = []
                if not sp:
                    # Collé au mot précédent (« ? » après une espace insécable, ponctuation) :
                    # jamais en début de ligne, le mot précédent passe aussi à la ligne
                    w0, st0, f0, g0 = cur.pop()
                    cur_w -= g0 + tw(f0, w0)
                    prev = cur[-1][1] if cur else None
                    carried = [(w0, st0, f0)]
                flush()
                for w0, st0, f0 in carried:
                    g0 = gap_for(st0, False, None, True)
                    cur.append((w0, st0, f0, g0))
                    cur_w += g0 + tw(f0, w0)
                    prev = st0
                gap = gap_for(st, sp, prev, not cur)
            if cur_w + gap + ww + (pad if st == "mark" else 0) > width:
                return None  # un mot seul ne tient pas : il faut réduire
            cur.append((word, st, f, gap))
            cur_w += gap + ww
            prev = st
        flush()
    return rows if len(rows) <= max_rows else None


def rich_draw(img, rows, x, y, width, pal, align="left"):
    d = ImageDraw.Draw(img)
    for r in rows:
        lx = x + (width - r["w"]) / 2 if align == "center" else x
        cy = y + r["h"] / 2
        pos, cx = [], lx
        for word, st, f, gap in r["runs"]:
            cx += gap
            pos.append((cx, word, st, f))
            cx += tw(f, word)
        i = 0
        while i < len(pos):
            if pos[i][2] == "mark":
                j = i
                while j + 1 < len(pos) and pos[j + 1][2] == "mark":
                    j += 1
                x0 = pos[i][0] - r["pad"]
                x1 = pos[j][0] + tw(pos[j][3], pos[j][1]) + r["pad"]
                rounded_box(img, (x0, cy - r["size"] * 0.6, x1, cy + r["size"] * 0.64), r["size"] * 0.14,
                            fill=rgba(pal["accent"]))
                i = j + 1
            else:
                i += 1
        for px, word, st, f in pos:
            if st == "mark":
                color = pal["on_accent"]
            elif st == "accent":
                color = pal.get("accent_text", pal["accent"])
            else:
                color = pal["fg"]
            d.text((px, cy), word, font=f, fill=color, anchor="lm")
        y += r["h"]


def rich_weights(text, title_weight, light=False):
    if "**" in text:
        base = "regular" if light else "medium"
        return dict(base=base, bold="heavy", mark="bold", accent="bold")
    return dict(base=title_weight, bold="heavy", mark=title_weight, accent=title_weight)

# Tailles relatives à S (plus petit côté de la zone de mise en page)
BASE = {
    "banner":  dict(kicker=.072, title=.2, text=.08, pill=.062, tags=.056, foot=.056, gap=.055,
                    title_lines=2, text_lines=2, tag_rows=1),
    "tall":    dict(kicker=.028, title=.088, text=.035, pill=.029, tags=.027, foot=.026, gap=.028,
                    title_lines=4, text_lines=3, tag_rows=2),
    "content": dict(kicker=.028, title=.078, text=.04, pill=.03, tags=.028, foot=.026, gap=.034,
                    title_lines=5, text_lines=8, tag_rows=2),
}
SCALES = (1.0, .93, .86, .8, .74, .68, .62, .56, .5)
COMFORT_SCALE = .74


def _measure(p, k, width, kind, S):
    b = BASE[kind]
    final = k <= SCALES[-1]  # troncature autorisée seulement à l'échelle minimale
    t = p["type"]
    size = max(9, int(b["pill" if t in ("cta", "pill") else t] * S * k))
    m = dict(p, size=size)
    if t == "kicker":
        f = font(p.get("weight", "semibold"), size)
        tr = size * 0.09 if p.get("upper") else 0
        options = [o.upper() if p.get("upper") else o for o in p["options"]]
        text = None
        # Le surtitre peut réduire sa propre taille (jusqu'à 65 %) avant toute troncature
        for ks in (1.0, .9, .8, .72, .65):
            f = font(p.get("weight", "semibold"), size * ks)
            tr = f.size * 0.09 if p.get("upper") else 0
            text = next((o for o in options if tracked_len(f, o, tr) <= width), None)
            if text:
                break
        if text is None:
            if not final:
                return None
            text = options[-1]
            while text and tracked_len(f, text + "…", tr) > width:
                text = text[:-1].rstrip()
            text += "…"
        m.update(f=f, text=text, tr=tr, h=int(size * 1.4))
    elif t == "title" and has_markup(p["text"]):
        text = p["text"].upper() if p.get("upper") else p["text"]
        rows = rich_layout(text, width, size, rich_weights(text, p["weight"], p.get("light")),
                           b["title_lines"] + 2)
        if rows is None:
            return None
        m.update(type="rich", rows=rows, h=int(sum(r["h"] for r in rows)))
    elif t == "title":
        f = font(p["weight"], size)
        text = p["text"].upper() if p.get("upper") else p["text"]
        pad = size * 0.22 if p.get("highlight") else 0
        lines = wrap(f, text, width - 2 * pad)
        if len(lines) > b["title_lines"] or any(tw(f, ln) + 2 * pad > width for ln in lines):
            return None
        lead = 1.24 if p.get("highlight") else 1.06
        m.update(f=f, lines=lines, lead=lead, pad=pad, h=int(len(lines) * size * lead))
    elif t == "text":
        f = font("regular", size)
        lines = wrap(f, p["text"], width)
        if len(lines) > b["text_lines"]:
            if not final:
                return None
            lines = clamp_lines(f, lines, b["text_lines"], width)
        m.update(f=f, lines=lines, lead=1.42, h=int(len(lines) * size * 1.42))
    elif t in ("cta", "pill"):
        f = font("semibold" if t == "cta" else "medium", size)
        pw, ph = pill_size(f, p["text"], p.get("icon"))
        if pw > width:
            return None
        m.update(f=f, h=ph)
    elif t == "tags":
        f = font("medium", size)
        gap = size * 0.6
        rows, x, kept = 1, 0, []
        for tag in p["tags"]:
            pw, ph = pill_size(f, tag)
            if pw > width:
                return None
            if x and x + gap + pw > width:
                if rows == b["tag_rows"]:
                    break
                rows, x = rows + 1, 0
            x = (x + gap if x else 0) + pw
            kept.append(tag)
        ph = pill_size(f, "Ag")[1]
        m.update(f=f, tags=kept, gap=gap, h=int(rows * ph + (rows - 1) * gap))
    elif t == "foot":
        f = font("mono", size)
        m.update(f=f, h=int(size * 1.5))
    return m


def _draw_part(img, m, x, y, width, pal, align="left"):
    d = ImageDraw.Draw(img)
    t = m["type"]

    def ox(w):  # décalage horizontal selon l'alignement
        return (width - w) / 2 if align == "center" else 0

    if t == "kicker":
        draw_tracked(d, x + ox(tracked_len(m["f"], m["text"], m["tr"])), y + m["h"] / 2, m["text"], m["f"],
                     m.get("color", pal["kicker"]), m["tr"])
    elif t == "rich":
        rich_draw(img, m["rows"], x, y, width, pal, align)
    elif t == "title":
        slot = m["size"] * m["lead"]
        for i, ln in enumerate(m["lines"]):
            cy = y + i * slot + slot / 2
            x_ln = x + ox(tw(m["f"], ln) + 2 * m["pad"])
            if m.get("highlight") and i == len(m["lines"]) - 1:
                bw_ = tw(m["f"], ln) + 2 * m["pad"]
                rounded_box(img, (x_ln, cy - m["size"] * 0.62, x_ln + bw_, cy + m["size"] * 0.62),
                            m["size"] * 0.16, fill=rgba(pal["accent"]))
                d.text((x_ln + m["pad"], cy), ln, font=m["f"], fill=pal["on_accent"], anchor="lm")
            else:
                d.text((x_ln, cy), ln, font=m["f"], fill=pal["fg"], anchor="lm")
    elif t == "text":
        slot = m["size"] * m["lead"]
        for i, ln in enumerate(m["lines"]):
            d.text((x + ox(tw(m["f"], ln)), y + i * slot + slot / 2), ln, font=m["f"], fill=pal["muted"],
                   anchor="lm")
    elif t in ("cta", "pill"):
        tone = m.get("tone", "surface")
        if tone == "accent":
            bg, fg, border = pal["accent"], pal["on_accent"], None
        elif tone == "ghost":
            bg, fg, border = pal["surface"], pal["on_surface"], pal["border"]
        else:
            bg, fg, border = pal["surface"], pal["on_surface"], None
        pill(img, x + ox(pill_size(m["f"], m["text"], m.get("icon"))[0]), y, m["text"], m["f"], bg, fg,
             m.get("icon"), m.get("icon_left", False), border)
    elif t == "tags":
        ph = pill_size(m["f"], "Ag")[1]
        cx, cy = x, y
        for tag in m["tags"]:
            pw, _ = pill_size(m["f"], tag)
            if cx > x and cx + pw > x + width:
                cx, cy = x, cy + ph + m["gap"]
            pill(img, cx, cy, tag, m["f"], pal["surface"], pal["on_surface"], border=pal["border"])
            cx += pw + m["gap"]
    elif t == "foot":
        draw_footer(img, x, y + m["h"] / 2, m["items"], m["f"], pal["muted"], x + width)


def compose(img, parts, box, kind, S, pal, valign="center", align="left"):
    """Place les éléments dans la boîte : réduit d'abord la taille, puis retire les
    éléments les moins prioritaires (prio la plus haute) jusqu'à ce que tout tienne."""
    x0, y0, x1, y1 = box
    width, height = x1 - x0, y1 - y0
    parts = list(parts)
    # Réduction raisonnable d'abord ; on retire ensuite les éléments décoratifs (prio >= 4)
    # et on ne descend sous ce seuil qu'en dernier recours.
    floor = COMFORT_SCALE
    while True:
        for k in (k for k in SCALES if k >= floor):
            laid = [_measure(p, k, width, kind, S) for p in parts]
            if any(m is None for m in laid):
                continue
            gap = BASE[kind]["gap"] * S * k
            total = sum(m["h"] for m in laid) + gap * (len(laid) - 1)
            if total <= height:
                y = y0 if valign == "top" else y0 + (height - total) / 2
                top = y
                for m in laid:
                    _draw_part(img, m, x0, y, width, pal, align)
                    y += m["h"] + gap
                return top, y - gap
        decorative = [p for p in parts if p.get("prio", 0) >= 4]
        if floor > SCALES[-1] and decorative:
            parts.remove(max(decorative, key=lambda p: p["prio"]))
            continue
        if floor > SCALES[-1]:
            floor = SCALES[-1]
            continue
        droppable = [p for p in parts if p.get("prio", 0) > 0]
        if not droppable:
            # Dernier recours : titre seul à l'échelle minimale
            m = _measure(parts[0], SCALES[-1] * 0.8, width, kind, S)
            if m:
                _draw_part(img, m, x0, y0, width, pal, align)
            return y0, y0
        parts.remove(max(droppable, key=lambda p: p["prio"]))


def draw_footer(img, x, cy, items, f, color, max_x):
    d = ImageDraw.Draw(img)
    isz = f.size * 1.05
    for icon_name, text in items:
        if not text:
            continue
        need = isz + f.size * 0.5 + tw(f, text)
        if x + need > max_x:
            break
        icon(img, icon_name, x + isz / 2, cy, isz, color)
        x += isz + f.size * 0.5
        d.text((x, cy), text, font=f, fill=color, anchor="lm")
        x += tw(f, text) + f.size * 1.6

# ─────────────────────────────────────────────────────────────────────────────
# Rendu d'un visuel (bannière, post, couverture / conclusion de carrousel)
# ─────────────────────────────────────────────────────────────────────────────

def _frame(W, H, platform):
    return 0, 0, W, H


def _brand(cfg):
    return (cfg.get("brand_name") or "").strip(), \
           (cfg.get("brand_title") or "").strip()


@styled
def render_style(slug, cfg, W, H):
    sty = STYLES.get(slug, STYLES["amber_studio"])
    pal = palette(slug, cfg)
    platform = cfg.get("platform", "")
    role = cfg.get("role")                 # None | "cover" | "closing"
    name, btitle = _brand(cfg)
    signature = cfg.get("signature") or ""
    phone = cfg.get("phone") or ""

    fx, fy, fw, fh = _frame(W, H, platform)
    kind = "banner" if fw / fh >= 1.15 else "tall"
    S = min(fw, fh)
    if kind == "banner":
        mx, my, my_top = max(int(S * 0.08), int(fw * 0.035)), int(fh * 0.13), int(fh * 0.13)
    else:
        mx, my = int(fw * 0.075), int(fh * 0.055)
        my_top = int(fh * 0.1) if platform == "story_vertical" else my

    # ── Avatar
    raw = load_avatar(cfg.get("avatar_path"))
    if raw is None:
        # Pas de portrait : on ne dessine rien (pas de silhouette de substitution)
        av = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
        ax = fx + fw - int(mx * 0.4) - 1
        ay = fy + fh - 1
        if kind == "tall":
            ax = fx + fw - 1
    elif sty["avatar"] == "circle":
        d = int(fh * 0.74) if kind == "banner" else int(min(fw * 0.52, fh * 0.38))
        av = circle_avatar(raw, d, ring=pal["accent"], fill=mix(pal["bg"], pal["accent"], .35))
        ax = fx + fw - int(mx * 0.7) - av.width
        ay = fy + (fh - av.height) // 2 if kind == "banner" else int(fy + fh * 0.9) - av.height
    else:
        bottom = fy + fh
        if kind == "banner":
            av = fit_avatar(raw, int(fw * 0.36), int((bottom - fy) * 0.97))
        else:
            av = fit_avatar(raw, int(fw * 0.82), int(fh * (0.5 if fw / fh > 0.9 else 0.6)))
        if sty["avatar"] == "bw":
            av = bw_avatar(av)
        elif sty["avatar"] == "sticker":
            av = sticker_avatar(av, max(6, int(S * 0.012)))
        ax = fx + fw - av.width - int(mx * 0.4) if kind == "banner" else fx + fw - int(av.width * 0.9)
        ay = bottom - av.height

    img = Image.new("RGBA", (W, H), rgba(pal["bg"]))
    ctx = dict(pal=pal, kind=kind, S=S, mx=mx, avatar_box=(ax, ay, av.width, av.height))
    paint_background(slug, img, ctx)
    paste_layer(img, av, ax, ay)

    band_h = 0
    if kind == "tall":
        if sty.get("band") and cfg.get("tags"):
            band_h = int(S * 0.12)
        else:
            bottom_scrim(img, pal["bg"])

    # ── Bloc texte
    if kind == "banner":
        box = (fx + mx, fy + my_top, int(ax - mx * 0.5), fy + fh - my)
        valign = "center"
    else:
        box = (fx + mx, fy + my_top, fx + fw - mx, int(ay - S * 0.03))
        valign = "top"

    # Surtitre : version complète, sinon le titre professionnel seul (jamais de doublon avec le titre)
    title_is_name = (cfg.get("title") or name).strip().lower() == name.lower()
    if name and btitle and not title_is_name:
        kicker_opts = [f"{name} · {btitle}", btitle]
    else:
        kicker_opts = [o for o in (btitle or name,) if o]

    parts = []
    if cfg.get("series"):
        # Gabarit classique : la série remplace le surtitre
        num = f" · N°{cfg['series_number']}" if cfg.get("series_number") else ""
        parts.append(dict(type="kicker", options=[f"{cfg['series']}{num}"], upper=True, prio=4))
    elif sty.get("top_pill") and name:
        parts.append(dict(type="pill", text=f"Rencontrer {name.split()[0]}", icon="user", icon_left=True,
                          tone="ghost", prio=4))
    elif not kicker_opts:
        pass
    elif sty.get("kicker_mono"):
        parts.append(dict(type="kicker", options=[f"// {o}" for o in kicker_opts], weight="mono", prio=4))
    else:
        parts.append(dict(type="kicker", options=kicker_opts, upper=sty.get("kicker_upper"), prio=4))
    parts.append(dict(type="title", text=cfg.get("title") or name, weight=sty["title_weight"],
                      upper=sty.get("title_upper"), highlight=sty.get("highlight"),
                      light=slug in LIGHT_STYLES, prio=0))
    if cfg.get("subtitle"):
        parts.append(dict(type="text", text=cfg["subtitle"], prio=3))
    if sty.get("badge") and btitle:
        parts.append(dict(type="pill", text=btitle, tone="surface", prio=5))
    if cfg.get("tags") and (sty.get("tags") or (sty.get("band") and kind == "banner")):
        parts.append(dict(type="tags", tags=cfg["tags"], prio=6))

    # Bouton d'appel : le texte vient de la demande (cfg["cta"]) ; le style ne fournit que la teinte.
    cta = sty.get("cta")
    tone = cta[2] if cta else "surface"
    cta_text = (cfg.get("cta") or "").strip()
    cta = (cta_text, "arrow_right", tone) if cta_text else None
    if role == "cover":
        cta = ("Glisser", "arrow_right", tone)
    if cta:
        parts.append(dict(type="cta", text=cta[0], icon=cta[1], tone=cta[2], prio=2))

    foot_items = [("globe", signature)]
    if sty.get("phone") or role == "closing":
        foot_items.append(("phone", phone))
    if kind == "banner":
        parts.append(dict(type="foot", items=foot_items, prio=3.5))  # filigrane : conservé en priorité
    elif role == "closing":
        # Sur la conclusion, les coordonnées vont dans le bloc texte (pas sous l'avatar)
        parts.append(dict(type="foot", items=foot_items, prio=1))

    compose(img, parts, box, kind, S, pal, valign)

    # ── Pied de page (formats verticaux)
    if kind == "tall":
        f = font("mono", S * BASE["tall"]["foot"])
        if band_h:
            _editorial_band(img, cfg.get("tags") or [], band_h, mx, S, pal)
            fy_foot = H - band_h - S * 0.045
            draw_footer(img, fx + mx, fy_foot, foot_items, f, pal["fg"], ax + av.width * 0.2)
        elif role != "closing":
            draw_footer(img, fx + mx, fy + fh - my * 0.9, foot_items, f, pal["muted"], fx + fw - mx)

    if role and cfg.get("total_slides") and kind == "tall":
        _counter(img, cfg["slide_index"], cfg["total_slides"], fx + fw - mx, fy + my_top * 0.55, S, pal)

    return img.convert("RGB")


def _editorial_band(img, tags, band_h, mx, S, pal):
    W, H = img.size
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - band_h, W, H], fill=pal["bg"])
    d.rectangle([0, H - band_h, W, H - band_h + max(2, int(S * 0.004))], fill=pal["accent"])
    tags = tags[:4]
    col_w = (W - 2 * mx) / len(tags)
    size = S * 0.024
    f = font("semibold", size)
    while size > 9 and max(tracked_len(f, t.upper(), size * 0.06) for t in tags) > col_w - S * 0.03:
        size *= 0.92
        f = font("semibold", size)
    cy = H - band_h / 2 + S * 0.003
    for i, t in enumerate(tags):
        cx = mx + col_w * i + col_w / 2
        txt = t.upper()
        draw_tracked(d, cx - tracked_len(f, txt, size * 0.06) / 2, cy, txt, f, pal["fg"], size * 0.06)
        if i:
            x = mx + col_w * i
            d.line([(x, cy - size * 0.8), (x, cy + size * 0.8)], fill=pal["border"], width=max(1, int(S * 0.002)))


def _counter(img, idx, total, right_x, cy, S, pal):
    f = font("mono", S * 0.024)
    txt = f"{idx:02d} / {total:02d}"
    ImageDraw.Draw(img).text((right_x, cy), txt, font=f, fill=pal["muted"], anchor="rm")

# ─────────────────────────────────────────────────────────────────────────────
# Carrousel : slide de contenu
# ─────────────────────────────────────────────────────────────────────────────

@styled
def render_content_slide(slug, cfg, W, H):
    pal = palette(slug, cfg)
    name, btitle = _brand(cfg)
    idx, total = cfg["slide_index"], cfg["total_slides"]
    m = int(W * 0.075)

    img = Image.new("RGBA", (W, H), rgba(pal["bg"]))
    # Fond du style, atténué (pas d'avatar en grand sur les slides de contenu)
    ctx = dict(pal=pal, kind="tall", S=W, avatar_box=(int(W * 0.7), int(H * 0.75), int(W * 0.5), int(H * 0.5)))
    if slug == "editorial_orange":
        polygon_aa(img, [(W * 0.86, 0), (W, 0), (W, H), (W * 0.8, H)], pal["accent"])
    else:
        paint_background(slug, img, ctx)
    d = ImageDraw.Draw(img)

    # En-tête : mini avatar, nom, titre, compteur
    av_d = int(W * 0.085)
    raw_av = load_avatar(cfg.get("avatar_path"))
    if raw_av is None:
        av = Image.new("RGBA", (av_d, av_d), (0, 0, 0, 0))
        hx = m
    else:
        av = circle_avatar(raw_av, av_d, ring=None, fill=mix(pal["bg"], pal["accent"], .35))
        paste_layer(img, av, m - av.width * 0.05, m)
        hx = m + av.width + W * 0.02
    hcy = m + av.height / 2
    f_name, f_role = font("semibold", W * 0.028), font("regular", W * 0.022)
    counter_w = tw(font("mono", W * 0.024), "00 / 00") + W * 0.04
    max_name_w = W - m - counter_w - hx
    d.text((hx, hcy - W * 0.002), ellipsize(f_name, name, max_name_w), font=f_name, fill=pal["fg"], anchor="ls")
    d.text((hx, hcy + W * 0.008), ellipsize(f_role, btitle, max_name_w), font=f_role, fill=pal["muted"], anchor="lt")
    _counter(img, idx, total, W - m, hcy, W, pal)
    header_bottom = m + av.height
    d.line([(m, header_bottom + m * 0.45), (W - m, header_bottom + m * 0.45)], fill=pal["track"], width=max(1, int(W * 0.002)))

    # Pied : barre de progression, signature, invitation à glisser
    foot_cy = H - m * 0.85
    bar_y = foot_cy - W * 0.055
    bar_h = max(3, int(W * 0.006))
    seg_gap = W * 0.012
    seg_w = (W - 2 * m - seg_gap * (total - 1)) / total
    for i in range(total):
        x = m + i * (seg_w + seg_gap)
        rounded_box(img, (x, bar_y, x + seg_w, bar_y + bar_h), bar_h / 2,
                    fill=rgba(pal["accent"] if i < idx else pal["track"]))
    f_foot = font("mono", W * 0.024)
    swipe = None
    if idx < total:
        f_sw = font("semibold", W * 0.026)
        sw_w = tw(f_sw, "Glisser") + W * 0.05
        d.text((W - m - W * 0.04, foot_cy), "Glisser", font=f_sw, fill=pal["fg"], anchor="rm")
        icon(img, "arrow_right", W - m - W * 0.016, foot_cy, W * 0.03, pal["fg"])
        swipe = sw_w
    draw_footer(img, m, foot_cy, [("globe", cfg.get("signature") or "")], f_foot, pal["muted"],
                W - m - (swipe or 0) - W * 0.03)

    # Contenu : barre d'accent + titre + texte
    top = header_bottom + m * 1.3
    bottom = bar_y - m * 0.7
    bar_x = m
    content_x = m + W * 0.04
    parts = [dict(type="title", text=cfg.get("title") or "", weight="bold", prio=0)]
    if cfg.get("subtitle"):
        parts.append(dict(type="text", text=cfg["subtitle"], prio=1))
    t0, t1 = compose(img, parts, (content_x, top, W - m, bottom), "content", W, pal, valign="center")
    if t1 > t0:
        rounded_box(img, (bar_x, t0 + W * 0.008, bar_x + W * 0.011, t1 - W * 0.004), W * 0.0055,
                    fill=rgba(pal["accent"]))
    return img.convert("RGB")

# ─────────────────────────────────────────────────────────────────────────────
# Points d'entrée
# ─────────────────────────────────────────────────────────────────────────────

def _make_renderer(slug):
    return lambda cfg, W, H: render_style(slug, cfg, W, H)


STYLE_RENDERERS = {slug: _make_renderer(slug) for slug in STYLES}


PREVIEW_MAX_SIDE = 720  # aperçu en temps réel : rendu réduit, la mise en page est proportionnelle


def build_graphic(cfg: dict, preview: bool = False) -> Image.Image:
    """Construit le visuel (sans l'enregistrer). preview=True : version réduite pour l'aperçu en direct."""
    platform = cfg.get("platform", "square_post")
    slug = cfg.get("style_slug", "amber_studio")

    width, height = PLATFORM_SIZES.get(platform, (1080, 1080))
    if cfg.get("width") and cfg.get("height"):
        width, height = int(cfg["width"]), int(cfg["height"])
    if preview:
        scale = min(1.0, PREVIEW_MAX_SIDE / max(width, height))
        width, height = max(1, round(width * scale)), max(1, round(height * scale))

    slug = slug if slug in STYLES else "amber_studio"
    layout = cfg.get("layout") or "classic"
    img = None
    if layout != "classic":
        from templates import LAYOUTS  # import tardif : templates dépend de ce module
        if layout in LAYOUTS and height / width >= 0.9:
            img = LAYOUTS[layout](slug, cfg, width, height)
    if img is None:  # gabarit classique, ou gabarit non prévu pour ce format
        img = render_style(slug, cfg, width, height)
    return img


def render_graphic(cfg: dict) -> Path:
    """Génère un visuel ou une bannière unique en PNG haute résolution."""
    job_id = cfg.get("job_id", "graphic_" + os.urandom(6).hex())
    out_path = OUTPUTS_DIR / f"{job_id}.png"
    build_graphic(cfg).save(out_path, format="PNG", optimize=True)
    return out_path


def build_carousel_slide(cfg: dict, slides: list, i: int, W: int, H: int) -> Image.Image:
    """Slide i (1 = couverture, dernière = conclusion, sinon contenu)."""
    slug = cfg.get("style_slug", "creator_green")
    slug = slug if slug in STYLES else "creator_green"
    total = len(slides)
    s_cfg = {**cfg, **slides[i - 1], "slide_index": i, "total_slides": total}
    if i == 1:
        return render_style(slug, {**s_cfg, "role": "cover"}, W, H)
    if i == total:
        return render_style(slug, {**s_cfg, "role": "closing"}, W, H)
    return render_content_slide(slug, s_cfg, W, H)


def preview_carousel_slide(cfg: dict, index: int) -> Image.Image:
    """Aperçu en temps réel d'une slide (index à partir de 0), en version réduite."""
    slides = cfg.get("slides") or [{"title": cfg.get("title", ""), "subtitle": cfg.get("subtitle", "")}]
    W, H = PLATFORM_SIZES.get(cfg.get("platform", "portrait_post"), (1080, 1350))
    scale = min(1.0, PREVIEW_MAX_SIDE / max(W, H))
    i = min(max(index, 0), len(slides) - 1) + 1
    return build_carousel_slide(cfg, slides, i, round(W * scale), round(H * scale))


def render_carousel(cfg: dict) -> dict:
    """Carrousel : couverture (style complet), slides de contenu, conclusion avec appel à l'action.
    Produit un PNG par slide et un PDF multipage pour LinkedIn."""
    job_id = cfg.get("job_id", "carousel_" + os.urandom(6).hex())
    slides = cfg.get("slides") or [
        {"title": cfg.get("title", ""), "subtitle": cfg.get("subtitle", "")},
        {"title": "1. Principe du moindre privilège", "subtitle": "Isolez vos conteneurs et vos jetons d'API, avec une expiration stricte."},
        {"title": "2. Validation stricte des entrées", "subtitle": "Ne faites jamais confiance aux données envoyées par le client."},
        {"title": "Une question ?", "subtitle": cfg.get("signature", "")},
    ]
    W, H = PLATFORM_SIZES.get(cfg.get("platform", "portrait_post"), (1080, 1350))
    total = len(slides)

    images, paths = [], []
    for i in range(1, total + 1):
        img = build_carousel_slide(cfg, slides, i, W, H)
        path = OUTPUTS_DIR / f"{job_id}_slide_{i}.png"
        img.save(path, format="PNG", optimize=True)
        images.append(img)
        paths.append(f"/outputs/{job_id}_slide_{i}.png")

    pdf_path = OUTPUTS_DIR / f"{job_id}.pdf"
    images[0].save(pdf_path, save_all=True, append_images=images[1:], resolution=150.0)

    return {"job_id": job_id, "pdf_url": f"/outputs/{job_id}.pdf", "slides_urls": paths, "slide_count": total}


if __name__ == "__main__":
    out = render_graphic({"style_slug": "amber_studio", "platform": "square_post", "job_id": "test_amber"})
    print(f"Visuel de test : {out}")
