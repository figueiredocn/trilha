"""Ícones em SVG (desenhados no app, sem arquivos extras)."""
from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

ACCENT = "#FF8A3D"
TEXT = "#F2F4F7"
MUTED = "#9AA3B2"
DARK = "#14171D"

_FILL = {
    "play": "M8 5v14l11-7z",
    "pause": "M7 5h4v14H7zM13 5h4v14h-4z",
    "prev": "M7 5h2v14H7zM20 5v14L10 12z",
    "next": "M15 5h2v14h-2zM4 5v14l10-7z",
    "more": "M5 10.2a1.8 1.8 0 110 3.6 1.8 1.8 0 010-3.6zM12 10.2a1.8 1.8 0 110 3.6 1.8 1.8 0 010-3.6zM19 10.2a1.8 1.8 0 110 3.6 1.8 1.8 0 010-3.6z",
}
_STROKE = {
    "bars": "M4 10v4M8 7v10M12 4v16M16 8v8M20 11v2",
    "volume": "M11 5L6 9H3v6h3l5 4zM15.5 8.5a5 5 0 010 7",
    "mute": "M11 5L6 9H3v6h3l5 4zM16 9l5 6M21 9l-5 6",
    "list": "M4 6h16M4 12h10M4 18h7M17 15l3 3-3 3",
    "minus": "M6 12h12",
    "expand": "M8 4H4v4M16 4h4v4M8 20H4v-4M16 20h4v-4",
    "search": "M11 4a7 7 0 100 14 7 7 0 000-14zM20 20l-4-4",
    "heart": "M12 20s-7-4.4-7-10a4 4 0 017-2.6A4 4 0 0119 10c0 5.6-7 10-7 10z",
    "plus": "M12 5v14M5 12h14",
    "trash": "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13",
    "close": "M6 6l12 12M18 6L6 18",
    "queue": "M4 6h9M4 12h6M4 18h9M17 8a3.5 3.5 0 100 7 3.5 3.5 0 000-7zM19.6 14.6L22 17",
}


def _svg(name, color):
    if name in _FILL:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
                f'<path d="{_FILL[name]}" fill="{color}"/></svg>')
    width = 2.4 if name == "bars" else 2
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
            f'<path d="{_STROKE[name]}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round"/></svg>')


def pixmap(name, color=TEXT, size=20, scale=2):
    pm = QPixmap(size * scale, size * scale)
    pm.fill(Qt.GlobalColor.transparent)
    r = QSvgRenderer(QByteArray(_svg(name, color).encode()))
    p = QPainter(pm)
    r.render(p, QRectF(0, 0, size * scale, size * scale))
    p.end()
    pm.setDevicePixelRatio(scale)
    return pm


def icon(name, color=TEXT, size=20):
    return QIcon(pixmap(name, color, size))


def _mark(size):
    """Símbolo oficial (mesmo desenho de tools/gerar_identidade.py)."""
    from PySide6.QtGui import QPainterPath
    small = size <= 24
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = size / 256.0
    bg = QPainterPath()
    bg.addRoundedRect(QRectF(0, 0, size, size), 60 * s, 60 * s)
    p.fillPath(bg, QColor(DARK))
    heights, w, gap = ((96, 156, 116), 40, 18) if small else ((70, 118, 160, 104, 58), 22, 12)
    total = len(heights) * w + (len(heights) - 1) * gap
    x = (256 - total) / 2
    base = 204 if small else 198
    bars = QPainterPath()
    for h in heights:
        bars.addRoundedRect(QRectF(x * s, (base - h) * s, w * s, h * s), w / 2 * s, w / 2 * s)
        x += w + gap
    p.fillPath(bars, QColor(ACCENT))
    p.end()
    return pm


def app_icon():
    ic = QIcon()
    for size in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        ic.addPixmap(_mark(size))
    return ic
