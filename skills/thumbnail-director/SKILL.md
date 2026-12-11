---
name: thumbnail-director
description: Design and render high-CTR YouTube thumbnails with a programmatic pipeline (Python+PIL or HTML/canvas), including composition grids, contrast maths, type hierarchy, face/hook treatment, and A/B variants. Use when the user asks for a thumbnail, cover image, video preview, or help making their thumbnails get more clicks.
---

# Thumbnail Director

A thumbnail has one job: **win the click against the other 15 on screen**, at 210×118px on
desktop and ~110×62px on mobile. It is not a poster, not a title card, and not a place for
detail. Design for the shrink.

## 0. Reality check

**Genuinely doable:** layout, hierarchy, typography, contrast, colour, shape composition,
programmatic rendering at exact YouTube sizes, systematic A/B variants, text overlays, graphic
elements (arrows, circles, glows, gradients, noise), compositing a cutout of a supplied photo,
and generating the file ready to upload.

**Not doable:** generating a photorealistic human face/expression from nothing, or restoring a
person into a pose they were never in. That needs a real photo or an image model. If the user
wants their face on it, ask for a photo with clean background and I will cut it out and build
around it.

## 1. The rules, with the reasons

### Legibility floor
At 210px wide, you get roughly **3–5 words maximum**, at a cap height of at least 14px in the
final render. Anything smaller is noise on desktop and invisible on mobile.

### The 3-element limit
One thumbnail carries:
1. **One subject** (face, product, object) — the focal point
2. **One claim** (≤5 words of type)
3. **One directional device** (arrow, gaze, pointing, contrast edge) that leads the eye to the claim

Add a fourth element and comprehension drops. This is the rule most amateur thumbnails break.

### Focal hierarchy
Pick exactly one thing that should be seen first, and make it win by ≥2:1 on every axis:

| Axis | How the focal point wins |
|---|---|
| Luminance | Brightest region in the frame |
| Saturation | Highest-chroma element, or the only saturated thing on a desaturated field |
| Scale | Largest single shape |
| Sharpness | Only element in critical focus |
| Isolation | Surrounded by negative space |

### Contrast and colour
- Text must hit **≥ 4.5:1** against its immediate background, ideally 7:1. Compute it — don't eyeball.
- 2–3 hues maximum. One dominant, one accent.
- **Complementary split** is the most reliable click pattern: warm subject on cool field, or
  vice versa. Face on teal/orange background is the industry default for a reason.
- Avoid YouTube red (`#FF0000`) and near-white full-field backgrounds — they fight the UI chrome.

### Face rules (when a person is in frame)
- Eyes on the **upper third** line, never dead-centre.
- Expression should be **readable at 60px** — big emotion, unambiguous. Micro-expressions die.
- Eye contact out of frame, toward the text, not at the viewer — it directs attention.
- High-contrast rim light separates the head from the background. Without it, hair vanishes.

### Safe zones and the shrink test
- Keep all text within the central 90% — corners get rounded/cropped in some surfaces.
- Bottom-right ~12% is where the duration badge lands. Keep it clear.
- **Always** view the result at 210×118 before approving. Zoom in and you will approve things
  that don't work.

## 2. Composition patterns that reliably work

Pick one; don't blend them.

| Pattern | Layout | Best for |
|---|---|---|
| **Split** | Hard vertical split, subject one side, type the other | Before/after, comparison, versus |
| **Centred hero** | Subject centre, type above and below, radial glow behind | Product, single strong object |
| **Face-left type-right** | Face 40% left, 3 stacked words right-aligned | Talking-head, opinion, tutorial |
| **Number/result** | Huge numeral or figure as the subject itself | Listicles, "I made ₹X", "30 days" |
| **Object + arrow** | Small object, big arrow to consequence | Reveal, "this is why" |
| **Clean minimal** | One object, huge negative space, 2 words | Premium/authority positioning |

## 3. Type system

- **One family, two weights.** Heavy (800/900) for the claim, Medium for a qualifier.
- Size ratio 3:1 between claim and qualifier.
- Claim: 2 lines maximum, ragged right, never justified.
- **Do not** use all-caps for more than 4 words — it reduces word-shape recognition.
- Outline/stroke: use only when the background is busy and uncontrolled. A 4–6px outer stroke
  at the final scale, in a colour contrasting BOTH the fill and the background.
- Drop shadow: 0 blur, 0 offset, single hard 6–10px block behind text. A soft blur shadow is
  invisible at thumbnail scale and just muddies it.
- Emphasis: change colour or size for one word. Never underline, never italics.

## 4. Render pipeline

### Path A — Python + PIL (precise, scriptable, batch-friendly)

