"""توليد صور الواجهة: الخلفية واللوحة والشعار والأيقونات.

كل الرسم إجرائي بـ PIL، بلا صور خارجية.
يُنتج ``assets/art/ui.png`` بحجم 2360x1690 (ضعف التصميم 1180x845).
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ART = ROOT / "assets" / "art"
ICONS = ART / "icons"

DESIGN_W, DESIGN_H = 1180, 845
S = 2  # الرسم بضعف الحجم ثم التصغير

GOLD = (232, 194, 122)
GOLD_LIGHT = (250, 229, 178)
GOLD_DEEP = (166, 121, 55)
CREAM = (246, 236, 214)

ICK = 4  # تكبير الأيقونات


# --------------------------------------------------------------------------- #
# أدوات
# --------------------------------------------------------------------------- #
def gradient(size, stops):
    width, height = size
    column = Image.new("RGB", (1, height))
    pixels = column.load()
    for y in range(height):
        t = y / max(1, height - 1)
        color = stops[-1][1]
        for index in range(len(stops) - 1):
            start_t, start_c = stops[index]
            end_t, end_c = stops[index + 1]
            if start_t <= t <= end_t:
                span = max(1e-6, end_t - start_t)
                local = (t - start_t) / span
                color = tuple(
                    int(start_c[i] + (end_c[i] - start_c[i]) * local) for i in range(3)
                )
                break
        pixels[0, y] = color
    return column.resize((width, height), Image.Resampling.BILINEAR)


def vertical_alpha(size, stops):
    return gradient(size, stops).convert("L")


def glow(size, center, radius, color, strength=1.0, power=2.0):
    layer = Image.new("L", size, 0)
    draw = ImageDraw.Draw(layer)
    steps = 40
    for index in range(steps, 0, -1):
        t = index / steps
        value = int(255 * strength * (1 - t) ** power)
        r = radius * t
        draw.ellipse(
            [center[0] - r, center[1] - r * 0.85, center[0] + r, center[1] + r * 0.85],
            fill=value,
        )
    layer = layer.filter(ImageFilter.GaussianBlur(radius * 0.10))
    canvas = Image.new("RGBA", size, color + (0,))
    canvas.putalpha(layer)
    return canvas


def soft_blob(size, box, color, blur):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse(box, fill=color + (255,))
    return layer.filter(ImageFilter.GaussianBlur(blur))


def crescent(draw, center, radius, thickness, color, cut_color=(0, 0, 0, 0)):
    x, y = center
    draw.ellipse([x - radius, y - radius, x + radius, y + radius], fill=color)
    cut = radius * (1 - thickness)
    offset = radius * 0.40
    draw.ellipse([x - cut + offset, y - cut, x + cut + offset, y + cut], fill=cut_color)


def quad(p0, p1, p2, steps=16):
    points = []
    for index in range(steps + 1):
        t = index / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        points.append((x, y))
    return points


# --------------------------------------------------------------------------- #
# معمار المسجد
# --------------------------------------------------------------------------- #
def onion(draw, cx, base, w, h, color):
    draw.ellipse([cx - w / 2, base - h * 0.80, cx + w / 2, base], fill=color)
    draw.polygon(
        [
            (cx - w * 0.34, base - h * 0.62),
            (cx - w * 0.21, base - h * 0.88),
            (cx, base - h),
            (cx + w * 0.21, base - h * 0.88),
            (cx + w * 0.34, base - h * 0.62),
        ],
        fill=color,
    )


def finial(draw, cx, top, unit, color):
    draw.line([(cx, top - 22 * unit), (cx, top - 3 * unit)], fill=color, width=max(2, int(2.6 * unit)))
    draw.ellipse([cx - 5 * unit, top - 10 * unit, cx + 5 * unit, top - 1 * unit], fill=color)
    crescent(draw, (cx, top - 28 * unit), 8 * unit, 0.5, color)


def arch_window(draw, cx, base, w, h, color):
    draw.rectangle([cx - w / 2, base - h * 0.62, cx + w / 2, base], fill=color)
    draw.pieslice([cx - w / 2, base - h, cx + w / 2, base - h + w], 180, 360, fill=color)


def minaret(draw, cx, base, height, unit, color, lit=None):
    w = 13 * unit
    draw.polygon(
        [
            (cx - w, base),
            (cx - w * 0.60, base - height),
            (cx + w * 0.60, base - height),
            (cx + w, base),
        ],
        fill=color,
    )
    for level in (0.34, 0.66):
        y = base - height * level
        draw.rectangle([cx - w * 1.6, y - 3 * unit, cx + w * 1.6, y + 2 * unit], fill=color)
    draw.rectangle([cx - w * 0.95, base - height * 1.05, cx + w * 0.95, base - height], fill=color)
    onion(draw, cx, base - height * 1.05, w * 2.1, 30 * unit, color)
    finial(draw, cx, base - height * 1.05 - 30 * unit, unit, color)
    if lit:
        draw.rectangle([cx - w * 0.28, base - height * 0.55, cx + w * 0.28, base - height * 0.44], fill=lit)


def mosque(draw, cx, base, unit, color, lit=None):
    body_w = 380 * unit
    body_h = 88 * unit
    top = base - body_h
    draw.rectangle([cx - body_w / 2, top, cx + body_w / 2, base], fill=color)

    bays = 9
    bay_w = body_w / bays
    for index in range(bays):
        bx = cx - body_w / 2 + bay_w * (index + 0.5)
        arch_window(draw, bx, base, bay_w * 0.50, 24 * unit, color)
        if lit is not None and 1 <= index <= bays - 2 and index % 2 == 0:
            arch_window(draw, bx, base, bay_w * 0.28, 15 * unit, lit)

    onion(draw, cx, top + 3 * unit, 170 * unit, 104 * unit, color)
    draw.rectangle([cx - 60 * unit, top - 6 * unit, cx + 60 * unit, top + 5 * unit], fill=color)
    finial(draw, cx, top - 104 * unit, unit, color)

    for sign in (-1, 1):
        sx = cx + sign * 122 * unit
        onion(draw, sx, top + 3 * unit, 78 * unit, 56 * unit, color)
        finial(draw, sx, top - 52 * unit, unit * 0.75, color)

    for sign in (-1, 1):
        minaret(draw, cx + sign * 214 * unit, base, 205 * unit, unit, color, lit)


def palm(draw, x, base, height, unit, color):
    top = (x + 6 * unit, base - height)
    draw.line([(x, base), top], fill=color, width=max(2, int(5 * unit)))
    for index in range(7):
        angle = math.radians(-168 + index * 26)
        reach = (42 + (index % 3) * 10) * unit
        tip = (top[0] + math.cos(angle) * reach, top[1] + math.sin(angle) * reach * 0.55)
        control = (top[0] + math.cos(angle) * reach * 0.5, top[1] + math.sin(angle) * reach * 0.5 - 12 * unit)
        points = quad(top, control, tip, 10)
        draw.line(points, fill=color, width=max(2, int(3.4 * unit)), joint="curve")
        tail = quad(tip, (tip[0], tip[1] + 12 * unit), (tip[0] + 5 * unit, tip[1] + 26 * unit), 6)
        draw.line(tail, fill=color, width=max(1, int(2 * unit)), joint="curve")


def city(draw, width, base, unit, color, warm, density=26, seed=4):
    rng = random.Random(seed)
    for _ in range(density):
        bx = rng.uniform(-20, width + 20)
        bw = rng.uniform(12, 46) * unit
        bh = rng.uniform(12, 58) * unit
        draw.rectangle([bx, base - bh, bx + bw, base], fill=color)
        for _ in range(int(bh / max(1, 10 * unit))):
            wy = base - rng.uniform(5 * unit, max(6 * unit, bh - 4 * unit))
            draw.rectangle([bx + bw * 0.34, wy, bx + bw * 0.66, wy + 2.0 * unit], fill=warm)


# --------------------------------------------------------------------------- #
# الخلفية
# --------------------------------------------------------------------------- #
def make_background(width=DESIGN_W * S, height=DESIGN_H * S):
    size = (width, height)
    base = gradient(
        size,
        [
            (0.00, (4, 8, 18)),
            (0.18, (6, 13, 26)),
            (0.35, (8, 18, 34)),
            (0.55, (9, 18, 32)),
            (0.70, (15, 22, 33)),
            (0.82, (26, 25, 28)),
            (0.92, (36, 30, 26)),
            (1.00, (16, 15, 16)),
        ],
    ).convert("RGBA")

    rng = random.Random(17)
    for _ in range(20):
        cx = rng.uniform(0, width)
        cy = rng.uniform(height * 0.02, height * 0.50)
        cw = rng.uniform(200, 660) * S
        ch = rng.uniform(24, 70) * S
        base.alpha_composite(
            soft_blob(size, [cx - cw / 2, cy, cx + cw / 2, cy + ch], (54, 84, 126), 32 * S)
        )

    stars = Image.new("RGBA", size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(stars)
    rng = random.Random(9)
    for _ in range(680):
        sx = rng.uniform(0, width)
        sy = rng.uniform(0, height * 0.55)
        r = rng.uniform(0.6, 2.0) * S
        sdraw.ellipse([sx, sy, sx + r, sy + r], fill=(255, 246, 220, rng.randint(26, 170)))
    for _ in range(20):
        sx = rng.uniform(0, width)
        sy = rng.uniform(0, height * 0.30)
        r = rng.uniform(1.8, 3.0) * S
        sdraw.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 250, 232, 200))
    base.alpha_composite(stars)

    moon_center = (width * 0.470, height * 0.080)
    radius = width * 0.017
    base.alpha_composite(glow(size, moon_center, radius * 7.5, (255, 212, 146), 0.50))
    moon = Image.new("RGBA", size, (0, 0, 0, 0))
    crescent(ImageDraw.Draw(moon), moon_center, radius, 0.56, (249, 230, 178, 255))
    base.alpha_composite(moon)

    base.alpha_composite(
        glow(size, (width * 0.70, height * 0.30), width * 0.30, (255, 170, 96), 0.34)
    )

    scene = Image.new("RGBA", size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(scene)
    base_y = height * 0.300
    unit = 0.74 * S
    base.alpha_composite(glow(size, (width * 0.70, base_y - 40 * S), width * 0.26, (255, 168, 96), 0.30))
    city(sdraw, width, base_y, 0.50 * S, (5, 10, 19, 255), (255, 184, 104, 150), density=44)
    mosque(sdraw, width * 0.700 + 3 * S, base_y - 3 * S, unit, (255, 186, 118, 130))
    mosque(sdraw, width * 0.700, base_y, unit, (6, 11, 20, 255), (255, 194, 112, 235))
    mosque(sdraw, width * 0.220, base_y + 6 * S, unit * 0.45, (5, 10, 19, 255), None)
    palm(sdraw, width * 0.050, base_y + 10 * S, 150 * unit, unit * 0.62, (5, 10, 19, 255))
    palm(sdraw, width * 0.098, base_y + 6 * S, 112 * unit, unit * 0.52, (5, 10, 19, 255))
    palm(sdraw, width * 0.895, base_y + 8 * S, 140 * unit, unit * 0.56, (5, 10, 19, 255))
    palm(sdraw, width * 0.950, base_y + 4 * S, 108 * unit, unit * 0.48, (5, 10, 19, 255))
    base.alpha_composite(scene)

    base.alpha_composite(
        glow(size, (width * 0.66, height * 0.34), width * 0.42, (255, 148, 64), 0.22)
    )

    # تعتيم متدرج حتى تصبح البطاقات مقروءة
    veil = Image.new("RGBA", size, (4, 9, 17, 255))
    mask = vertical_alpha(
        (1, height),
        [(0.00, (30, 30, 30)), (0.14, (90, 90, 90)), (0.26, (165, 165, 165)),
         (0.48, (215, 215, 215)), (1.00, (238, 238, 238))],
    ).resize((width, height))
    veil.putalpha(mask)
    base.alpha_composite(veil)

    vignette = Image.new("L", size, 0)
    ImageDraw.Draw(vignette).ellipse(
        [-width * 0.12, -height * 0.20, width * 1.12, height * 1.20], fill=255
    )
    vignette = vignette.filter(ImageFilter.GaussianBlur(width * 0.07))
    dark = Image.new("RGBA", size, (0, 0, 0, 255))
    dark.putalpha(vignette.point(lambda v: int((255 - v) * 0.70)))
    base.alpha_composite(dark)
    return base.convert("RGB")


# --------------------------------------------------------------------------- #
# لوحة الصلاة القادمة
# --------------------------------------------------------------------------- #
def _dark_band(size, width, height):
    band = Image.new("RGBA", size, (4, 9, 18, 255))
    mask = vertical_alpha(
        (1, height),
        [(0.00, (225, 225, 225)), (0.34, (165, 165, 165)), (0.52, (70, 70, 70)), (1.00, (0, 0, 0))],
    ).resize((width, height))
    band.putalpha(mask)
    return band


def make_hero(width=725 * S, height=566 * S):
    size = (width, height)
    panel = gradient(
        size,
        [
            (0.00, (5, 11, 22)),
            (0.28, (7, 15, 30)),
            (0.50, (10, 20, 38)),
            (0.68, (20, 26, 40)),
            (0.84, (58, 38, 34)),
            (1.00, (16, 13, 15)),
        ],
    ).convert("RGBA")

    rng = random.Random(31)
    stars = Image.new("RGBA", size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(stars)
    for _ in range(160):
        sx = rng.uniform(width * 0.05, width * 0.95)
        sy = rng.uniform(height * 0.01, height * 0.45)
        r = rng.uniform(0.6, 1.7) * S
        sdraw.ellipse([sx, sy, sx + r, sy + r], fill=(255, 248, 226, rng.randint(26, 140)))
    panel.alpha_composite(stars)

    for _ in range(7):
        cx = rng.uniform(width * 0.05, width * 0.95)
        cy = rng.uniform(height * 0.12, height * 0.45)
        panel.alpha_composite(
            soft_blob(size, [cx - 160 * S, cy, cx + 160 * S, cy + 26 * S], (42, 64, 100), 22 * S)
        )

    panel.alpha_composite(_dark_band(size, width, height))

    panel.alpha_composite(
        glow(size, (width * 0.50, height * 0.80), width * 0.55, (255, 150, 66), 0.52, power=1.2)
    )
    panel.alpha_composite(
        glow(size, (width * 0.72, height * 0.78), width * 0.26, (255, 198, 120), 0.38, power=1.3)
    )

    base_y = height * 0.800
    unit = 0.55 * S
    scene = Image.new("RGBA", size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(scene)
    city(sdraw, width, base_y, 0.40 * S, (10, 13, 21, 255), (255, 196, 112, 200), density=40, seed=8)
    mosque(sdraw, width * 0.50 + 3 * S, base_y - 3 * S, unit, (255, 178, 106, 80))
    mosque(sdraw, width * 0.50, base_y, unit, (10, 13, 21, 255), (255, 198, 116, 230))
    mosque(sdraw, width * 0.14, base_y + 2 * S, unit * 0.52, (10, 13, 21, 255), (255, 196, 112, 170))
    mosque(sdraw, width * 0.86, base_y + 2 * S, unit * 0.52, (10, 13, 21, 255), (255, 196, 112, 170))
    palm(sdraw, width * 0.025, base_y, 120 * unit, unit * 0.7, (10, 13, 21, 255))
    palm(sdraw, width * 0.065, base_y, 92 * unit, unit * 0.6, (10, 13, 21, 255))
    palm(sdraw, width * 0.945, base_y, 104 * unit, unit * 0.65, (10, 13, 21, 255))
    palm(sdraw, width * 0.975, base_y, 128 * unit, unit * 0.7, (10, 13, 21, 255))
    panel.alpha_composite(scene)

    # إطار ذهبي
    frame = Image.new("RGBA", size, (0, 0, 0, 0))
    fdraw = ImageDraw.Draw(frame)
    fdraw.rounded_rectangle(
        [2.5 * S, 2.5 * S, width - 2.5 * S, height - 2.5 * S],
        radius=24 * S,
        outline=(216, 174, 102, 255),
        width=max(1, int(1.5 * S)),
    )
    fdraw.rounded_rectangle(
        [9 * S, 9 * S, width - 9 * S, height - 9 * S],
        radius=18 * S,
        outline=(158, 116, 54, 110),
        width=max(1, int(0.6 * S)),
    )

    # قوس المحراب
    apex = (width * 0.5, 12 * S)
    shoulder = 0.108
    left_x = width * 0.062
    right_x = width * 0.938
    foot_y = height * 0.815
    arch = [(left_x, foot_y)]
    steps = 52
    for index in range(steps, -1, -1):
        t = index / steps
        x = apex[0] - (apex[0] - left_x) * t
        y = apex[1] + (height * shoulder - apex[1]) * math.sin(math.pi / 2 * t)
        arch.append((x, y))
    for index in range(1, steps + 1):
        t = index / steps
        x = apex[0] + (right_x - apex[0]) * t
        y = apex[1] + (height * shoulder - apex[1]) * math.sin(math.pi / 2 * t)
        arch.append((x, y))
    arch.append((right_x, foot_y))
    fdraw.line(arch, fill=(216, 174, 102, 210), width=max(1, int(1.3 * S)), joint="curve")
    fdraw.line(
        [(x, y + 7 * S) for x, y in arch],
        fill=(150, 108, 50, 80),
        width=max(1, int(0.5 * S)),
        joint="curve",
    )

    fdraw.ellipse(
        [apex[0] - 6.5 * S, apex[1] - 8 * S, apex[0] + 6.5 * S, apex[1] + 5 * S],
        outline=(232, 194, 122, 235),
        width=max(1, int(1.0 * S)),
    )
    fdraw.line(
        [apex[0], apex[1] - 24 * S, apex[0], apex[1] - 10 * S],
        fill=(232, 194, 122, 235),
        width=max(1, int(1.0 * S)),
    )

    for cx, cy, mirrored in (
        (54 * S, 54 * S, False),
        (width - 54 * S, 54 * S, True),
    ):
        arabesque(fdraw, cx, cy, 30 * S, (214, 172, 100, 95), mirrored)

    # تذييل اللوحة (مقصوص بزوايا دائرية)
    footer = Image.new("RGBA", size, (0, 0, 0, 0))
    fd = ImageDraw.Draw(footer)
    fd.rounded_rectangle(
        [2.5 * S, height * 0.815, width - 2.5 * S, height - 2.5 * S],
        radius=24 * S,
        fill=(4, 9, 18, 238),
    )
    fd.rectangle([2.5 * S, height * 0.815, width - 2.5 * S, height * 0.815 + 24 * S], fill=(4, 9, 18, 238))
    fd.line(
        [(width * 0.055, height * 0.815), (width * 0.945, height * 0.815)],
        fill=(214, 172, 100, 140),
        width=max(1, int(0.9 * S)),
    )
    for x in (width * 0.345, width * 0.655):
        fd.line(
            [(x, height * 0.825), (x, height * 0.975)],
            fill=(214, 172, 100, 85),
            width=max(1, int(0.5 * S)),
        )
    panel.alpha_composite(footer)

    panel.alpha_composite(frame)

    # كبسولتان: عنوان الصلاة القادمة ووقت الأذان
    pills = Image.new("RGBA", size, (0, 0, 0, 0))
    pdraw = ImageDraw.Draw(pills)
    for cy, pw, ph, alpha in ((58 * S, 208, 36, 205), (324 * S, 154, 40, 225)):
        pdraw.rounded_rectangle(
            [width / 2 - pw / 2 * S, cy - ph / 2 * S, width / 2 + pw / 2 * S, cy + ph / 2 * S],
            radius=ph / 2 * S,
            fill=(6, 12, 22, alpha),
            outline=(214, 172, 100, 135),
            width=max(1, int(0.9 * S)),
        )
    panel.alpha_composite(pills)
    halo = Image.new("RGBA", size, (0, 0, 0, 0))
    alpha = frame.split()[-1].filter(ImageFilter.GaussianBlur(6 * S))
    halo.paste((226, 178, 106, 255), (0, 0), alpha.point(lambda v: int(v * 0.30)))
    panel.alpha_composite(halo)
    return panel


def arabesque(draw, cx, cy, size, color, mirrored=False):
    sign = -1 if mirrored else 1
    for index in range(3):
        inset = index * size * 0.24
        box = [cx - size + inset, cy - size + inset, cx + size - inset, cy + size - inset]
        start, end = (0, 90) if sign > 0 else (90, 180)
        draw.arc(box, start, end, fill=color, width=max(1, int(size // 24)))


# --------------------------------------------------------------------------- #
# الشعار
# --------------------------------------------------------------------------- #
def gold_shape(size, mask, shine=0.0):
    paint = gradient(
        size,
        [(0.0, (255, 242, 205)), (0.30, GOLD_LIGHT), (0.55, GOLD), (0.80, GOLD_DEEP), (1.0, (128, 90, 40))],
    )
    image = Image.new("RGBA", size, (0, 0, 0, 0))
    image.paste(paint, (0, 0), mask)
    if shine:
        highlight = Image.new("L", size, 0)
        ImageDraw.Draw(highlight).ellipse(
            [-size[0] * 0.30, -size[1] * 0.85, size[0] * 0.55, size[1] * 0.40], fill=255
        )
        highlight = highlight.filter(ImageFilter.GaussianBlur(size[1] * 0.07))
        layer = Image.new("RGBA", size, (255, 250, 232, 0))
        layer.putalpha(highlight.point(lambda v: int(v * shine)))
        image.alpha_composite(Image.composite(layer, Image.new("RGBA", size, (0, 0, 0, 0)), mask))
    return image


def make_logo(width=150 * S, height=168 * S):
    size = (width, height)
    mask = Image.new("L", size, 0)
    draw = ImageDraw.Draw(mask)
    cx = width * 0.5
    u = height / 200
    base = height * 0.90

    # المنصة
    draw.ellipse([cx - 70 * u, base - 9 * u, cx + 70 * u, base + 10 * u], fill=255)
    draw.rectangle([cx - 70 * u, base - 9 * u, cx + 70 * u, base], fill=255)

    # الجسم والأروقة
    draw.rectangle([cx - 38 * u, base - 70 * u, cx + 38 * u, base - 2 * u], fill=255)
    for offset in (-24, 0, 24):
        arch_window(draw, cx + offset * u, base - 4 * u, 13 * u, 30 * u, 255)

    # الطبل والقبة
    draw.rectangle([cx - 26 * u, base - 82 * u, cx + 26 * u, base - 68 * u], fill=255)
    onion(draw, cx, base - 82 * u, 72 * u, 62 * u, 255)
    draw.line([(cx, base - 150 * u), (cx, base - 136 * u)], fill=255, width=int(3.0 * u))
    crescent(draw, (cx, base - 158 * u), 13 * u, 0.52, 255, cut_color=0)

    # قباب جانبية
    for sign in (-1, 1):
        onion(draw, cx + sign * 30 * u, base - 70 * u, 30 * u, 24 * u, 255)

    # المآذن
    for sign in (-1, 1):
        mx = cx + sign * 57 * u
        draw.polygon(
            [
                (mx - 6 * u, base - 3 * u),
                (mx - 4 * u, base - 118 * u),
                (mx + 4 * u, base - 118 * u),
                (mx + 6 * u, base - 3 * u),
            ],
            fill=255,
        )
        draw.rectangle([mx - 8.5 * u, base - 84 * u, mx + 8.5 * u, base - 79 * u], fill=255)
        draw.rectangle([mx - 8 * u, base - 44 * u, mx + 8 * u, base - 40 * u], fill=255)
        onion(draw, mx, base - 118 * u, 20 * u, 16 * u, 255)
        draw.line([(mx, base - 140 * u), (mx, base - 132 * u)], fill=255, width=int(2.2 * u))
        crescent(draw, (mx, base - 146 * u), 8 * u, 0.5, 255, cut_color=0)

    draw.arc(
        [cx - 78 * u, base - 18 * u, cx + 78 * u, base + 22 * u], 0, 180, fill=255, width=int(3.2 * u)
    )

    logo = gold_shape(size, mask, shine=0.55)

    shade = Image.new("RGBA", size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shade)
    sdraw.line([(cx - 30 * u, base - 96 * u), (cx - 30 * u, base - 66 * u)], fill=(255, 250, 232, 110), width=int(2.6 * u))
    sdraw.line([(cx - 34 * u, base - 16 * u), (cx - 34 * u, base - 8 * u)], fill=(255, 250, 232, 80), width=int(2 * u))
    shade = shade.filter(ImageFilter.GaussianBlur(1.2 * u))
    logo.alpha_composite(Image.composite(shade, Image.new("RGBA", size, (0, 0, 0, 0)), mask))

    glow_mask = mask.filter(ImageFilter.GaussianBlur(8 * u)).point(lambda v: int(v * 0.55))
    haze = Image.new("RGBA", size, (255, 196, 110, 255))
    haze.putalpha(glow_mask)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.alpha_composite(haze)
    out.alpha_composite(logo)
    return out


# --------------------------------------------------------------------------- #
# الأيقونات
# --------------------------------------------------------------------------- #
def save_icon(name, render, size=26):
    ICONS.mkdir(parents=True, exist_ok=True)
    layer = Image.new("RGBA", (size * ICK, size * ICK), (0, 0, 0, 0))
    render(ImageDraw.Draw(layer), size * ICK)
    layer.resize((size, size), Image.Resampling.LANCZOS).save(ICONS / f"{name}.png")


def make_icons():
    gold = GOLD + (255,)
    dark = (26, 19, 9, 255)

    def gear(draw, s):
        cx = cy = s / 2
        for index in range(8):
            angle = math.radians(index * 45)
            draw.line(
                [
                    (cx + math.cos(angle) * s * 0.23, cy + math.sin(angle) * s * 0.23),
                    (cx + math.cos(angle) * s * 0.35, cy + math.sin(angle) * s * 0.35),
                ],
                fill=gold,
                width=int(s * 0.11),
            )
        draw.ellipse(
            [cx - s * 0.25, cy - s * 0.25, cx + s * 0.25, cy + s * 0.25],
            outline=gold,
            width=int(s * 0.08),
        )
        draw.ellipse([cx - s * 0.09, cy - s * 0.09, cx + s * 0.09, cy + s * 0.09], fill=gold)

    save_icon("gear", gear)

    def hide(draw, s):
        draw.rounded_rectangle(
            [s * 0.10, s * 0.12, s * 0.90, s * 0.88],
            radius=s * 0.14,
            outline=gold,
            width=int(s * 0.055),
        )
        draw.line([(s * 0.50, s * 0.26), (s * 0.50, s * 0.54)], fill=gold, width=int(s * 0.06))
        draw.line(
            [(s * 0.37, s * 0.45), (s * 0.50, s * 0.58), (s * 0.63, s * 0.45)],
            fill=gold,
            width=int(s * 0.06),
            joint="curve",
        )
        draw.line([(s * 0.28, s * 0.70), (s * 0.72, s * 0.70)], fill=gold, width=int(s * 0.05))

    save_icon("hide", hide)

    def bell(draw, s):
        draw.pieslice([s * 0.22, s * 0.14, s * 0.78, s * 0.70], 180, 360, fill=gold)
        draw.polygon(
            [(s * 0.22, s * 0.42), (s * 0.78, s * 0.42), (s * 0.86, s * 0.70), (s * 0.14, s * 0.70)],
            fill=gold,
        )
        draw.ellipse([s * 0.42, s * 0.70, s * 0.58, s * 0.84], fill=gold)
        draw.line([(s * 0.5, s * 0.10), (s * 0.5, s * 0.18)], fill=gold, width=int(s * 0.06))

    save_icon("bell", bell)

    def calendar(draw, s):
        draw.rounded_rectangle(
            [s * 0.10, s * 0.16, s * 0.90, s * 0.90],
            radius=s * 0.10,
            outline=gold,
            width=int(s * 0.055),
        )
        draw.line([(s * 0.10, s * 0.36), (s * 0.90, s * 0.36)], fill=gold, width=int(s * 0.045))
        for x in (s * 0.32, s * 0.68):
            draw.line([(x, s * 0.08), (x, s * 0.24)], fill=gold, width=int(s * 0.05))
        for row in range(2):
            for col in range(3):
                cx = s * (0.30 + col * 0.20)
                cy = s * (0.51 + row * 0.17)
                draw.rounded_rectangle(
                    [cx - s * 0.045, cy - s * 0.045, cx + s * 0.045, cy + s * 0.045],
                    radius=s * 0.012,
                    fill=gold,
                )

    save_icon("calendar", calendar)

    def sun(draw, s, half=False, rays=True):
        cx = cy = s / 2
        r = s * 0.17
        if half:
            draw.pieslice([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=gold)
            draw.line([(cx - s * 0.40, cy), (cx + s * 0.40, cy)], fill=gold, width=int(s * 0.045))
        else:
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=gold)
        if rays:
            for index in range(8 if not half else 5):
                angle = math.radians(index * 45 + 22.5) if not half else math.radians(180 + index * 45)
                draw.line(
                    [
                        (cx + math.cos(angle) * r * 1.5, cy + math.sin(angle) * r * 1.5),
                        (cx + math.cos(angle) * r * 2.3, cy + math.sin(angle) * r * 2.3),
                    ],
                    fill=gold,
                    width=int(s * 0.05),
                )

    save_icon("sun", sun)

    def sunrise(draw, s):
        sun(draw, s, half=True, rays=True)

    save_icon("sunrise", sunrise)

    def sunset(draw, s):
        sun(draw, s, half=True, rays=False)
        draw.line([(s * 0.12, s * 0.72), (s * 0.88, s * 0.72)], fill=gold, width=int(s * 0.04))
        for index in range(4):
            angle = math.radians(200 + index * 45)
            draw.line(
                [
                    (s * 0.5 + math.cos(angle) * s * 0.24, s * 0.5 + math.sin(angle) * s * 0.24),
                    (s * 0.5 + math.cos(angle) * s * 0.38, s * 0.5 + math.sin(angle) * s * 0.38),
                ],
                fill=gold,
                width=int(s * 0.05),
            )

    save_icon("sunset", sunset)

    def moon(draw, s):
        crescent(draw, (s * 0.52, s * 0.5), s * 0.31, 0.60, gold)

    save_icon("moon", moon)

    def mosque_icon(draw, s):
        draw.rectangle([s * 0.20, s * 0.58, s * 0.80, s * 0.84], fill=gold)
        draw.ellipse([s * 0.32, s * 0.36, s * 0.68, s * 0.66], fill=gold)
        draw.rectangle([s * 0.43, s * 0.33, s * 0.57, s * 0.42], fill=gold)
        draw.rectangle([s * 0.44, s * 0.66, s * 0.56, s * 0.84], fill=dark)
        for mx in (s * 0.13, s * 0.87):
            draw.rectangle([mx - s * 0.025, s * 0.36, mx + s * 0.025, s * 0.84], fill=gold)
            draw.ellipse([mx - s * 0.045, s * 0.24, mx + s * 0.045, s * 0.37], fill=gold)
            draw.line([(mx, s * 0.16), (mx, s * 0.24)], fill=gold, width=int(s * 0.022))
        draw.line([(s * 0.5, s * 0.14), (s * 0.5, s * 0.24)], fill=gold, width=int(s * 0.022))
        draw.ellipse([s * 0.465, s * 0.13, s * 0.535, s * 0.20], fill=gold)

    save_icon("mosque", mosque_icon)

    def quran(draw, s):
        draw.polygon(
            [(s * 0.08, s * 0.26), (s * 0.48, s * 0.34), (s * 0.48, s * 0.84), (s * 0.08, s * 0.72)],
            fill=gold,
        )
        draw.polygon(
            [(s * 0.92, s * 0.26), (s * 0.52, s * 0.34), (s * 0.52, s * 0.84), (s * 0.92, s * 0.72)],
            fill=gold,
        )
        for y in (0.40, 0.52, 0.64):
            draw.line([(s * 0.14, s * y), (s * 0.43, s * (y + 0.07))], fill=dark, width=int(s * 0.02))
            draw.line([(s * 0.86, s * y), (s * 0.57, s * (y + 0.07))], fill=dark, width=int(s * 0.02))

    save_icon("quran", quran)

    def compass(draw, s):
        cx = cy = s / 2
        draw.ellipse([s * 0.08, s * 0.08, s * 0.92, s * 0.92], outline=gold, width=int(s * 0.05))
        draw.polygon([(cx, s * 0.14), (cx + s * 0.10, cy), (cx, cy), (cx - s * 0.10, cy)], fill=gold)
        draw.polygon([(cx, s * 0.86), (cx + s * 0.09, cy), (cx - s * 0.09, cy)], fill=(130, 94, 44, 255))
        draw.ellipse([cx - s * 0.045, cy - s * 0.045, cx + s * 0.045, cy + s * 0.045], fill=gold)

    save_icon("compass", compass)

    def pin(draw, s):
        cx = s / 2
        draw.ellipse([s * 0.26, s * 0.10, s * 0.74, s * 0.58], fill=gold)
        draw.polygon([(s * 0.30, s * 0.46), (s * 0.70, s * 0.46), (cx, s * 0.90)], fill=gold)
        draw.ellipse([s * 0.41, s * 0.24, s * 0.59, s * 0.42], fill=dark)

    save_icon("pin", pin)

    def heart(draw, s):
        draw.ellipse([s * 0.10, s * 0.16, s * 0.50, s * 0.60], fill=gold)
        draw.ellipse([s * 0.50, s * 0.16, s * 0.90, s * 0.60], fill=gold)
        draw.polygon([(s * 0.12, s * 0.44), (s * 0.88, s * 0.44), (s * 0.5, s * 0.90)], fill=gold)

    save_icon("heart", heart, size=18)

    def diamond(draw, s):
        draw.polygon(
            [(s * 0.5, s * 0.14), (s * 0.86, s * 0.5), (s * 0.5, s * 0.86), (s * 0.14, s * 0.5)],
            fill=gold,
        )

    save_icon("diamond", diamond, size=11)

    def pause(draw, s):
        draw.rounded_rectangle([s * 0.26, s * 0.16, s * 0.44, s * 0.84], radius=s * 0.05, fill=gold)
        draw.rounded_rectangle([s * 0.56, s * 0.16, s * 0.74, s * 0.84], radius=s * 0.05, fill=gold)

    save_icon("pause", pause, size=18)

    def play(draw, s):
        draw.polygon([(s * 0.28, s * 0.14), (s * 0.86, s * 0.5), (s * 0.28, s * 0.86)], fill=gold)

    save_icon("play", play, size=18)

    # ---------------- أيقونات نافذة الإعدادات ---------------- #
    def globe(draw, s):
        cx = cy = s / 2
        r = s * 0.38
        stroke = max(1, int(s * 0.045))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=gold, width=stroke)
        draw.ellipse(
            [cx - r * 0.45, cy - r, cx + r * 0.45, cy + r], outline=gold, width=stroke
        )
        draw.line([(cx - r, cy), (cx + r, cy)], fill=gold, width=stroke)
        for dy in (-0.52, 0.52):
            y = cy + r * dy
            half = r * (1 - dy * dy) ** 0.5
            draw.line([(cx - half, y), (cx + half, y)], fill=gold, width=stroke)

    save_icon("globe", globe, size=64)

    def bolt(draw, s):
        draw.polygon(
            [
                (s * 0.58, s * 0.06),
                (s * 0.22, s * 0.56),
                (s * 0.46, s * 0.56),
                (s * 0.40, s * 0.94),
                (s * 0.78, s * 0.42),
                (s * 0.52, s * 0.42),
            ],
            fill=gold,
        )

    save_icon("bolt", bolt, size=64)

    def sliders(draw, s):
        for y, knob in ((0.26, 0.66), (0.5, 0.34), (0.74, 0.58)):
            yy = s * y
            draw.line(
                [(s * 0.10, yy), (s * 0.90, yy)], fill=gold, width=max(1, int(s * 0.05))
            )
            kx = s * knob
            draw.ellipse(
                [kx - s * 0.085, yy - s * 0.085, kx + s * 0.085, yy + s * 0.085],
                fill=(18, 13, 6, 255),
                outline=gold,
                width=max(1, int(s * 0.045)),
            )

    save_icon("sliders", sliders, size=64)

    def music(draw, s):
        draw.ellipse([s * 0.10, s * 0.60, s * 0.36, s * 0.82], fill=gold)
        draw.ellipse([s * 0.54, s * 0.54, s * 0.80, s * 0.76], fill=gold)
        draw.line(
            [(s * 0.34, s * 0.70), (s * 0.34, s * 0.22)], fill=gold, width=max(1, int(s * 0.06))
        )
        draw.line(
            [(s * 0.78, s * 0.64), (s * 0.78, s * 0.16)], fill=gold, width=max(1, int(s * 0.06))
        )
        draw.line(
            [(s * 0.34, s * 0.22), (s * 0.78, s * 0.16)], fill=gold, width=max(1, int(s * 0.09))
        )

    save_icon("music", music, size=64)

    def clock(draw, s):
        cx = cy = s / 2
        r = s * 0.38
        stroke = max(1, int(s * 0.05))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=gold, width=stroke)
        draw.line([(cx, cy), (cx, cy - r * 0.56)], fill=gold, width=stroke)
        draw.line([(cx, cy), (cx + r * 0.44, cy + r * 0.26)], fill=gold, width=stroke)
        draw.ellipse([cx - s * 0.03, cy - s * 0.03, cx + s * 0.03, cy + s * 0.03], fill=gold)

    save_icon("clock", clock, size=64)

    def rocket(draw, s):
        draw.polygon(
            [
                (s * 0.50, s * 0.05),
                (s * 0.69, s * 0.36),
                (s * 0.62, s * 0.68),
                (s * 0.38, s * 0.68),
                (s * 0.31, s * 0.36),
            ],
            fill=gold,
        )
        draw.ellipse([s * 0.42, s * 0.26, s * 0.58, s * 0.43], fill=(18, 13, 6, 255))
        draw.polygon(
            [(s * 0.31, s * 0.44), (s * 0.18, s * 0.74), (s * 0.33, s * 0.66)], fill=gold
        )
        draw.polygon(
            [(s * 0.69, s * 0.44), (s * 0.82, s * 0.74), (s * 0.67, s * 0.66)], fill=gold
        )
        draw.polygon(
            [(s * 0.44, s * 0.70), (s * 0.50, s * 0.95), (s * 0.56, s * 0.70)],
            fill=(255, 172, 92, 255),
        )

    save_icon("rocket", rocket, size=64)

    def save(draw, s):
        stroke = max(1, int(s * 0.05))
        draw.rounded_rectangle(
            [s * 0.14, s * 0.12, s * 0.86, s * 0.88],
            radius=s * 0.07,
            outline=gold,
            width=stroke,
        )
        draw.rectangle([s * 0.33, s * 0.12, s * 0.67, s * 0.38], outline=gold, width=stroke)
        draw.rectangle([s * 0.45, s * 0.18, s * 0.55, s * 0.33], fill=gold)
        draw.rounded_rectangle(
            [s * 0.26, s * 0.56, s * 0.74, s * 0.88],
            radius=s * 0.05,
            outline=gold,
            width=stroke,
        )

    save_icon("save", save, size=64)

    def back(draw, s):
        stroke = max(1, int(s * 0.055))
        draw.arc([s * 0.20, s * 0.26, s * 0.82, s * 0.80], 140, 350, fill=gold, width=stroke)
        draw.polygon(
            [(s * 0.30, s * 0.30), (s * 0.13, s * 0.46), (s * 0.33, s * 0.56)], fill=gold
        )

    save_icon("back", back, size=64)

    def chevron(draw, s):
        draw.line(
            [(s * 0.24, s * 0.38), (s * 0.50, s * 0.64), (s * 0.76, s * 0.38)],
            fill=gold,
            width=max(2, int(s * 0.09)),
            joint="curve",
        )

    save_icon("chevron", chevron, size=64)

    def check(draw, s):
        draw.ellipse([0, 0, s, s], fill=(44, 158, 84, 255))
        draw.line(
            [(s * 0.27, s * 0.52), (s * 0.44, s * 0.69), (s * 0.75, s * 0.33)],
            fill=(252, 253, 250, 255),
            width=max(2, int(s * 0.10)),
            joint="curve",
        )

    save_icon("check", check, size=30)

    def info(draw, s):
        cx = cy = s / 2
        r = s * 0.38
        stroke = max(1, int(s * 0.05))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=gold, width=stroke)
        draw.ellipse([cx - s * 0.035, cy - s * 0.24, cx + s * 0.035, cy - s * 0.17], fill=gold)
        draw.line([(cx, cy - s * 0.06), (cx, cy + r * 0.56)], fill=gold, width=stroke)

    save_icon("info", info, size=64)

    # نسخ عالية الدقة لأيقونات الإعدادات
    for name, render in (
        ("gear", gear),
        ("mosque", mosque_icon),
        ("pin", pin),
        ("bell", bell),
        ("compass", compass),
        ("moon", moon),
        ("calendar", calendar),
        ("quran", quran),
    ):
        save_icon(name, render, size=64)


# --------------------------------------------------------------------------- #
# تجميع الواجهة
# --------------------------------------------------------------------------- #
def rounded_panel(size, radius, fill, outline=None, width=1):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        [0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=fill, outline=outline, width=width
    )
    return layer


def build_ui(scale=1.0):
    width = int(DESIGN_W * S * scale)
    height = int(DESIGN_H * S * scale)

    def px(value):
        return value * S * scale

    base = make_background(width, height).convert("RGBA")

    icons = {
        name: Image.open(ICONS / f"{name}.png").convert("RGBA")
        for name in (
            "calendar", "gear", "hide", "bell", "sun", "sunrise", "mosque", "moon", "sunset",
            "quran", "compass", "pin", "heart", "diamond", "pause", "play",
        )
    }

    def put_icon(name, cx, cy, size_px):
        icon = icons[name].resize((int(px(size_px)), int(px(size_px))), Image.Resampling.LANCZOS)
        base.alpha_composite(icon, (int(px(cx) - icon.width / 2), int(px(cy) - icon.height / 2)))

    # ---------------- البطاقة اليسرى ---------------- #
    card = (36, 209, 411, 748)
    base.alpha_composite(
        rounded_panel(
            (int(px(card[2] - card[0])), int(px(card[3] - card[1]))),
            px(22),
            (7, 14, 26, 236),
            (214, 172, 100, 100),
            max(1, int(px(1.0))),
        ),
        (int(px(card[0])), int(px(card[1]))),
    )

    put_icon("calendar", 60, 240, 25)
    line = Image.new("RGBA", (int(px(104)), int(px(2))), (0, 0, 0, 0))
    ldraw = ImageDraw.Draw(line)
    for x in range(line.width):
        ldraw.line([(x, 0), (x, line.height)], fill=(214, 172, 100, int(150 * (x / line.width) ** 0.7)))
    base.alpha_composite(line, (int(px(292)), int(px(239))))
    put_icon("diamond", 286, 240, 9)

    row_w, row_h, row_gap = 351, 56, 6
    for index in range(6):
        top = 276 + index * (row_h + row_gap)
        plate = gradient(
            (int(px(row_w)), int(px(row_h))),
            [(0.0, (25, 42, 66)), (0.55, (15, 27, 45)), (1.0, (9, 18, 32))],
        ).convert("RGBA")
        mask = Image.new("L", plate.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            [0, 0, plate.width - 1, plate.height - 1], radius=int(px(13)), fill=255
        )
        plate.putalpha(mask.point(lambda v: int(v * 0.90)))
        base.alpha_composite(plate, (int(px(48)), int(px(top))))
        border = Image.new("RGBA", plate.size, (0, 0, 0, 0))
        ImageDraw.Draw(border).rounded_rectangle(
            [0, 0, plate.width - 1, plate.height - 1],
            radius=int(px(13)),
            outline=(104, 132, 176, 64),
            width=max(1, int(px(0.8))),
        )
        base.alpha_composite(border, (int(px(48)), int(px(top))))

    reminder = (48, 648, 399, 736)
    base.alpha_composite(
        rounded_panel(
            (int(px(reminder[2] - reminder[0])), int(px(reminder[3] - reminder[1]))),
            px(16),
            (10, 18, 32, 242),
            (214, 172, 100, 110),
            max(1, int(px(1.0))),
        ),
        (int(px(reminder[0])), int(px(reminder[1]))),
    )
    put_icon("quran", 82, 692, 40)

    # ---------------- لوحة الصلاة ---------------- #
    hero = make_hero(int(px(725)), int(px(566)))
    base.alpha_composite(hero, (int(px(431)), int(px(182))))

    # ---------------- الشعار والأزرار ---------------- #
    base.alpha_composite(make_logo(int(px(150)), int(px(168))), (int(px(28)), int(px(34))))

    for box in ((880, 62, 1012, 104), (1022, 62, 1150, 104)):
        base.alpha_composite(
            rounded_panel(
                (int(px(box[2] - box[0])), int(px(box[3] - box[1]))),
                px(21),
                (9, 18, 32, 208),
                (214, 172, 100, 115),
                max(1, int(px(1.0))),
            ),
            (int(px(box[0])), int(px(box[1]))),
        )
    put_icon("gear", 896, 83, 19)
    put_icon("hide", 1036, 83, 19)
    put_icon("diamond", 1124, 83, 9)

    base.alpha_composite(
        rounded_panel(
            (int(px(42)), int(px(42))), px(21), (9, 18, 32, 208), (214, 172, 100, 115),
            max(1, int(px(1.0))),
        ),
        (int(px(826)), int(px(62))),
    )
    put_icon("bell", 847, 83, 17)

    # ---------------- الشريط السفلي ---------------- #
    put_icon("heart", 44, 782, 15)
    foot = Image.new("RGBA", (int(px(880)), int(px(2))), (0, 0, 0, 0))
    fdraw = ImageDraw.Draw(foot)
    for x in range(foot.width):
        fdraw.line([(x, 0), (x, foot.height)], fill=(214, 172, 100, int(110 * (1 - x / foot.width) ** 1.4)))
    base.alpha_composite(foot, (int(px(264)), int(px(781))))

    return base.convert("RGB")


def make_row_active():
    w, h = 351 * S, 56 * S
    plate = gradient(
        (w, h),
        [(0.0, (247, 216, 158)), (0.35, (233, 190, 118)), (0.72, (206, 158, 84)), (1.0, (176, 128, 62))],
    ).convert("RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=13 * S, fill=255)
    plate.putalpha(mask)
    border = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(border).rounded_rectangle(
        [0, 0, w - 1, h - 1], radius=13 * S, outline=(255, 232, 176, 255), width=max(1, int(1.0 * S))
    )
    plate.alpha_composite(border)
    inner = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(inner).rounded_rectangle(
        [2 * S, 2 * S, w - 1 - 2 * S, h - 1 - 2 * S],
        radius=11 * S,
        outline=(255, 246, 214, 120),
        width=max(1, int(0.6 * S)),
    )
    plate.alpha_composite(inner)
    return plate.resize((351, 56), Image.Resampling.LANCZOS)


# --------------------------------------------------------------------------- #
# نافذة الإعدادات
# --------------------------------------------------------------------------- #
SET_W, SET_H = 1120, 1040


def _rect(base, box, radius, fill=None, outline=None, width=1.0):
    w = max(1, int((box[2] - box[0]) * S))
    h = max(1, int((box[3] - box[1]) * S))
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(
        [0, 0, w - 1, h - 1],
        radius=radius * S,
        fill=fill,
        outline=outline,
        width=max(1, int(width * S)),
    )
    base.alpha_composite(layer, (int(box[0] * S), int(box[1] * S)))


def _icon_at(base, name, cx, cy, size):
    icon = Image.open(ICONS / f"{name}.png").convert("RGBA")
    icon = icon.resize((int(size * S), int(size * S)), Image.Resampling.LANCZOS)
    base.alpha_composite(icon, (int(cx * S - icon.width / 2), int(cy * S - icon.height / 2)))


def make_settings_background(width=SET_W * S, height=SET_H * S):
    size = (width, height)
    base = gradient(
        size,
        [
            (0.00, (2, 4, 8)),
            (0.10, (3, 6, 11)),
            (0.22, (5, 8, 14)),
            (0.40, (6, 10, 17)),
            (0.62, (7, 10, 15)),
            (0.80, (12, 12, 14)),
            (0.94, (9, 9, 11)),
            (1.00, (5, 6, 8)),
        ],
    ).convert("RGBA")

    rng = random.Random(23)
    for _ in range(14):
        cx = rng.uniform(0, width)
        cy = rng.uniform(height * 0.01, height * 0.30)
        cw = rng.uniform(180, 520) * S
        ch = rng.uniform(20, 54) * S
        base.alpha_composite(
            soft_blob(size, [cx - cw / 2, cy, cx + cw / 2, cy + ch], (46, 74, 116), 30 * S)
        )

    stars = Image.new("RGBA", size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(stars)
    rng = random.Random(11)
    for _ in range(520):
        sx = rng.uniform(0, width)
        sy = rng.uniform(0, height * 0.40)
        r = rng.uniform(0.6, 1.9) * S
        sdraw.ellipse([sx, sy, sx + r, sy + r], fill=(255, 246, 222, rng.randint(24, 150)))
    base.alpha_composite(stars)

    moon_center = (width * 0.585, height * 0.080)
    radius = width * 0.019
    base.alpha_composite(glow(size, moon_center, radius * 7.0, (255, 212, 148), 0.45))
    moon = Image.new("RGBA", size, (0, 0, 0, 0))
    crescent(ImageDraw.Draw(moon), moon_center, radius, 0.56, (250, 231, 182, 255))
    base.alpha_composite(moon)

    base.alpha_composite(
        glow(size, (width * 0.80, height * 0.20), width * 0.30, (255, 168, 94), 0.30)
    )

    scene = Image.new("RGBA", size, (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(scene)
    base_y = height * 0.292
    city(sdraw, width, base_y, 0.42 * S, (5, 8, 13, 255), (255, 184, 104, 140), density=34)
    mosque(sdraw, width * 0.815 + 3 * S, base_y - 3 * S, 1.0 * S, (255, 176, 104, 70))
    mosque(sdraw, width * 0.815, base_y, 1.0 * S, (4, 6, 11, 255), (255, 190, 110, 220))
    mosque(sdraw, width * 0.655, base_y + 5 * S, 0.40 * S, (4, 6, 11, 255), (255, 184, 104, 110))
    palm(sdraw, width * 0.585, base_y + 8 * S, 150 * 1.0 * S, 0.66 * S, (4, 6, 11, 255))
    palm(sdraw, width * 0.982, base_y + 5 * S, 130 * 1.0 * S, 0.58 * S, (4, 6, 11, 255))
    base.alpha_composite(scene)

    veil = Image.new("RGBA", size, (3, 6, 11, 255))
    mask = vertical_alpha(
        (1, height),
        [(0.00, (95, 95, 95)), (0.16, (80, 80, 80)), (0.32, (50, 50, 50)), (0.55, (24, 24, 24)), (1.00, (8, 8, 8))],
    ).resize((width, height))
    veil.putalpha(mask)
    base.alpha_composite(veil)

    vignette = Image.new("L", size, 0)
    ImageDraw.Draw(vignette).ellipse(
        [-width * 0.10, -height * 0.20, width * 1.10, height * 1.20], fill=255
    )
    vignette = vignette.filter(ImageFilter.GaussianBlur(width * 0.06))
    dark = Image.new("RGBA", size, (0, 0, 0, 255))
    dark.putalpha(vignette.point(lambda v: int((255 - v) * 0.65)))
    base.alpha_composite(dark)
    return base.convert("RGBA")


def make_settings_panel_scene(width=1072 * S, height=606 * S):
    size = (width, height)
    scene = Image.new("RGBA", size, (0, 0, 0, 0))
    scene.alpha_composite(
        glow(size, (width * 0.80, height * 0.80), width * 0.34, (255, 152, 68), 0.70, power=1.4)
    )
    draw = ImageDraw.Draw(scene)
    base_y = height * 0.940
    unit = 1.0 * S
    city(draw, width, base_y - 2 * S, 0.36 * S, (4, 7, 12, 235), (255, 190, 110, 130), density=26, seed=12)
    mosque(draw, width * 0.795 + 3 * S, base_y - 3 * S, unit, (255, 178, 106, 105))
    mosque(draw, width * 0.795, base_y, unit, (3, 5, 10, 255), (255, 196, 118, 245))
    palm(draw, width * 0.630, base_y + 2 * S, 140 * unit, unit * 0.66, (3, 5, 10, 255))
    palm(draw, width * 0.690, base_y + 6 * S, 100 * unit, unit * 0.52, (3, 5, 10, 255))
    palm(draw, width * 0.960, base_y + 3 * S, 122 * unit, unit * 0.58, (3, 5, 10, 255))

    # ظل سفلي يوحي بالماء
    water = Image.new("RGBA", size, (3, 6, 12, 255))
    mask = vertical_alpha(
        (1, height),
        [(0.0, (0, 0, 0)), (0.90, (40, 40, 40)), (1.0, (170, 170, 170))],
    ).resize((width, height))
    water.putalpha(mask)
    scene.alpha_composite(water)

    # تعتيم الجهة اليسرى حيث النصوص
    left = Image.new("RGBA", size, (6, 10, 18, 255))
    left_mask = gradient(
        (width, 1),
        [(0.0, (240, 240, 240)), (0.55, (170, 170, 170)), (0.72, (40, 40, 40)), (1.0, (0, 0, 0))],
    ).convert("L")
    left.putalpha(left_mask.resize(size))
    scene.alpha_composite(left)
    return scene


def make_settings_chrome(scale=1.0):
    width = int(SET_W * S * scale)
    height = int(SET_H * S * scale)
    base = make_settings_background(width, height).convert("RGBA")

    # ---------------- اللوحة ---------------- #
    panel = (24, 306, 1096, 912)
    _rect(base, panel, 26, (7, 12, 21, 236), (214, 172, 100, 160), 1.8)
    _rect(base, (30, 312, 1090, 906), 22, None, (214, 172, 100, 45), 1.0)

    scene = make_settings_panel_scene(
        int((panel[2] - panel[0]) * S), int((panel[3] - panel[1]) * S)
    )
    mask = Image.new("L", scene.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, scene.width - 1, scene.height - 1], radius=26 * S, fill=255
    )
    scene.putalpha(mask)
    base.alpha_composite(scene, (int(panel[0] * S), int(panel[1] * S)))

    # ---------------- شريط التبويبات ---------------- #
    _rect(base, (40, 238, 1080, 316), 39, (8, 13, 22, 252), (214, 172, 100, 115), 1.6)
    _rect(base, (44, 242, 1076, 312), 35, None, (214, 172, 100, 38), 1.0)
    for index in range(1, 5):
        x = 40 + index * 208
        line = Image.new("RGBA", (int(1.4 * S), int(44 * S)), (0, 0, 0, 0))
        ImageDraw.Draw(line).line(
            [(0, 0), (0, line.height)], fill=(214, 172, 100, 46), width=max(1, int(1.1 * S))
        )
        base.alpha_composite(line, (int(x * S), int((254) * S)))

    # ---------------- الشريط العلوي ---------------- #
    _rect(base, (0, 0, 1120, 58), 0, (4, 7, 12, 238))
    line = Image.new("RGBA", (int(1120 * S), int(1.2 * S)), (0, 0, 0, 0))
    ImageDraw.Draw(line).line(
        [(0, 0), (line.width, 0)], fill=(214, 172, 100, 90), width=max(1, int(1.0 * S))
    )
    base.alpha_composite(line, (0, int(58 * S)))
    _rect(base, (22, 15, 52, 45), 15, (8, 13, 22, 255), (214, 172, 100, 170), 1.2)
    _icon_at(base, "mosque", 37, 30, 19)

    # ---------------- الترويسة ---------------- #
    _rect(base, (44, 86, 164, 206), 30, (9, 15, 26, 255), (214, 172, 100, 205), 1.8)
    _rect(base, (50, 92, 158, 200), 25, None, (214, 172, 100, 55), 1.0)
    _icon_at(base, "gear", 104, 146, 62)
    divider = Image.new("RGBA", (int(1.4 * S), int(92 * S)), (0, 0, 0, 0))
    ImageDraw.Draw(divider).line(
        [(0, 0), (0, divider.height)], fill=(214, 172, 100, 110), width=max(1, int(1.2 * S))
    )
    base.alpha_composite(divider, (int(188 * S), int(100 * S)))

    # ---------------- الأزرار ---------------- #
    _rect(base, (44, 946, 236, 1012), 24, (8, 13, 22, 246), (214, 172, 100, 150), 1.6)

    bw, bh = int(268 * S), int(66 * S)
    button = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    bmask = Image.new("L", (bw, bh), 0)
    ImageDraw.Draw(bmask).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=24 * S, fill=255)
    paint = gradient(
        (bw, bh),
        [(0.00, (250, 222, 164)), (0.42, (231, 188, 116)), (0.78, (208, 160, 88)), (1.00, (188, 140, 68))],
    )
    button.paste(paint, (0, 0), bmask)
    bdraw = ImageDraw.Draw(button)
    bdraw.rounded_rectangle(
        [1 * S, 1 * S, bw - 1 * S, bh - 1 * S],
        radius=24 * S,
        outline=(255, 238, 196, 210),
        width=max(1, int(1.3 * S)),
    )
    bdraw.rounded_rectangle(
        [5 * S, 5 * S, bw - 5 * S, bh - 5 * S],
        radius=20 * S,
        outline=(255, 250, 226, 80),
        width=max(1, int(0.7 * S)),
    )
    base.alpha_composite(button, (int(808 * S), int(946 * S)))

    # ---------------- زخرفة سفلية ---------------- #
    deco = Image.new("RGBA", (width, int(34 * S)), (0, 0, 0, 0))
    ddraw = ImageDraw.Draw(deco)
    for row, offset in ((0, 0), (1, 26)):
        for x in range(-60, SET_W + 60, 52):
            left = (x + offset) * S
            top = (1004 + row * 14) * S
            ddraw.arc(
                [left, top, left + 52 * S, top + 30 * S],
                0,
                180,
                fill=(214, 172, 100, 40),
                width=max(1, int(0.8 * S)),
            )
    base.alpha_composite(deco, (0, int(1000 * S)))

    # ---------------- إطار النافذة ---------------- #
    _rect(base, (1.5, 1.5, 1118.5, 1038.5), 20, None, (214, 172, 100, 150), 1.4)
    _rect(base, (5, 5, 1115, 1035), 17, None, (214, 172, 100, 55), 0.8)

    return base.convert("RGB")


def make_tab_active():
    w, h = int(208 * S), int(90 * S)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [2 * S, 2 * S, w - 2 * S - 1, h - 2 * S - 1],
        radius=28 * S,
        fill=(26, 18, 8, 240),
        outline=(238, 198, 128, 255),
        width=max(1, int(1.8 * S)),
    )
    draw.rounded_rectangle(
        [6 * S, 6 * S, w - 6 * S - 1, h - 6 * S - 1],
        radius=24 * S,
        outline=(255, 228, 172, 85),
        width=max(1, int(0.8 * S)),
    )
    draw.arc(
        [10 * S, 4 * S, w - 10 * S, 34 * S],
        200,
        340,
        fill=(255, 236, 190, 90),
        width=max(1, int(0.9 * S)),
    )
    return img.resize((208, 90), Image.Resampling.LANCZOS)


def make_tile():
    size = int(64 * S)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [1 * S, 1 * S, size - 1 * S - 1, size - 1 * S - 1],
        radius=18 * S,
        fill=(10, 16, 28, 255),
        outline=(214, 172, 100, 175),
        width=max(1, int(1.4 * S)),
    )
    draw.rounded_rectangle(
        [5 * S, 5 * S, size - 5 * S - 1, size - 5 * S - 1],
        radius=14 * S,
        outline=(214, 172, 100, 45),
        width=max(1, int(0.7 * S)),
    )
    return img.resize((64, 64), Image.Resampling.LANCZOS)


def make_toggle(on: bool):
    w, h = int(74 * S), int(38 * S)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=h / 2, fill=255)
    if on:
        paint = gradient(
            (w, h),
            [(0.0, (250, 224, 170)), (0.5, (231, 188, 116)), (1.0, (198, 150, 74))],
        )
        img.paste(paint, (0, 0), mask)
        outline = (255, 240, 200, 170)
    else:
        img.paste(Image.new("RGB", (w, h), (33, 39, 49)), (0, 0), mask)
        outline = (92, 104, 120, 150)
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [1 * S, 1 * S, w - 1 * S - 1, h - 1 * S - 1],
        radius=h / 2,
        outline=outline,
        width=max(1, int(1.2 * S)),
    )
    radius = 13 * S
    cx = (h / 2) if not on else (w - h / 2)
    cy = h / 2
    draw.ellipse(
        [cx - radius, cy - radius, cx + radius, cy + radius], fill=(241, 244, 249, 255)
    )
    draw.ellipse(
        [cx - radius, cy - radius, cx + radius, cy + radius],
        outline=(255, 255, 255, 210),
        width=max(1, int(0.8 * S)),
    )
    return img.resize((74, 38), Image.Resampling.LANCZOS)


def make_field():
    w, h = int(236 * S), int(72 * S)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [1 * S, 1 * S, w - 1 * S - 1, h - 1 * S - 1],
        radius=18 * S,
        fill=(9, 14, 24, 236),
        outline=(214, 172, 100, 130),
        width=max(1, int(1.4 * S)),
    )
    draw.rounded_rectangle(
        [5 * S, 5 * S, w - 5 * S - 1, h - 5 * S - 1],
        radius=14 * S,
        outline=(214, 172, 100, 35),
        width=max(1, int(0.7 * S)),
    )
    return img.resize((236, 72), Image.Resampling.LANCZOS)


def main() -> None:
    ART.mkdir(parents=True, exist_ok=True)
    make_icons()
    make_background().save(ART / "bg.png", optimize=True)
    make_hero().save(ART / "hero.png", optimize=True)
    make_logo().save(ART / "logo.png", optimize=True)
    make_row_active().save(ART / "row_active.png", optimize=True)
    ui = build_ui()
    ui.save(ART / "ui.png", optimize=True)
    ui.resize((DESIGN_W, DESIGN_H), Image.Resampling.LANCZOS).save(ART / "ui_1x.png", optimize=True)
    print(ART / "ui.png", ui.size)

    chrome = make_settings_chrome()
    chrome.save(ART / "settings.png", optimize=True)
    chrome.resize((SET_W, SET_H), Image.Resampling.LANCZOS).save(
        ART / "settings_1x.png", optimize=True
    )
    make_tab_active().save(ART / "tab_active.png", optimize=True)
    make_tile().save(ART / "tile.png", optimize=True)
    make_toggle(True).save(ART / "toggle_on.png", optimize=True)
    make_toggle(False).save(ART / "toggle_off.png", optimize=True)
    make_field().save(ART / "field.png", optimize=True)
    print(ART / "settings_1x.png", chrome.size)


if __name__ == "__main__":
    main()


