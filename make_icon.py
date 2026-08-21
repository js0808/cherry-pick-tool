"""Generate the CherryPickTool app icon (a cherry, for cherry-pick).

Run with the project venv:
    .venv/Scripts/python.exe make_icon.py

Outputs:
    icon.ico          - multi-size Windows icon (16..256)
    icon_preview.png  - 256x256 preview

Tweak the palette / positions below and re-run to iterate.
"""
import math
import os
from PIL import Image, ImageDraw, ImageFilter

MASTER = 1024  # supersampled master, downscaled for crisp edges


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return tuple(int(round(lerp(c1[i], c2[i], t))) for i in range(len(c1)))


def vertical_gradient(size, top, bottom):
    w, h = size
    grad = Image.new("RGB", (1, h))
    px = grad.load()
    for y in range(h):
        t = y / max(1, h - 1)
        px[0, y] = lerp_color(top, bottom, t)
    return grad.resize((w, h), Image.BICUBIC)


def rounded_mask(size, radius):
    mask = Image.new("L", size, 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius=radius, fill=255)
    return mask


def draw_cherry(size, cx, cy, r, light, dark):
    """One cherry as an RGBA layer: radial gradient lit from upper-left."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    lx, ly = cx - r * 0.32, cy - r * 0.32  # light source offset
    far = math.hypot(cx + r - lx, cy + r - ly)
    steps = 64
    for i in range(steps, -1, -1):
        t = i / steps  # 1 at far edge (dark), 0 at light point (bright)
        rad = far * t
        col = lerp_color(light, dark, t ** 0.8) + (255,)
        d.ellipse([lx - rad, ly - rad, lx + rad, ly + rad], fill=col)
    # clip to cherry silhouette
    mask = Image.new("L", size, 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    out.paste(layer, (0, 0), mask)
    return out


def add_specular(base, cx, cy, r):
    hl = Image.new("RGBA", base.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(hl)
    hx, hy = cx - r * 0.42, cy - r * 0.42
    rx, ry = r * 0.30, r * 0.18
    hd.ellipse([hx - rx, hy - ry, hx + rx, hy + ry], fill=(255, 255, 255, 170))
    hl = hl.filter(ImageFilter.GaussianBlur(r * 0.10))
    base.alpha_composite(hl)


def quad_curve(p0, p1, control, n=32):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * control[0] + t * t * p1[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * control[1] + t * t * p1[1]
        pts.append((x, y))
    return pts


def draw_stems(base, tops, join, color, width):
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for top in tops:
        mx, my = (top[0] + join[0]) / 2, (top[1] + join[1]) / 2
        control = (mx + 18, my - 40)  # arch outward
        pts = quad_curve(top, join, control)
        d.line(pts, fill=color, width=width, joint="curve")
    # round the endpoints
    for top in tops:
        d.ellipse([top[0] - width / 2, top[1] - width / 2,
                   top[0] + width / 2, top[1] + width / 2], fill=color)
    d.ellipse([join[0] - width / 2, join[1] - width / 2,
               join[0] + width / 2, join[1] + width / 2], fill=color)
    base.alpha_composite(layer)


def draw_leaf(base, x, y, length, angle):
    leaf = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(leaf)
    d.ellipse([x, y - length * 0.18, x + length, y + length * 0.18],
              fill=(95, 168, 69, 255))
    leaf = leaf.rotate(angle, center=(x, y), resample=Image.BICUBIC)
    base.alpha_composite(leaf)
    # vein
    vein = Image.new("RGBA", base.size, (0, 0, 0, 0))
    vd = ImageDraw.Draw(vein)
    vd.line([(x + 4, y), (x + length - 4, y)], fill=(58, 110, 40, 255), width=4)
    vein = vein.rotate(angle, center=(x, y), resample=Image.BICUBIC)
    base.alpha_composite(vein)


def main():
    size = (MASTER, MASTER)

    # ---- background: rounded square with wine gradient ----
    bg_top = (58, 14, 31)      # deep wine
    bg_bottom = (20, 6, 12)    # near-black
    bg = vertical_gradient(size, bg_top, bg_bottom).convert("RGBA")
    mask = rounded_mask(size, radius=MASTER * 0.22)
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    canvas.paste(bg, (0, 0), mask)

    # ---- palette ----
    cherry_light = (255, 95, 110)
    cherry_dark = (138, 20, 40)
    stem_color = (94, 64, 38)
    join = (560, 250)

    # ---- cherry 2 (right, slightly higher, drawn first -> behind) ----
    c2 = (648, 560)
    r2 = 188
    cherry2 = draw_cherry(size, c2[0], c2[1], r2, cherry_light, cherry_dark)
    canvas.alpha_composite(cherry2)

    # ---- cherry 1 (left, front) ----
    c1 = (388, 648)
    r1 = 202
    cherry1 = draw_cherry(size, c1[0], c1[1], r1, cherry_light, cherry_dark)
    canvas.alpha_composite(cherry1)

    # ---- specular highlights ----
    add_specular(canvas, c1[0], c1[1], r1)
    add_specular(canvas, c2[0], c2[1], r2)

    # ---- stems ----
    top1 = (c1[0] + 8, c1[1] - r1 + 6)
    top2 = (c2[0] - 6, c2[1] - r2 + 6)
    draw_stems(canvas, [top1, top2], join, stem_color, width=34)

    # ---- leaf near the join ----
    draw_leaf(canvas, join[0] - 10, join[1] - 10, length=170, angle=-28)

    # ---- downscale to 256 with high-quality filter ----
    final = canvas.resize((256, 256), Image.LANCZOS)

    out_dir = os.path.dirname(os.path.abspath(__file__))
    ico_path = os.path.join(out_dir, "icon.ico")
    png_path = os.path.join(out_dir, "icon_preview.png")

    final.save(ico_path, format="ICO",
               sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    final.save(png_path, format="PNG")
    print("wrote", ico_path)
    print("wrote", png_path)


if __name__ == "__main__":
    main()
