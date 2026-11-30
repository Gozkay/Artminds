"""Procedural "painting" generator for the demo catalogue.

The sample artworks are algorithmically generated stylised paintings (not copies of real works),
so the project ships with copyright-free images. Replace them with real artwork through the admin.
"""
import io
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def _rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def _mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def _clip(v):
    return max(0, min(255, int(v)))


def _vgrad(w, h, top, bottom, gamma=1.0):
    t = np.linspace(0, 1, h)[:, None, None] ** gamma
    arr = np.array(top, float)[None, None, :] * (1 - t) + np.array(bottom, float)[None, None, :] * t
    return Image.fromarray(np.repeat(arr, w, axis=1).astype("uint8"))


def _glow(img, cx, cy, radius, color, strength):
    w, h = img.size
    y, x = np.ogrid[:h, :w]
    a = (np.exp(-(((x - cx) ** 2 + (y - cy) ** 2) / (radius ** 2)) * 2.0) * strength)[..., None]
    arr = np.asarray(img).astype(float)
    return Image.fromarray((arr * (1 - a) + np.array(color, float) * a).clip(0, 255).astype("uint8"))


def _ridge(w, base_y, amp, rng, freq):
    xs = np.arange(w + 1)
    ph = rng.uniform(0, 6.28, 3)
    return base_y - amp * (0.55 * np.sin(xs / w * freq * 2 * math.pi + ph[0]) +
                           0.30 * np.sin(xs / w * freq * 5.3 + ph[1]) + 0.15 * np.sin(xs / w * freq * 11 + ph[2]))


def _fill_ridge(draw, w, h, ys, color):
    draw.polygon([(x, float(ys[x])) for x in range(w + 1)] + [(w, h), (0, h)], fill=color)


def _petal(d, cx, cy, length, width, angle, color):
    pts = []
    for t in np.linspace(0, 2 * math.pi, 24):
        ex, ey = length * math.cos(t), width * math.sin(t)
        pts.append((cx + ex * math.cos(angle) - ey * math.sin(angle), cy + ex * math.sin(angle) + ey * math.cos(angle)))
    d.polygon(pts, fill=color)


def landscape(rng, w, h, pal):
    sky_top, sky_hor, far, mid, near, sun = map(_rgb, pal)
    img = _vgrad(w, h, sky_top, sky_hor, 0.9)
    sx, sy = rng.uniform(0.25, 0.75) * w, rng.uniform(0.28, 0.42) * h
    img = _glow(img, sx, sy, w * 0.35, sun, 0.55)
    d = ImageDraw.Draw(img)
    d.ellipse([sx - w * 0.04, sy - w * 0.04, sx + w * 0.04, sy + w * 0.04], fill=sun)
    for base, amp, col, fr in [(0.58, 0.16, far, 2.2), (0.68, 0.12, mid, 3.1), (0.78, 0.07, near, 4.0)]:
        _fill_ridge(d, w, h, _ridge(w, base * h, amp * h, rng, fr), col)
    d.rectangle([0, 0.86 * h, w, h], fill=near)
    return _glow(img, sx, 0.92 * h, w * 0.18, sun, 0.3)


def flowers(rng, w, h, pal):
    bg, petal, petal2, center, leaf, bg2 = map(_rgb, pal)
    img = _vgrad(w, h, bg, bg2)
    d = ImageDraw.Draw(img)
    pts = [(rng.uniform(0.18, 0.82) * w, rng.uniform(0.2, 0.6) * h, rng.uniform(0.11, 0.19) * w)
           for _ in range(int(rng.integers(5, 8)))]
    for x, y, r in sorted(pts, key=lambda p: p[1]):
        sx = x + rng.uniform(-0.06, 0.06) * w
        d.line([(x, y), ((x + sx) / 2 + rng.uniform(-20, 20), (y + h) / 2), (sx, h)], fill=leaf, width=int(max(6, r * 0.12)))
        ly = y + (h - y) * rng.uniform(0.35, 0.7)
        d.ellipse([x - r * 0.75, ly - r * 0.22, x + r * 0.05, ly + r * 0.22], fill=leaf)
    for x, y, r in pts:
        n = int(rng.integers(11, 17))
        for i in range(n):
            a = 2 * math.pi * i / n
            _petal(d, x + math.cos(a) * r * 0.62, y + math.sin(a) * r * 0.62, r * 0.42, r * 0.2, a,
                   petal if i % 2 == 0 else petal2)
        d.ellipse([x - r * 0.34, y - r * 0.34, x + r * 0.34, y + r * 0.34], fill=center)
        dot = _mix(center, (255, 255, 255), 0.25)
        for _ in range(26):
            ang, rad = rng.uniform(0, 6.28), rng.uniform(0, r * 0.3)
            px, py = x + math.cos(ang) * rad, y + math.sin(ang) * rad
            d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=dot)
    return img


