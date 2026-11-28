"""Generate the infcode brand: app icon (.ico, multi-size), PNGs and SVGs.

Logo = "IC": a white I and C on a royal-blue rounded square (the mark from the IC profile
picture). Chosen by the user on 2026-11-28 for the 1.0 frost redesign.

Usage:  python tools/make_brand.py
Writes  src/assets/infcode.ico, assets/brand/*.png|svg and assets/brand/_preview.png (review only, not committed).
"""
import math
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent
BRAND = ROOT / "assets" / "brand"
BRAND.mkdir(parents=True, exist_ok=True)

# Brand colours (also used by the UI: --brand / --paper / --bg)
ROYAL = "#1447d6"
ROYAL_HI = "#2f6bff"
PAPER = "#f5faff"
INK = "#0a0f1a"
BG = "#04060a"


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


# Geometry in a 100x100 box.
PLATE = (1, 1, 99, 99, 22)                     # x0, y0, x1, y1, corner radius
STEM = (22, 27, 36, 73)                        # x0, y0, x1, y1 (the I)
ARC_R = 20                                     # C centre-line radius
ARC_W = 13                                     # C stroke width
ARC_CX = 80 - math.sqrt(ARC_R ** 2 - 17 ** 2)  # centre x that puts the ends at (80, 33) and (80, 67)
ARC_CY = 50


def render(px: int) -> Image.Image:
    ss = 8 if px <= 64 else 4
    S = px * ss
    k = S / 100.0
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1, r = PLATE
    d.rounded_rectangle((x0 * k, y0 * k, x1 * k, y1 * k), radius=r * k, fill=_rgb(ROYAL))
    white = _rgb("#ffffff")
    sx0, sy0, sx1, sy1 = STEM
    d.rectangle((sx0 * k, sy0 * k, sx1 * k, sy1 * k), fill=white)
    half = ARC_W / 2
    cx, cy = ARC_CX * k, ARC_CY * k
    rr = (ARC_R + half) * k
    # PIL angles run clockwise from 3 o'clock. Start at the bottom-right end and sweep the long
    # way round (bottom, left, top) to the top-right end, so the shape reads as a C, not an O.
    start = math.degrees(math.atan2(67 - ARC_CY, 80 - ARC_CX))
    end = math.degrees(math.atan2(33 - ARC_CY, 80 - ARC_CX)) + 360
    d.arc((cx - rr, cy - rr, cx + rr, cy + rr), start, end, fill=white, width=max(1, round(ARC_W * k)))
    return img.resize((px, px), Image.LANCZOS)


def glyph_svg(color=ROYAL):
    return (f'<rect x="{STEM[0]}" y="{STEM[1]}" width="{STEM[2] - STEM[0]}" height="{STEM[3] - STEM[1]}" fill="{color}"/>'
            f'<path d="M80 33 A{ARC_R} {ARC_R} 0 1 0 80 67" fill="none" stroke="{color}" stroke-width="{ARC_W}"/>')


def icon_svg():
    x0, y0, x1, y1, r = PLATE
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
            f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" rx="{r}" fill="{ROYAL}"/>'
            f'<rect x="{STEM[0]}" y="{STEM[1]}" width="{STEM[2] - STEM[0]}" height="{STEM[3] - STEM[1]}" fill="#ffffff"/>'
            f'<path d="M80 33 A{ARC_R} {ARC_R} 0 1 0 80 67" fill="none" stroke="#ffffff" stroke-width="{ARC_W}"/>'
            '</svg>\n')


def _font(size, weight="regular"):
    names = {
        "light": ["bahnschrift.ttf", "segoeuil.ttf", "segoeui.ttf"],
        "bold": ["bahnschrift.ttf", "segoeuib.ttf", "segoeui.ttf"],
        "regular": ["bahnschrift.ttf", "segoeui.ttf"],
    }[weight]
    for name in names:
        try:
            return ImageFont.truetype(str(pathlib.Path("C:/Windows/Fonts") / name), size)
        except Exception:
            continue
    return ImageFont.load_default()


