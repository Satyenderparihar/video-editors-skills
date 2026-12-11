"""Programmatic YouTube thumbnail builder with layout presets + A/B variants.

Usage:
    python make_thumbnail.py --bg photo.jpg --claim "EDIT\nLIKE A PRO" --out out/a.jpg
    python make_thumbnail.py --bg photo.jpg --claim "STOP\nEDITING BAD" --layout split
    python make_thumbnail.py --bg photo.jpg --claim "EDIT LIKE A PRO" --variants

Outputs 1280x720 JPEG (YouTube's native thumbnail size) plus a 210x118 shrink proof
so you can verify legibility at the size it is actually seen.

The contrast audit measures the region the type ACTUALLY occupies, at its worst
(brightest) background pixel rather than the mean — a mean hides a hot spot that
swallows the text.
"""

import argparse
import os

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

W, H = 1280, 720
SHRINK = (210, 118)


# ---- colour / contrast ------------------------------------------------------

def _lin(v):
    v = v / 255.0
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def rel_lum(c):
    r, g, b = c[:3]
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast_ratio(a, b):
    """WCAG contrast ratio, 1..21. Body text needs >= 4.5, display text ideally >= 7."""
    la, lb = rel_lum(a), rel_lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def worst_bg_luminance(img, box, percentile=90):
    """Luminance of the brightest `percentile` of pixels inside box.

    Type loses against the lightest part of its background, not the average,
    so the audit has to look at the hot end of the distribution.
    """
    crop = img.crop(box).convert("L")
    if crop.width < 1 or crop.height < 1:
        return 0.0
    hist = crop.histogram()
    total = sum(hist)
    if total == 0:
        return 0.0
    target = total * percentile / 100.0
    acc = 0
    for value, count in enumerate(hist):
        acc += count
        if acc >= target:
            return _lin(value)
    return _lin(255)


def audit(img, box, text_colour=(255, 255, 255)):
    """Contrast ratio of text_colour against the worst background in box."""
    l_bg = worst_bg_luminance(img, box)
    l_tx = rel_lum(text_colour)
    hi, lo = max(l_bg, l_tx), min(l_bg, l_tx)
    return (hi + 0.05) / (lo + 0.05)


# ---- image helpers ----------------------------------------------------------

def fit_cover(img, w, h, focus_x=0.5, focus_y=0.5):
    """Scale + crop to exactly fill w x h. focus_* in 0..1 chooses the crop anchor."""
    r = max(w / img.width, h / img.height)
    nw, nh = max(w, int(img.width * r + 0.5)), max(h, int(img.height * r + 0.5))
    img = img.resize((nw, nh), Image.LANCZOS)
    x = int((nw - w) * focus_x)
    y = int((nh - h) * focus_y)
    return img.crop((x, y, x + w, y + h))


