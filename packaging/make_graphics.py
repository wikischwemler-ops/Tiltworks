"""Erzeugt Programmsymbol und Installer-Grafiken für Tiltworks.

Aufruf (im Repo-Ordner):  py packaging/make_graphics.py      (braucht Pillow)
Ergebnis: packaging/tiltworks.ico + tiltworks.png, packaging/wizard-*.bmp
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HIER = Path(__file__).resolve().parent

BG_TOP = (24, 34, 52)
BG_BOTTOM = (10, 15, 25)
AKZENT = (0, 190, 200)
BOARD = (230, 236, 245)
SOCKEL = (52, 74, 110)
TEXT = (230, 236, 245)
GEDAEMPFT = (130, 145, 170)


def verlauf(size, oben, unten):
    w, h = size
    img = Image.new("RGB", size, oben)
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        d.line([(0, y), (w, y)], fill=tuple(int(oben[i] + (unten[i] - oben[i]) * t) for i in range(3)))
    return img


def gedreht(punkte, mitte, winkel_grad):
    import math
    w = math.radians(winkel_grad)
    cx, cy = mitte
    return [(cx + (x - cx) * math.cos(w) - (y - cy) * math.sin(w),
             cy + (x - cx) * math.sin(w) + (y - cy) * math.cos(w)) for x, y in punkte]


def symbol(size):
    """Gekipptes Balance-Board auf einer Halbkugel, darauf eine leuchtende Kugel."""
    s = 1024
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    maske = Image.new("L", (s, s), 0)
    ImageDraw.Draw(maske).rounded_rectangle([24, 24, s - 24, s - 24], radius=210, fill=255)
    img.paste(verlauf((s, s), BG_TOP, BG_BOTTOM).convert("RGBA"), (0, 0), maske)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([24, 24, s - 24, s - 24], radius=210, outline=(40, 56, 84), width=14)
    # Sockel (Halbkugel)
    d.pieslice([352, 560, 672, 880], 180, 360, fill=SOCKEL)
    # Board als gedrehtes Rechteck
    mitte = (512, 590)
    board = gedreht([(170, 560), (854, 560), (854, 620), (170, 620)], mitte, -12)
    d.polygon(board, fill=BOARD)
    # Kugel mit Leuchten, rollt zur tiefen Seite
    kx, ky, kr = 300, 470, 92
    glanz = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(glanz).ellipse([kx - kr - 40, ky - kr - 40, kx + kr + 40, ky + kr + 40], fill=AKZENT + (170,))
    img.alpha_composite(glanz.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(img)
    d.ellipse([kx - kr, ky - kr, kx + kr, ky + kr], fill=AKZENT)
    d.ellipse([kx - kr * 0.5, ky - kr * 0.6, kx - kr * 0.05, ky - kr * 0.2], fill=(150, 240, 245))
    # Bewegungsbögen
    for i, a in enumerate((70, 120)):
        d.arc([kx + 60 + i * 40, ky - a, kx + 60 + i * 40 + a * 2, ky + a], 140, 220, fill=(0, 120, 130), width=16)
    return img.resize((size, size), Image.LANCZOS)


def schrift(groesse, fett=True):
    for name in ("segoeuib.ttf" if fett else "segoeui.ttf", "arialbd.ttf" if fett else "arial.ttf"):
        try:
            return ImageFont.truetype(name, groesse)
        except OSError:
            continue
    return ImageFont.load_default()


def assistent_gross(m):
    w, h = 164 * m, 314 * m
    img = verlauf((w, h), BG_TOP, BG_BOTTOM)
    d = ImageDraw.Draw(img)
    for k in range(4):                     # dezente Kreise wie das runde Spielfeld
        r = (40 + k * 26) * m
        d.ellipse([w / 2 - r, h * 0.86 - r, w / 2 + r, h * 0.86 + r], outline=(24 + k * 4, 36 + k * 4, 56 + k * 5),
                  width=max(1, m))
    ic = symbol(112 * m)
    img.paste(ic, ((w - ic.width) // 2, 40 * m), ic)
    f = schrift(22 * m)
    tw = d.textlength("Tiltworks", font=f)
    d.text(((w - tw) / 2, 166 * m), "Tiltworks", font=f, fill=TEXT)
    f2 = schrift(11 * m, fett=False)
    for i, zeile in enumerate(("Balance-Training", "mit dem Board")):
        tw = d.textlength(zeile, font=f2)
        d.text(((w - tw) / 2, (200 + i * 16) * m), zeile, font=f2, fill=GEDAEMPFT)
    return img


def assistent_klein(m):
    g = 55 * m
    img = Image.new("RGB", (g, g), (255, 255, 255))
    ic = symbol(g - 4 * m)
    img.paste(ic, (2 * m, 2 * m), ic)
    return img


def main():
    gross = symbol(256)
    gross.save(HIER / "tiltworks.png")
    gross.save(HIER / "tiltworks.ico", sizes=[(16, 16), (20, 20), (24, 24), (32, 32), (40, 40), (48, 48), (64, 64),
                                             (128, 128), (256, 256)])
    for m, tag in ((1, "100"), (2, "200")):
        assistent_gross(m).save(HIER / f"wizard-large-{tag}.bmp")
        assistent_klein(m).save(HIER / f"wizard-small-{tag}.bmp")
    print("Grafiken erzeugt.")


if __name__ == "__main__":
    main()