def social() -> Image.Image:
    """1280x640 card: frost background, IC mark, wordmark and the one-line pitch."""
    W, H = 1280, 640
    img = Image.new("RGBA", (W, H), _rgb(BG) + (255,))
    d = ImageDraw.Draw(img)
    # soft royal glow, top-left
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((-260, -360, 900, 520), fill=110)
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    img.paste(Image.new("RGBA", (W, H), _rgb(ROYAL_HI) + (255,)), (0, 0), glow)
    # faint grid (composited, so the alpha is a real 3% white wash)
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for x in range(0, W, 64):
        gd.line((x, 0, x, H), fill=(255, 255, 255, 8))
    for y in range(0, H, 64):
        gd.line((0, y, W, y), fill=(255, 255, 255, 8))
    img.alpha_composite(grid)
    icon = render(160)
    img.alpha_composite(icon, (88, 84))
    f_light, f_bold = _font(78, "light"), _font(78, "bold")
    x = 88 + 160 + 34
    d.text((x, 96), "inf", font=f_light, fill=_rgb(PAPER))
    w_inf = d.textlength("inf", font=f_light)
    d.text((x + w_inf, 96), "code", font=f_bold, fill=_rgb(PAPER))
    f_tag = _font(34, "regular")
    d.text((92, 316), "keep opencode working when the free limit hits.", font=f_tag, fill=_rgb("#a8c4ff"))
    f_small = _font(24, "regular")
    d.text((92, 376), "fresh address in seconds  ·  your chat continues  ·  windows tray", font=f_small, fill=_rgb("#6f8bb8"))
    # footer rule + url
    d.line((92, 500, W - 92, 500), fill=(255, 255, 255, 28), width=1)
    d.text((92, 526), "github.com/krystaldevrblx/infcode", font=_font(26, "bold"), fill=_rgb(PAPER))
    d.text((W - 92 - d.textlength("v1.0.0", font=_font(26, "regular")), 526), "v1.0.0",
           font=_font(26, "regular"), fill=_rgb("#6f8bb8"))
    return img


def main():
    sizes = [16, 24, 32, 48, 64, 128, 256]
    frames = {s: render(s) for s in sizes}
    (ROOT / "src" / "assets").mkdir(parents=True, exist_ok=True)
    frames[256].save(ROOT / "src" / "assets" / "infcode.ico", format="ICO", sizes=[(s, s) for s in sizes],
                     append_images=[frames[s] for s in sizes if s != 256])
    for s in (1024, 512, 256):
        render(s).save(BRAND / f"infcode-icon-{s}.png")
    (BRAND / "infcode-icon.svg").write_text(icon_svg(), encoding="utf-8")
    (BRAND / "infcode-icon-small.svg").write_text(icon_svg(), encoding="utf-8")
    (BRAND / "infcode-mark.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="16 18 84 64">{glyph_svg()}</svg>\n', encoding="utf-8")
    for name, word in (("infcode-wordmark.svg", INK), ("infcode-wordmark-dark.svg", PAPER)):
        (BRAND / name).write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 100">'
            + icon_svg().replace('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">',
                                 '<svg x="0" y="0" width="100" height="100" viewBox="0 0 100 100">')
            + f'<text x="118" y="70" font-family="Bahnschrift, \'DIN Alternate\', \'Segoe UI\', sans-serif" '
              f'font-size="60" fill="{word}">'
              '<tspan font-weight="300">inf</tspan><tspan font-weight="700">code</tspan></text></svg>\n',
            encoding="utf-8")
    social().save(BRAND / "infcode-social.png")
    # review sheet
    W = 40 + sum(s + 28 for s in sizes)
    sheet = Image.new("RGBA", (W, 600), (17, 18, 20, 255))
    sheet.paste(Image.new("RGBA", (W, 300), _rgb(PAPER) + (255,)), (0, 300))
    x = 20
    for s in sizes:
        for row in (0, 300):
            sheet.alpha_composite(frames[s], (x, row + 150 - s // 2))
        x += s + 28
    sheet.save(BRAND / "_preview.png")
    print("ok", sorted(p.name for p in BRAND.iterdir() if p.is_file()))


if __name__ == "__main__":
    main()