def forest(rng, w, h, pal):
    far_bg, mist, trunk_far, trunk_near, foliage, light = map(_rgb, pal)
    img = _vgrad(w, h, far_bg, mist, 1.2)
    img = _glow(img, rng.uniform(0.3, 0.7) * w, 0.2 * h, w * 0.5, light, 0.55)
    d = ImageDraw.Draw(img)
    for layer, (count, wid, col, top) in enumerate([(9, 0.025, trunk_far, 0.1), (6, 0.05, trunk_near, 0.0)]):
        for _ in range(count):
            x, tw, lean = rng.uniform(0, 1) * w, wid * w * rng.uniform(0.7, 1.4), rng.uniform(-0.03, 0.03) * w
            d.polygon([(x, h), (x + tw, h), (x + tw * 0.6 + lean, top * h), (x + lean, top * h)], fill=col)
        if layer == 0:
            img = Image.blend(img, _vgrad(w, h, mist, mist), 0.35)
            d = ImageDraw.Draw(img)
    glint = _mix(foliage, light, 0.35)
    for _ in range(70):
        x, y, r = rng.uniform(-0.1, 1.1) * w, rng.uniform(-0.05, 0.35) * h, rng.uniform(0.05, 0.14) * w
        d.ellipse([x - r, y - r, x + r, y + r], fill=foliage if rng.random() > 0.3 else glint)
    _fill_ridge(d, w, h, _ridge(w, 0.88 * h, 0.03 * h, rng, 3), foliage)
    return img


def abstract(rng, w, h, pal):
    bg, c1, c2, c3, c4, hi = map(_rgb, pal)
    base = _vgrad(w, h, bg, _mix(bg, c1, 0.35)).convert("RGBA")
    cols = [c1, c2, c3, c4]
    for _ in range(int(rng.integers(16, 24))):
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        col = cols[int(rng.integers(0, 4))] + (int(rng.integers(120, 230)),)
        cx, cy, s, kind = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0.08, 0.35) * w, int(rng.integers(0, 3))
        if kind == 0:
            d.ellipse([cx - s, cy - s * rng.uniform(0.5, 1.2), cx + s, cy + s * rng.uniform(0.5, 1.2)], fill=col)
        elif kind == 1:
            a = rng.uniform(0, 3.14)
            d.polygon([(cx + math.cos(a + k * math.pi / 2) * s, cy + math.sin(a + k * math.pi / 2) * s * 0.6) for k in range(4)], fill=col)
        else:
            d.polygon([(cx, cy - s), (cx + s, cy + s * 0.8), (cx - s, cy + s * 0.8)], fill=col)
        base = Image.alpha_composite(base, layer.filter(ImageFilter.GaussianBlur(int(rng.integers(1, 6)))))
    d = ImageDraw.Draw(base, "RGBA")
    for _ in range(4):
        y0, amp, ph = rng.uniform(0.1, 0.9) * h, rng.uniform(20, 80), rng.uniform(0, 6)
        d.line([(x, y0 + math.sin(x / w * 6 + ph) * amp) for x in range(0, w, 8)], fill=hi + (150,), width=int(rng.integers(3, 7)))
    return base.convert("RGB")


def portrait(rng, w, h, pal):
    bg, skin, hair, garment, accent, hi = map(_rgb, pal)
    img = _glow(_vgrad(w, h, bg, _mix(bg, hi, 0.25)), w * 0.3, h * 0.3, w * 0.6, hi, 0.35)
    d = ImageDraw.Draw(img)
    cx = w * 0.5 + rng.uniform(-0.04, 0.04) * w
    d.polygon([(cx - .42 * w, h), (cx - .34 * w, .74 * h), (cx - .12 * w, .66 * h), (cx + .12 * w, .66 * h), (cx + .34 * w, .74 * h), (cx + .42 * w, h)], fill=garment)
    d.rectangle([cx - .06 * w, .52 * h, cx + .06 * w, .70 * h], fill=_mix(skin, (0, 0, 0), 0.12))
    d.ellipse([cx - .20 * w, .18 * h, cx + .20 * w, .49 * h], fill=hair)
    d.ellipse([cx - .15 * w, .24 * h, cx + .15 * w, .56 * h], fill=skin)
    d.pieslice([cx - .17 * w, .20 * h, cx + .17 * w, .46 * h], 180, 360, fill=hair)
    for sgn in (-1, 1):
        ex, ey, r = cx + sgn * .06 * w, .40 * h, w * 0.012
        d.ellipse([ex - r * 1.6, ey - r, ex + r * 1.6, ey + r], fill=(40, 28, 24))
    d.line([(cx, .41 * h), (cx - .012 * w, .46 * h), (cx + .012 * w, .46 * h)], fill=_mix(skin, (0, 0, 0), 0.3), width=3)
    d.ellipse([cx - .04 * w, .495 * h, cx + .04 * w, .515 * h], fill=accent)
    d.polygon([(cx - .1 * w, .68 * h), (cx, .78 * h), (cx + .1 * w, .68 * h), (cx, .70 * h)], fill=accent)
    return img