def radial_glow(size, colour, strength=0.55, radius=0.62):
    w, h = size
    mask = Image.new("L", size, 0)
    d = ImageDraw.Draw(mask)
    cx, cy = w // 2, h // 2
    steps = 64
    for i in range(steps, 0, -1):
        r = int(max(size) * radius * i / steps)
        v = int(255 * (1 - i / steps) ** 2 * strength)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=v)
    layer = Image.new("RGB", size, colour)
    return layer, mask.filter(ImageFilter.GaussianBlur(max(size) // 28))


def vignette(img, amount=0.45):
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    steps = 90
    for i in range(steps, 0, -1):
        r = int(max(w, h) * 0.85 * i / steps)
        d.ellipse([w // 2 - r, h // 2 - r, w // 2 + r, h // 2 + r],
                  fill=int(255 * amount * (i / steps) ** 2))
    mask = mask.filter(ImageFilter.GaussianBlur(max(w, h) // 40))
    return Image.composite(Image.new("RGB", (w, h), (0, 0, 0)), img, mask)


def load_font(size, bold=True):
    names = ["assets/Inter-Black.ttf", "assets/Inter-Bold.ttf"]
    names += ["C:/Windows/Fonts/ariblk.ttf", "C:/Windows/Fonts/arialbd.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    for n in names:
        if os.path.exists(n):
            try:
                return ImageFont.truetype(n, size)
            except OSError:
                continue
    return ImageFont.load_default()


def normalize_claim(claim):
    """Turn CLI-friendly escapes into real newlines.

    A shell passes "EDIT\\nLIKE A PRO" through as literal backslash + 'n', so a
    bare split("\n") never fires and the claim renders on one overflowing line.
    Accept both a real newline and the two-character escape.
    """
    return claim.replace("\\n", "\n").replace("\r\n", "\n").strip()


def draw_hard_shadow_text(d, xy, text, font, fill, shadow=(10, 10, 14),
                          off=9, stroke=0, stroke_fill=None):
    """Solid extruded drop shadow — the only shadow that survives a 210px shrink.

    Drawn as a stepped diagonal extrusion rather than an 8-way ring: a ring at
    these offsets reads as a second outline around large display type (visible
    doubling on thick strokes), while a diagonal extrusion reads as depth.
    """
    x, y = xy
    for i in range(off, 0, -1):
        d.text((x + i, y + i), text, font=font, fill=shadow,
               stroke_width=stroke, stroke_fill=shadow)
    d.text((x, y), text, font=font, fill=fill,
           stroke_width=stroke, stroke_fill=stroke_fill)


def _fit_lines(d, lines, start_size, max_w, floor=40):
    """Shrink the font until the widest line fits max_w."""
    size = start_size
    font = load_font(size)
    while max(d.textlength(ln, font=font) for ln in lines) > max_w and size > floor:
        size -= 4
        font = load_font(size)
    return size, font


def _stack_box(d, x, y, lines, font, step):
    widest = max(d.textlength(ln, font=font) for ln in lines)
    return (int(x), int(y), int(x + widest), int(y + step * len(lines)))


# ---- layouts (each returns the box the type occupies) -----------------------

def layout_face_left(canvas, claim, accent):
    """Photo/subject left, type stacked flush right on the right."""
    d = ImageDraw.Draw(canvas)
    lines = claim.upper().split("\n")
    size, font = _fit_lines(d, lines, 118, int(W * 0.50))
    step = int(size * 1.08)
    y = int(H * 0.5 - step * len(lines) / 2)
    box = None
    for ln in lines:
        tw = d.textlength(ln, font=font)
        x = int(W - W * 0.055 - tw)
        draw_hard_shadow_text(d, (x, y), ln, font, (255, 255, 255),
                              shadow=(8, 8, 12), off=max(4, size // 18),
                              stroke=max(2, size // 40), stroke_fill=(8, 8, 12))
        if box is None:
            box = _stack_box(d, x, y, lines, font, step)
        y += step
    return box or (0, 0, W, H)


def layout_split(canvas, claim, accent):
    """Hard vertical split: type in the left band, accent rule, photo on the right."""
    d = ImageDraw.Draw(canvas)
    lines = claim.upper().split("\n")
    size, font = _fit_lines(d, lines, 104, int(W * 0.42))
    step = int(size * 1.1)
    y = int(H * 0.5 - step * len(lines) / 2)
    x = int(W * 0.06)
    for i, ln in enumerate(lines):
        colour = accent if i == len(lines) - 1 else (255, 255, 255)
        draw_hard_shadow_text(d, (x, y), ln, font, colour,
                              shadow=(6, 6, 10), off=max(4, size // 18),
                              stroke=max(2, size // 44), stroke_fill=(6, 6, 10))
        y += step
    d.rectangle([int(W * 0.50), 0, int(W * 0.50) + 6, H], fill=accent)
    return _stack_box(d, x, int(H * 0.5 - step * len(lines) / 2), lines, font, step)


def layout_centred(canvas, claim, accent):
    """Subject centred; type stacked symmetrically."""
    d = ImageDraw.Draw(canvas)
    lines = claim.upper().split("\n")
    size, font = _fit_lines(d, lines, 112, int(W * 0.80))
    step = int(size * 1.12)
    y0 = int(H * 0.5 - step * len(lines) / 2)
    y = y0
    for ln in lines:
        tw = d.textlength(ln, font=font)
        draw_hard_shadow_text(d, (int(W / 2 - tw / 2), y), ln, font, (255, 255, 255),
                              shadow=(8, 8, 12), off=max(4, size // 16),
                              stroke=max(2, size // 38), stroke_fill=(8, 8, 12))
        y += step
    return _stack_box(d, int(W / 2 - max(d.textlength(l, font=font) for l in lines) / 2),
                      y0, lines, font, step)


def layout_numeral(canvas, claim, accent):
    """Huge leading token as the focal subject, remainder as a smaller line."""
    d = ImageDraw.Draw(canvas)
    parts = claim.upper().split("\n")
    hero, rest = parts[0], parts[1:]

    hsize = 320
    hfont = load_font(hsize)
    while d.textlength(hero, font=hfont) > W * 0.86 and hsize > 80:
        hsize -= 10
        hfont = load_font(hsize)
    hw = d.textlength(hero, font=hfont)
    hx = int(W / 2 - hw / 2)
    hy = int(H * 0.16)
    draw_hard_shadow_text(d, (hx, hy), hero, hfont, accent,
                          shadow=(6, 6, 10), off=10, stroke=4, stroke_fill=(6, 6, 10))
    box = (hx, hy, int(hx + hw), int(hy + hsize))

    if rest:
        rsize, rfont = _fit_lines(d, rest, 84, W * 0.80, floor=32)
        step = int(rsize * 1.14)
        y = int(hy + hsize * 1.02)
        for ln in rest:
            tw = d.textlength(ln, font=rfont)
            draw_hard_shadow_text(d, (int(W / 2 - tw / 2), y), ln, rfont, (255, 255, 255),
                                  shadow=(6, 6, 10), off=6, stroke=2, stroke_fill=(6, 6, 10))
            y += step
        rbox = (int(W / 2 - max(d.textlength(l, font=rfont) for l in rest) / 2),
                int(hy + hsize * 1.02), int(W), y)
        box = (min(box[0], rbox[0]), box[1], max(box[2], rbox[2]), max(box[3], rbox[3]))
    return box


LAYOUTS = {
    "face-left": layout_face_left,
    "split": layout_split,
    "centred": layout_centred,
    "numeral": layout_numeral,
}


# ---- build ------------------------------------------------------------------

def build(bg_path, claim, out, layout="face-left", accent=(255, 210, 0),
          darken=0.72, desat=0.85, glow_strength=0.45, vig=0.40, focus=(0.5, 0.5)):
    claim = normalize_claim(claim)

    if bg_path:
        bg = fit_cover(Image.open(bg_path).convert("RGB"), W, H, *focus)
    else:
        bg = Image.new("RGB", (W, H), (12, 16, 26))

    bg = ImageEnhance.Brightness(bg).enhance(darken)
    bg = ImageEnhance.Color(bg).enhance(desat)

    layer, mask = radial_glow((W, H), accent, glow_strength)
    bg = Image.composite(layer, bg, mask)
    bg = vignette(bg, vig)

    # The layout returns the region its type occupies. Draw onto a throwaway copy
    # first to learn that box, then audit the CLEAN background there — auditing
    # after the real draw would just measure the white glyphs against themselves.
    scratch = bg.copy()
    box = LAYOUTS[layout](scratch, claim, accent)
    ratio = audit(bg, box)

    LAYOUTS[layout](bg, claim, accent)

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    bg.save(out, quality=92, optimize=True, progressive=True)
    bg.resize(SHRINK, Image.LANCZOS).save(
        out.rsplit(".", 1)[0] + "_210.jpg", quality=92, optimize=True)
    return out, ratio, box


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bg", default=None, help="background photo (omit for a flat dark field)")
    ap.add_argument("--claim", required=True, help="use \\n for line breaks")
    ap.add_argument("--out", default="out/thumb.jpg")
    ap.add_argument("--layout", default="face-left", choices=list(LAYOUTS))
    ap.add_argument("--accent", default="255,210,0")
    ap.add_argument("--darken", type=float, default=0.72)
    ap.add_argument("--focus", default="0.5,0.5", help="crop anchor x,y in 0..1")
    ap.add_argument("--variants", action="store_true",
                    help="emit 3 strategically different variants for YouTube Test & Compare")
    a = ap.parse_args()

    accent = tuple(int(x) for x in a.accent.split(","))
    focus = tuple(float(x) for x in a.focus.split(","))
    base = a.out.rsplit(".", 1)[0]

    def report(path, ratio):
        flag = "OK " if ratio >= 4.5 else "LOW"
        print(f"  [{flag}] {path}   worst-case text/bg contrast {ratio:.2f}:1")
        if ratio < 4.5:
            print("       -> raise --darken, or move the type off the bright region")

    if a.variants:
        jobs = [
            (f"{base}_A_type-led.jpg", "face-left", 0.66),
            (f"{base}_B_split.jpg", "split", 0.78),
            (f"{base}_C_numeral.jpg", "numeral", 0.88),
        ]
        for path, lay, dark in jobs:
            p, ratio, _ = build(a.bg, a.claim, path, layout=lay, accent=accent,
                                darken=dark, focus=focus)
            report(p, ratio)
    else:
        p, ratio, _ = build(a.bg, a.claim, a.out, layout=a.layout,
                            accent=accent, darken=a.darken, focus=focus)
        report(p, ratio)


if __name__ == "__main__":
    main()