```python
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import os

W, H = 1280, 720                     # render at 1280x720 = YouTube's actual thumbnail size
OUT = "out/thumb.jpg"

def fit_cover(img, w, h):
    """Scale + centre-crop to exactly fill w x h without distortion."""
    r = max(w / img.width, h / img.height)
    img = img.resize((int(img.width * r + .5), int(img.height * r + .5)), Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((x, y, x + w, y + h))

def radial_glow(size, colour, strength=1.0):
    g = Image.new("L", size, 0)
    d = ImageDraw.Draw(g)
    cx, cy = size[0] // 2, size[1] // 2
    steps = 60
    for i in range(steps, 0, -1):
        r = int(max(size) * 0.62 * i / steps)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=int(255 * (1 - i / steps) ** 2 * strength))
    glow = Image.new("RGB", size, colour)
    return glow, g.filter(ImageFilter.GaussianBlur(max(size) // 24))

def hard_shadow_text(d, xy, text, font, fill, shadow=(0, 0, 0), off=8, stroke=0, stroke_fill=None):
    """Block shadow behind type — readable at 210px, unlike a blurred one."""
    x, y = xy
    for dx in (-off, 0, off):
        for dy in (-off, 0, off):
            if dx or dy:
                d.text((x + dx, y + dy), text, font=font, fill=shadow)
    d.text(xy, text, font=font, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)

def build(bg_path, claim, out=OUT, accent=(255, 210, 0), W=1280, H=720):
    bg = fit_cover(Image.open(bg_path).convert("RGB"), W, H)
    # grade: darken + desaturate the field so type can win
    bg = ImageEnhance.Brightness(bg).enhance(0.72)
    bg = ImageEnhance.Color(bg).enhance(0.85)

    glow, mask = radial_glow((W, H), accent, 0.55)
    bg = Image.composite(glow, bg, mask)

    d = ImageDraw.Draw(bg)
    font = ImageFont.truetype("assets/Inter-Black.ttf", 132)
    # place on the left rule, upper third
    lines = claim.upper().split("\n")
    y = int(H * 0.16)
    for ln in lines:
        hard_shadow_text(d, (int(W * 0.055), y), ln, font,
                         (255, 255, 255), shadow=(12, 12, 16), off=9,
                         stroke=3, stroke_fill=(12, 12, 16))
        y += int(132 * 1.06)

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    bg.save(out, quality=92, optimize=True, progressive=True)
    # always emit the shrink proof
    bg.resize((210, 118), Image.LANCZOS).save(out.replace(".jpg", "_210.jpg"), quality=92)
    return out
```

### Path B — HTML/CSS → screenshot (best for designed/graphic thumbnails)

Build a 1280×720 page, then screenshot at exactly 1280×720 with device scale 1. This gives you
real gradients, blends, backdrop filters and web fonts that PIL cannot do.

```html
<div style="width:1280px;height:720px;position:relative;overflow:hidden;
            background:radial-gradient(circle at 68% 42%, #1b2a4a 0%, #070b14 68%);
            font-family:Inter,sans-serif">
  <div style="position:absolute;left:64px;top:110px;color:#fff;font-weight:900;
              font-size:128px;line-height:1.02;text-shadow:6px 6px 0 #000">
    EDIT LIKE<br>A PRO
  </div>
</div>
```

## 5. Variant engine — always ship 3

Never deliver one thumbnail. Render three that differ in *strategy*, not just colour:

| Variant | What changes | Purpose |
|---|---|---|
| A — control | The analysed best-practice layout | Baseline |
| B — type-led | Claim much larger, subject cropped tighter | Tests whether the words sell it |
| C — subject-led | No/mimimal type, subject dominates | Tests whether the visual sells it |

Then tell the user to run a YouTube "Test & Compare" on all three — YouTube serves them
head-to-head and picks the winner statistically. This is free and is the only real answer to
"which thumbnail works".

## 6. Quality gate

Before delivering, verify every one:

1. **Shrink test** — at 210×118 the claim is readable in under 1 second.
2. **Contrast** — measured ratio of text vs background ≥ 4.5:1 (compute, don't guess).
3. **Squint test** — blur to 10% and check only one focal point survives.
4. **Element count** — subject + claim + one device. Not four.
5. **Word count** — ≤5 words of type at 210px unless it's a deliberate single big letterform.
6. **Safe zones** — nothing critical in the bottom-right badge area or the outer 5%.
7. **File** — 1280×720, JPEG q90+, under 2MB (YouTube's hard limit).
8. **No UI collision** — not red-on-white, doesn't blend into the YouTube dark or light theme.

## 7. Anti-patterns

- Six words of small text with a soft shadow
- Full-frame stock photo with a caption slapped in a corner
- Blurred drop shadows on type
- Rainbow palette
- Text centred over the subject's face
- Arrows pointing at nothing
- Emoji as the primary focal element
- Yellow-on-white or red-on-red (contrast collapse)
- Rendering at 1920×1080 and letting YouTube downscale — render at native 1280×720
