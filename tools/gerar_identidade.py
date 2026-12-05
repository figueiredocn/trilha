"""Gera todos os arquivos da identidade visual do Trilha a partir de uma única definição.

Uso:  python tools/gerar_identidade.py
Saída: assets/  (logo.svg, logo-horizontal.svg, trilha.ico, png em vários tamanhos,
       imagens do instalador em assets/installer/)
Requer: PySide6 e Pillow.  Fonte da marca: Inter Display Bold (só para gerar; o SVG sai em curvas).
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image  # noqa: E402
from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (QColor, QFont, QGuiApplication, QImage, QPainter,  # noqa: E402
                           QPainterPath)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
INST = OUT / "installer"

# ---- paleta oficial
NOITE = "#0A0D12"     # fundo
GRAFITE = "#14171D"   # superfícies
LINHA = "#262B34"
BRANCO = "#F2F4F7"
CINZA = "#9AA3B2"
LARANJA = "#FF8A3D"   # cor de destaque (única)
LARANJA_CLARO = "#FFB27F"

FONT_FAMILY = "Inter Display"
_APP = None


def mark_paths(size: float, small: bool = False):
    """Símbolo: equalizador em um quadrado arredondado (as barras sobem como uma trilha)."""
    s = size / 256.0
    bg = QPainterPath()
    bg.addRoundedRect(QRectF(0, 0, size, size), 60 * s, 60 * s)
    bars = QPainterPath()
    if small:
        heights, w, gap = (96, 156, 116), 40, 18
    else:
        heights, w, gap = (70, 118, 160, 104, 58), 22, 12
    total = len(heights) * w + (len(heights) - 1) * gap
    x = (256 - total) / 2
    base = 198 if not small else 204
    for h in heights:
        bars.addRoundedRect(QRectF(x * s, (base - h) * s, w * s, h * s), w / 2 * s, w / 2 * s)
        x += w + gap
    return bg, bars


def paint_mark(p: QPainter, x, y, size, small=False):
    bg, bars = mark_paths(size, small)
    p.save()
    p.translate(x, y)
    p.fillPath(bg, QColor(GRAFITE))
    p.fillPath(bars, QColor(LARANJA))
    p.restore()


def render_mark_png(size: int, small: bool) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    paint_mark(p, 0, 0, size, small)
    p.end()
    return img


def path_to_svg_d(path: QPainterPath) -> str:
    out = []
    i = 0
    n = path.elementCount()
    while i < n:
        e = path.elementAt(i)
        if e.type == QPainterPath.ElementType.MoveToElement:
            out.append(f"M{e.x:.2f} {e.y:.2f}")
            i += 1
        elif e.type == QPainterPath.ElementType.LineToElement:
            out.append(f"L{e.x:.2f} {e.y:.2f}")
            i += 1
        elif e.type == QPainterPath.ElementType.CurveToElement:
            c1, c2, end = e, path.elementAt(i + 1), path.elementAt(i + 2)
            out.append(f"C{c1.x:.2f} {c1.y:.2f} {c2.x:.2f} {c2.y:.2f} {end.x:.2f} {end.y:.2f}")
            i += 3
        else:
            i += 1
    return "".join(out) + "Z"


def word_path(text, px, weight=QFont.Weight.Bold):
    f = QFont(FONT_FAMILY)
    f.setPixelSize(px)
    f.setWeight(weight)
    f.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 97)
    path = QPainterPath()
    path.addText(QPointF(0, 0), f, text)
    return path


def write_svgs():
    bg, bars = mark_paths(256)
    (OUT / "logo.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" role="img" aria-label="Trilha">'
        f'<path d="{path_to_svg_d(bg)}" fill="{GRAFITE}"/>'
        f'<path d="{path_to_svg_d(bars)}" fill="{LARANJA}"/></svg>\n', encoding="utf-8")

    # horizontal: símbolo + "trilha"
    word = word_path("trilha", 150)
    r = word.boundingRect()
    word.translate(256 + 48 - r.left(), 128 - r.center().y())
    width = int(256 + 48 + r.width() + 8)
    for name, color in (("logo-horizontal.svg", BRANCO), ("logo-horizontal-escuro.svg", GRAFITE)):
        (OUT / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 256" role="img" aria-label="Trilha">'
            f'<path d="{path_to_svg_d(bg)}" fill="{GRAFITE}"/>'
            f'<path d="{path_to_svg_d(bars)}" fill="{LARANJA}"/>'
            f'<path d="{path_to_svg_d(word)}" fill="{color}"/></svg>\n', encoding="utf-8")
    return width


def write_pngs_and_ico():
    sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    pngs = {}
    for sz in sizes:
        img = render_mark_png(sz, small=sz <= 24)
        path = OUT / f"icon-{sz}.png"
        img.save(str(path))
        pngs[sz] = path
    render_mark_png(512, False).save(str(OUT / "logo-512.png"))
    base = Image.open(pngs[256])
    base.save(OUT / "trilha.ico", sizes=[(s, s) for s in sizes],
              append_images=[Image.open(pngs[s]) for s in sizes if s != 256])
    # o ícone principal também vai como trilha.png (usado no README)
    Image.open(pngs[256]).save(OUT / "trilha.png")


def wizard_image(w, h, scale):
    img = QImage(w, h, QImage.Format.Format_RGB32)
    img.fill(QColor(NOITE))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    # barras decorativas ao fundo (equalizador apagado)
    bw, gap = 10 * scale, 6 * scale
    x = 8 * scale
    i = 0
    heights = [0.18, 0.34, 0.26, 0.48, 0.30, 0.22, 0.40, 0.16, 0.28, 0.36]
    while x < w:
        bh = h * heights[i % len(heights)] * 0.45
        path = QPainterPath()
        path.addRoundedRect(QRectF(x, h - bh - 14 * scale, bw, bh), bw / 2, bw / 2)
        p.fillPath(path, QColor("#161B23"))
        x += bw + gap
        i += 1
    # símbolo
    m = 84 * scale
    paint_mark(p, (w - m) / 2, 64 * scale, m)
    # nome
    f = QFont(FONT_FAMILY)
    f.setPixelSize(int(30 * scale))
    f.setWeight(QFont.Weight.Bold)
    p.setFont(f)
    p.setPen(QColor(BRANCO))
    p.drawText(QRectF(0, 160 * scale, w, 40 * scale), Qt.AlignmentFlag.AlignHCenter, "trilha")
    f2 = QFont("Inter")
    f2.setPixelSize(int(11 * scale))
    p.setFont(f2)
    p.setPen(QColor(CINZA))
    p.drawText(QRectF(0, 200 * scale, w, 20 * scale), Qt.AlignmentFlag.AlignHCenter,
               "música enquanto você joga")
    p.end()
    return img


def small_image(size):
    img = QImage(size, size, QImage.Format.Format_RGB32)
    img.fill(QColor("#FFFFFF"))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pad = size * 0.06
    paint_mark(p, pad, pad, size - 2 * pad, small=size < 64)
    p.end()
    return img


def save_bmp(qimg: QImage, path: Path):
    tmp = path.with_suffix(".tmp.png")
    qimg.save(str(tmp))
    Image.open(tmp).convert("RGB").save(path, "BMP")
    tmp.unlink()


def main():
    global _APP
    _APP = QGuiApplication(sys.argv)
    OUT.mkdir(exist_ok=True)
    INST.mkdir(exist_ok=True)
    write_svgs()
    write_pngs_and_ico()
    for scale, suffix in ((1, ""), (2, "-2x")):
        save_bmp(wizard_image(164 * scale, 314 * scale, scale), INST / f"wizard{suffix}.bmp")
        save_bmp(small_image(55 * scale), INST / f"wizard-small{suffix}.bmp")
    print("Identidade gerada em", OUT)


if __name__ == "__main__":
    main()