def icon(rng, w, h, pal):
    bg, arch, robe, mantle, gold, light = map(_rgb, pal)
    img = _vgrad(w, h, bg, _mix(bg, arch, 0.4))
    d = ImageDraw.Draw(img)
    aw = 0.74 * w
    x0 = (w - aw) / 2
    d.rectangle([x0, .34 * h, x0 + aw, .97 * h], fill=arch)
    d.pieslice([x0, .34 * h - aw / 2, x0 + aw, .34 * h + aw / 2], 180, 360, fill=arch)
    img = _glow(img, w / 2, .3 * h, w * .38, light, 0.7)
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for i in range(14):
        a = i * 2 * math.pi / 14
        od.polygon([(w / 2, .3 * h), (w / 2 + math.cos(a) * w, .3 * h + math.sin(a) * w),
                    (w / 2 + math.cos(a + .07) * w, .3 * h + math.sin(a + .07) * w)], fill=light + (38,))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    d = ImageDraw.Draw(img)
    for cx in (.1 * w, .9 * w):
        d.rectangle([cx - .03 * w, .2 * h, cx + .03 * w, h], fill=_mix(bg, gold, 0.25))
    d.polygon([(.2 * w, h), (.3 * w, .58 * h), (.45 * w, .46 * h), (.55 * w, .46 * h), (.7 * w, .58 * h), (.8 * w, h)], fill=robe)
    d.polygon([(.42 * w, h), (.45 * w, .5 * h), (.55 * w, .5 * h), (.58 * w, h)], fill=mantle)
    hx, hy, hr = w / 2, .3 * h, .17 * w
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=gold)
    d.ellipse([hx - hr * .82, hy - hr * .82, hx + hr * .82, hy + hr * .82], fill=_mix(arch, light, 0.45))
    d.ellipse([hx - .075 * w, hy - .095 * w, hx + .075 * w, hy + .095 * w], fill=(232, 201, 160))
    d.rectangle([hx - .03 * w, hy + .08 * w, hx + .03 * w, .47 * h], fill=(214, 180, 140))
    return img


GENERATORS = {"landscape": landscape, "flower": flowers, "nature": forest, "abstract": abstract,
              "figurative": portrait, "religious": icon}


def painterly(img, rng, density=1.0):
    w, h = img.size
    px = img.filter(ImageFilter.GaussianBlur(4)).load()
    d = ImageDraw.Draw(img)
    n = int(w * h / 55 * density)
    xs, ys, angs = rng.integers(0, w, n), rng.integers(0, h, n), rng.uniform(-0.7, 0.7, n)
    for i in range(n):
        x, y = int(xs[i]), int(ys[i])
        r, g, b = px[x, y]
        j = int(rng.integers(-14, 15))
        length, a = float(rng.integers(6, 20)), float(angs[i])
        dx, dy = math.cos(a) * length, math.sin(a) * length
        d.line([(x - dx, y - dy), (x + dx, y + dy)], fill=(_clip(r + j), _clip(g + j), _clip(b + j)), width=int(rng.integers(3, 7)))
    arr = np.asarray(img).astype(float) + rng.normal(0, 5, (h, w, 3))
    yy, xx = np.mgrid[0:h, 0:w]
    arr += (np.sin(xx * 1.7) * np.sin(yy * 1.7) * 3)[..., None]
    return Image.fromarray(arr.clip(0, 255).astype("uint8"))


def generate(category_slug, palette, seed):
    rng = np.random.default_rng(seed)
    size = (1000, 700) if category_slug == "landscape" else (800, 1000)
    return painterly(GENERATORS[category_slug](rng, size[0], size[1], palette), rng)


def swirl_night(w=1600, h=700, seed=11):
    """Swirling night-sky hero image for the home page."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = x / w, y / h
    f = np.sin(nx * 9 + np.sin(ny * 7) * 2.2) + np.sin(ny * 11 + np.cos(nx * 5) * 2.5) + np.sin((nx + ny) * 14) * 0.6
    for cx, cy in [(0.3, 0.38), (0.72, 0.5), (0.52, 0.2)]:
        dx, dy = nx - cx, (ny - cy) * h / w
        dist, ang = np.sqrt(dx * dx + dy * dy), np.arctan2(dy, dx)
        f += 2.4 * np.sin(ang * 2 + dist * 38) * np.exp(-dist * 5)
    t = ((f - f.min()) / (f.max() - f.min())) ** 1.3
    stops = np.array([_rgb(c) for c in ("#06122e", "#12306b", "#2b5fb5", "#6fa3e0", "#f2c14e")], float)
    pos = np.linspace(0, 1, len(stops))
    arr = np.stack([np.interp(t, pos, stops[:, c]) for c in range(3)], axis=-1)
    for _ in range(9):
        sx, sy, r = rng.uniform(0.05, 0.95) * w, rng.uniform(0.05, 0.6) * h, rng.uniform(18, 46)
        g = np.exp(-(((x - sx) ** 2 + (y - sy) ** 2) / (r ** 2))) [..., None]
        arr = arr * (1 - g * 0.9) + np.array(_rgb("#ffe08a"), float) * g * 0.9
    return painterly(Image.fromarray(arr.clip(0, 255).astype("uint8")), rng, 0.8)


def to_jpeg_bytes(img, quality=84):
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=quality, optimize=True)
    return buf.getvalue()
