"""Interface: mini player no canto (acima da barra de tarefas), painel de busca/fila,
modo mínimo (pílula) e aviso de troca de música. Segue o visual aprovado no canvas."""
from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPainter, QPainterPath
from PySide6.QtWidgets import (QAbstractButton, QButtonGroup, QComboBox, QFrame, QHBoxLayout,
                               QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton,
                               QSlider, QStackedWidget, QStyle, QStyledItemDelegate,
                               QVBoxLayout, QWidget)

from . import icons
from .youtube import fmt_time

ACCENT = "#FF8A3D"
ACCENT_SOFT = "#2B1D12"
ACCENT_TEXT = "#FFB27F"
BG = "#14171D"
FIELD = "#0E1116"
LINE = "#262B34"
TEXT = "#F2F4F7"
MUTED = "#9AA3B2"

WIDTH = 380
MARGIN = 12

QSS = f"""
* {{ font-family: "Segoe UI", "Inter", sans-serif; font-size: 13px; color: {TEXT}; }}
QFrame#card {{ background: {BG}; border: 1px solid {LINE}; border-radius: 14px; }}
QFrame#card[transparent="true"] {{ background: rgba(10,13,18,var_alpha); border: 1px solid rgba(242,244,247,36); }}
QFrame#pill {{ background: {BG}; border: 1px solid {LINE}; border-radius: 24px; }}
QFrame#pill[transparent="true"] {{ background: rgba(10,13,18,var_alpha); }}
QLabel#title {{ font-size: 14px; font-weight: 700; }}
QLabel#muted {{ color: {MUTED}; font-size: 12px; }}
QLabel#mono {{ font-family: Consolas, "JetBrains Mono", monospace; font-size: 11px; color: {MUTED}; }}
QLabel#chip {{ font-family: Consolas, monospace; font-size: 10px; color: {MUTED};
              border: 1px solid #2A303B; border-radius: 6px; padding: 1px 6px; }}
QLabel#banner {{ background: {ACCENT_SOFT}; color: {ACCENT_TEXT}; border-radius: 8px; padding: 8px 10px; font-size: 12px; }}
QLabel#empty {{ color: {MUTED}; font-size: 12px; padding: 16px; }}
QPushButton#icon {{ background: transparent; border: 0; border-radius: 8px; }}
QPushButton#icon:hover {{ background: #222833; }}
QPushButton#play {{ background: {ACCENT}; border: 0; border-radius: 22px; }}
QPushButton#play:hover {{ background: #FF9D5C; }}
QPushButton#playSmall {{ background: {ACCENT}; border: 0; border-radius: 18px; }}
QPushButton#queueBtn {{ background: {ACCENT_SOFT}; color: {ACCENT_TEXT}; border: 1px solid #4A2E19;
                      border-radius: 8px; padding: 0 10px; font-size: 12px; font-weight: 600; }}
QPushButton#queueBtn:hover {{ background: #3A2615; }}
QPushButton#queueBtn:checked {{ background: {ACCENT}; color: {BG}; border-color: {ACCENT}; }}
QPushButton#tab {{ background: transparent; color: {MUTED}; border: 0; border-radius: 8px; padding: 6px 12px; }}
QPushButton#tab:hover {{ color: {TEXT}; }}
QPushButton#tab:checked {{ background: {ACCENT_SOFT}; color: {ACCENT_TEXT}; font-weight: 600; }}
QPushButton#ghost {{ background: transparent; color: {MUTED}; border: 1px solid #2A303B; border-radius: 8px; padding: 5px 10px; font-size: 12px; }}
QPushButton#ghost:hover {{ color: {TEXT}; border-color: #3A4250; }}
QLineEdit#search {{ background: {FIELD}; border: 1px solid #2A303B; border-radius: 10px; padding: 0 10px; min-height: 40px; }}
QLineEdit#search:focus {{ border-color: {ACCENT}; }}
QSlider::groove:horizontal {{ height: 4px; background: #2A303B; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {TEXT}; width: 12px; height: 12px; margin: -4px 0; border-radius: 6px; }}
QSlider#vol::sub-page:horizontal {{ background: #C7CDD8; }}
QSlider#vol::handle:horizontal {{ width: 10px; height: 10px; margin: -3px 0; border-radius: 5px; }}
QListWidget {{ background: transparent; border: 0; outline: 0; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #2A303B; border-radius: 4px; min-height: 24px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QComboBox {{ background: {FIELD}; border: 1px solid #2A303B; border-radius: 8px; padding: 4px 10px; min-height: 26px; }}
QComboBox QAbstractItemView {{ background: #1B1F27; border: 1px solid #2F3541; selection-background-color: #262C37; }}
QComboBox::drop-down {{ border: 0; width: 20px; }}
QMenu {{ background: #1B1F27; border: 1px solid #2F3541; padding: 6px; }}
QMenu::item {{ padding: 7px 26px 7px 12px; border-radius: 6px; }}
QMenu::item:selected {{ background: #262C37; }}
QMenu::item:disabled {{ color: #5C6575; }}
QMenu::separator {{ height: 1px; background: #2F3541; margin: 4px 6px; }}
QMenu::indicator {{ width: 14px; height: 14px; }}
QInputDialog, QMessageBox, QDialog {{ background: {BG}; }}
QDialog QPushButton {{ background: #222833; border: 1px solid #2F3541; border-radius: 8px; padding: 6px 14px; }}
QDialog QLineEdit {{ background: {FIELD}; border: 1px solid #2A303B; border-radius: 8px; padding: 6px; }}
QToolTip {{ background: #1B1F27; color: {TEXT}; border: 1px solid #2F3541; padding: 4px 8px; }}
"""


def stylesheet(opacity=0.6):
    return QSS.replace("var_alpha", str(int(255 * opacity)))


def icon_button(name, tip, color=MUTED, size=18, box=32, obj="icon"):
    b = QPushButton()
    b.setObjectName(obj)
    b.setIcon(icons.icon(name, color, size))
    b.setIconSize(QSize(size, size))
    b.setFixedSize(box, box)
    b.setToolTip(tip)
    b.setAccessibleName(tip)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


def color_for(video_id):
    palette = ["#22324A", "#2E2440", "#1E3A33", "#3A2A1E", "#24303D", "#33243A", "#1F3340"]
    return palette[sum(map(ord, video_id or "x")) % len(palette)]


# ---------------------------------------------------------------- peças pequenas
class ElideLabel(QLabel):
    """Rótulo que corta o texto com "…" conforme a largura disponível."""

    def __init__(self, text="", obj=None):
        super().__init__()
        if obj:
            self.setObjectName(obj)
        self._full = text
        self.setMinimumWidth(10)
        from PySide6.QtWidgets import QSizePolicy
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.setText(text)

    def setText(self, text):
        self._full = text or ""
        self.setToolTip(self._full)
        self._apply()

    def text_full(self):
        return self._full

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._apply()

    def _apply(self):
        w = max(10, self.width())
        super().setText(self.fontMetrics().elidedText(self._full, Qt.TextElideMode.ElideRight, w))

class Art(QWidget):
    """Capa da música: miniatura do YouTube (recortada) ou barras laranja."""

    def __init__(self, size=52, radius=10):
        super().__init__()
        self.setFixedSize(size, size)
        self.radius = radius
        self.pix = None
        self.bg = "#22324A"

    def set_track(self, video_id):
        self.bg = color_for(video_id)
        self.pix = None
        self.update()

    def set_pixmap(self, pm):
        self.pix = pm
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(0, 0, self.width(), self.height(), self.radius, self.radius)
        p.setClipPath(path)
        p.fillRect(self.rect(), QColor(self.bg))
        if self.pix and not self.pix.isNull():
            pm = self.pix
            side = min(pm.width(), pm.height())
            src = QRect((pm.width() - side) // 2, (pm.height() - side) // 2, side, side)
            p.drawPixmap(self.rect(), pm, src)
        else:
            w, h = self.width(), self.height()
            bw = max(3, w // 13)
            heights = [0.27, 0.46, 0.19, 0.38]
            total = 4 * bw + 3 * bw * 0.75
            x = (w - total) / 2
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(ACCENT))
            for hh in heights:
                bh = h * hh
                p.drawRoundedRect(int(x), int(h * 0.77 - bh), bw, int(bh), bw / 2, bw / 2)
                x += bw * 1.75
        p.end()


class Toggle(QAbstractButton):
    """Interruptor liga/desliga (modo rádio)."""

    def __init__(self, checked=False):
        super().__init__()
        self.setCheckable(True)
        self.setChecked(checked)
        self.setFixedSize(40, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        on = self.isChecked()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(ACCENT if on else "#2A303B"))
        p.drawRoundedRect(0, 0, 40, 22, 11, 11)
        p.setBrush(QColor(BG if on else MUTED))
        p.drawEllipse(21 if on else 3, 3, 16, 16)
        p.end()


class TrackDelegate(QStyledItemDelegate):
    ROLE_TRACK = Qt.ItemDataRole.UserRole
    ROLE_CURRENT = Qt.ItemDataRole.UserRole + 1

    def sizeHint(self, option, index):
        return QSize(option.rect.width(), 50)

    def paint(self, p, option, index):
        t = index.data(self.ROLE_TRACK) or {}
        current = bool(index.data(self.ROLE_CURRENT))
        r = option.rect.adjusted(0, 1, -4, -1)
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        hover = option.state & QStyle.StateFlag.State_MouseOver
        selected = option.state & QStyle.StateFlag.State_Selected
        if current or selected or hover:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#1F2530" if (current or selected) else "#191D24"))
            p.drawRoundedRect(r, 8, 8)
        # capa
        art = QRect(r.left() + 8, r.top() + 7, 34, 34)
        path = QPainterPath()
        path.addRoundedRect(art, 6, 6)
        p.fillPath(path, QColor(color_for(t.get("id"))))
        if current:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(ACCENT))
            for i, hh in enumerate((10, 16, 7)):
                p.drawRoundedRect(art.left() + 9 + i * 6, art.bottom() - 7 - hh, 4, hh, 2, 2)
        # textos
        dur = fmt_time(t.get("duration"))
        fm_small = QFont("Consolas", 8)
        p.setFont(fm_small)
        dur_w = p.fontMetrics().horizontalAdvance(dur) + 6
        text_x = art.right() + 10
        text_w = r.right() - 8 - dur_w - text_x
        f1 = QFont(option.font)
        f1.setPointSizeF(9.5)
        f1.setBold(True)
        p.setFont(f1)
        p.setPen(QColor(ACCENT_TEXT if current else TEXT))
        title = p.fontMetrics().elidedText(t.get("title", ""), Qt.TextElideMode.ElideRight, text_w)
        p.drawText(QRect(text_x, r.top() + 7, text_w, 18), Qt.AlignmentFlag.AlignVCenter, title)
        f2 = QFont(option.font)
        f2.setPointSizeF(8.5)
        p.setFont(f2)
        p.setPen(QColor(MUTED))
        ch = p.fontMetrics().elidedText(t.get("channel", ""), Qt.TextElideMode.ElideRight, text_w)
        p.drawText(QRect(text_x, r.top() + 25, text_w, 16), Qt.AlignmentFlag.AlignVCenter, ch)
        p.setFont(fm_small)
        p.drawText(QRect(r.right() - 8 - dur_w, r.top(), dur_w, r.height()),
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight, dur)
        p.restore()


class TrackList(QListWidget):
    activatedTrack = Signal(int)
    menuRequested = Signal(int, object)   # índice, posição global

    def __init__(self, empty_text=""):
        super().__init__()
        self.setItemDelegate(TrackDelegate(self))
        self.setMouseTracking(True)
        self.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._menu)
        self.itemDoubleClicked.connect(lambda it: self.activatedTrack.emit(self.row(it)))
        self.empty_text = empty_text

    def set_tracks(self, tracks, current=-1):
        scroll = self.verticalScrollBar().value()
        self.clear()
        for i, t in enumerate(tracks):
            it = QListWidgetItem()
            it.setData(TrackDelegate.ROLE_TRACK, t)
            it.setData(TrackDelegate.ROLE_CURRENT, i == current)
            it.setToolTip(t.get("title", ""))
            self.addItem(it)
        self.verticalScrollBar().setValue(scroll)

    def _menu(self, pos):
        it = self.itemAt(pos)
        if it is not None:
            self.menuRequested.emit(self.row(it), self.viewport().mapToGlobal(pos))

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.count() == 0 and self.empty_text:
            p = QPainter(self.viewport())
            p.setPen(QColor(MUTED))
            p.drawText(self.viewport().rect().adjusted(16, 0, -16, 0),
                       Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.empty_text)
            p.end()


# ---------------------------------------------------------------- painel (busca + fila)
class Panel(QFrame):
    def __init__(self, ctrl):
        super().__init__()
        self.ctrl = ctrl
        self.setObjectName("card")
        self.setFixedWidth(WIDTH)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)

        self.banner = QLabel()
        self.banner.setObjectName("banner")
        self.banner.setWordWrap(True)
        self.banner.hide()
        lay.addWidget(self.banner)

        self.search = QLineEdit()
        self.search.setObjectName("search")
        self.search.setPlaceholderText("Buscar música ou colar link do YouTube")
        self.search.addAction(icons.icon("search", MUTED, 16), QLineEdit.ActionPosition.LeadingPosition)
        self.search.setClearButtonEnabled(True)
        self.search.returnPressed.connect(lambda: ctrl.submit_search(self.search.text()))
        lay.addWidget(self.search)

        tabs = QHBoxLayout()
        tabs.setSpacing(6)
        self.tab_group = QButtonGroup(self)
        self.stack = QStackedWidget()
        self.tab_buttons = {}
        for i, (key, label) in enumerate([("results", "Busca"), ("queue", "Fila"),
                                          ("playlists", "Playlists"), ("history", "Histórico")]):
            b = QPushButton(label)
            b.setObjectName("tab")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            self.tab_group.addButton(b, i)
            self.tab_buttons[key] = b
            tabs.addWidget(b)
        tabs.addStretch(1)
        self.tab_group.idClicked.connect(self.stack.setCurrentIndex)
        lay.addLayout(tabs)

        # Busca
        self.results = TrackList("Digite o nome de uma música e aperte Enter.")
        self.results.activatedTrack.connect(lambda i: ctrl.play_from_list("results", i))
        self.results.menuRequested.connect(lambda i, pos: ctrl.show_track_menu("results", i, pos))
        self.stack.addWidget(self.results)

        # Fila
        qw = QWidget()
        ql = QVBoxLayout(qw)
        ql.setContentsMargins(0, 0, 0, 0)
        ql.setSpacing(6)
        qbar = QHBoxLayout()
        self.queue_info = QLabel("")
        self.queue_info.setObjectName("muted")
        qbar.addWidget(self.queue_info)
        qbar.addStretch(1)
        b_save = QPushButton("Salvar como playlist")
        b_save.setObjectName("ghost")
        b_save.clicked.connect(ctrl.save_queue_as_playlist)
        b_clear = QPushButton("Limpar")
        b_clear.setObjectName("ghost")
        b_clear.clicked.connect(ctrl.clear_queue)
        qbar.addWidget(b_save)
        qbar.addWidget(b_clear)
        ql.addLayout(qbar)
        self.queue = TrackList("A fila está vazia. Busque uma música ou cole um link.")
        self.queue.activatedTrack.connect(lambda i: ctrl.play_from_list("queue", i))
        self.queue.menuRequested.connect(lambda i, pos: ctrl.show_track_menu("queue", i, pos))
        ql.addWidget(self.queue)
        self.stack.addWidget(qw)

        # Playlists
        pw = QWidget()
        pl = QVBoxLayout(pw)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.setSpacing(6)
        pbar = QHBoxLayout()
        pbar.setSpacing(4)
        self.pl_combo = QComboBox()
        self.pl_combo.currentTextChanged.connect(ctrl.select_playlist)
        pbar.addWidget(self.pl_combo, 1)
        b_play = icon_button("play", "Tocar playlist", ACCENT, 16)
        b_play.clicked.connect(lambda: ctrl.play_playlist(self.pl_combo.currentText()))
        b_new = icon_button("plus", "Nova playlist", MUTED, 16)
        b_new.clicked.connect(ctrl.new_playlist_dialog)
        b_del = icon_button("trash", "Excluir playlist", MUTED, 16)
        b_del.clicked.connect(lambda: ctrl.delete_playlist(self.pl_combo.currentText()))
        for b in (b_play, b_new, b_del):
            pbar.addWidget(b)
        pl.addLayout(pbar)
        self.playlist = TrackList("Playlist vazia. Clique com o botão direito numa música para adicionar.")
        self.playlist.activatedTrack.connect(lambda i: ctrl.play_from_list("playlist", i))
        self.playlist.menuRequested.connect(lambda i, pos: ctrl.show_track_menu("playlist", i, pos))
        pl.addWidget(self.playlist)
        self.stack.addWidget(pw)

        # Histórico
        self.history = TrackList("Nada tocado ainda.")
        self.history.activatedTrack.connect(lambda i: ctrl.play_from_list("history", i))
        self.history.menuRequested.connect(lambda i, pos: ctrl.show_track_menu("history", i, pos))
        self.stack.addWidget(self.history)

        self.stack.setFixedHeight(300)
        lay.addWidget(self.stack)

        # Modo rádio
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background: {LINE}; border: 0;")
        lay.addWidget(sep)
        radio = QHBoxLayout()
        txt = QVBoxLayout()
        txt.setSpacing(0)
        t1 = QLabel("Modo rádio")
        t1.setStyleSheet("font-weight: 600;")
        t2 = QLabel("Quando a fila acabar, toca músicas parecidas")
        t2.setObjectName("muted")
        txt.addWidget(t1)
        txt.addWidget(t2)
        radio.addLayout(txt, 1)
        self.radio = Toggle(ctrl.store.settings.get("radio", True))
        self.radio.setAccessibleName("Modo rádio")
        self.radio.toggled.connect(ctrl.set_radio)
        radio.addWidget(self.radio)
        lay.addLayout(radio)

        self.show_tab("queue")

    def show_tab(self, key):
        self.tab_buttons[key].setChecked(True)
        self.stack.setCurrentIndex(list(self.tab_buttons).index(key))


# ---------------------------------------------------------------- player (cartão principal)
class PlayerCard(QFrame):
    def __init__(self, ctrl):
        super().__init__()
        self.ctrl = ctrl
        self.setObjectName("card")
        self.setFixedWidth(WIDTH)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(10)

        top = QHBoxLayout()
        top.setSpacing(12)
        self.art = Art(52, 10)
        top.addWidget(self.art)
        info = QVBoxLayout()
        info.setSpacing(2)
        self.title = ElideLabel("Nada tocando", "title")
        self.channel = ElideLabel("Abra a fila para buscar uma música", "muted")
        info.addWidget(self.title)
        info.addWidget(self.channel)
        top.addLayout(info, 1)
        self.b_like = icon_button("heart", "Salvar em Curtidas (Ctrl+Alt+L)")
        self.b_like.clicked.connect(ctrl.like)
        self.b_menu = icon_button("more", "Menu e configurações")
        self.b_menu.clicked.connect(lambda: ctrl.open_menu(self.b_menu))
        self.b_mini = icon_button("minus", "Modo mínimo")
        self.b_mini.clicked.connect(lambda: ctrl.set_mode("mini"))
        for b in (self.b_like, self.b_menu, self.b_mini):
            top.addWidget(b)
        lay.addLayout(top)

        prog = QHBoxLayout()
        prog.setSpacing(10)
        self.t_pos = QLabel("0:00")
        self.t_pos.setObjectName("mono")
        self.t_dur = QLabel("0:00")
        self.t_dur.setObjectName("mono")
        self.seek = QSlider(Qt.Orientation.Horizontal)
        self.seek.setRange(0, 0)
        self.seek.setAccessibleName("Posição da música")
        self.seek.sliderReleased.connect(lambda: ctrl.seek(self.seek.value()))
        self.seek.sliderMoved.connect(lambda v: self.t_pos.setText(fmt_time(v / 1000)))
        prog.addWidget(self.t_pos)
        prog.addWidget(self.seek, 1)
        prog.addWidget(self.t_dur)
        lay.addLayout(prog)

        ctl = QHBoxLayout()
        ctl.setSpacing(6)
        self.b_vol = icon_button("volume", "Mudo", MUTED, 18, 28)
        self.b_vol.clicked.connect(ctrl.toggle_mute)
        self.vol = QSlider(Qt.Orientation.Horizontal)
        self.vol.setObjectName("vol")
        self.vol.setRange(0, 100)
        self.vol.setFixedWidth(60)
        self.vol.setAccessibleName("Volume")
        self.vol.valueChanged.connect(ctrl.set_volume)
        ctl.addWidget(self.b_vol)
        ctl.addWidget(self.vol)
        ctl.addStretch(1)
        self.b_prev = icon_button("prev", "Anterior", TEXT, 20, 40)
        self.b_prev.clicked.connect(ctrl.prev)
        self.b_play = icon_button("play", "Tocar", BG, 20, 44, "play")
        self.b_play.clicked.connect(ctrl.toggle)
        self.b_next = icon_button("next", "Próxima", TEXT, 20, 40)
        self.b_next.clicked.connect(ctrl.next)
        for b in (self.b_prev, self.b_play, self.b_next):
            ctl.addWidget(b)
        ctl.addStretch(1)
        self.b_panel = QPushButton(" Fila e busca")
        self.b_panel.setObjectName("queueBtn")
        self.b_panel.setCheckable(True)
        self.b_panel.setIcon(icons.icon("queue", ACCENT_TEXT, 16))
        self.b_panel.setIconSize(QSize(16, 16))
        self.b_panel.setFixedHeight(32)
        self.b_panel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.b_panel.setToolTip("Abrir/fechar fila, busca e playlists")
        self.b_panel.clicked.connect(lambda: ctrl.toggle_panel())
        ctl.addWidget(self.b_panel)
        lay.addLayout(ctl)


class Pill(QFrame):
    def __init__(self, ctrl):
        super().__init__()
        self.setObjectName("pill")
        self.setFixedWidth(280)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 6, 6, 6)
        lay.setSpacing(10)
        ic = QLabel()
        ic.setPixmap(icons.pixmap("bars", ACCENT, 18))
        lay.addWidget(ic)
        self.title = ElideLabel("Nada tocando")
        self.title.setStyleSheet("font-weight: 600;")
        lay.addWidget(self.title, 1)
        self.b_play = icon_button("play", "Tocar", BG, 16, 36, "playSmall")
        self.b_play.clicked.connect(ctrl.toggle)
        lay.addWidget(self.b_play)


# ---------------------------------------------------------------- janela principal
class PlayerWindow(QWidget):
    def __init__(self, ctrl):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint)
        self.ctrl = ctrl
        self.setWindowTitle("Trilha")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.mode = "normal"
        self._hover_open = False

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self.panel = Panel(ctrl)
        self.panel.hide()
        self.card = PlayerCard(ctrl)
        self.pill = Pill(ctrl)
        self.pill.hide()
        lay.addWidget(self.panel, 0, Qt.AlignmentFlag.AlignRight)
        lay.addWidget(self.card, 0, Qt.AlignmentFlag.AlignRight)
        lay.addWidget(self.pill, 0, Qt.AlignmentFlag.AlignRight)

        self._leave_timer = QTimer(self)
        self._leave_timer.setSingleShot(True)
        self._leave_timer.setInterval(900)
        self._leave_timer.timeout.connect(self._collapse_after_hover)

        QGuiApplication.primaryScreen().availableGeometryChanged.connect(lambda _: self.reposition())

    # posição: canto inferior direito, logo acima da barra de tarefas
    def reposition(self):
        self.adjustSize()
        geo = QGuiApplication.primaryScreen().availableGeometry()
        size = self.sizeHint()
        self.resize(size)
        self.move(geo.right() - size.width() - MARGIN + 1, geo.bottom() - size.height() - MARGIN + 1)

    def set_mode(self, mode):
        self.mode = mode
        mini = mode == "mini"
        self.pill.setVisible(mini)
        self.card.setVisible(not mini)
        if mini:
            self.panel.hide()
        self.reposition()

    def toggle_panel(self, force=None):
        show = (not self.panel.isVisible()) if force is None else force
        if show and self.mode == "mini":
            self.set_mode("normal")
        self.panel.setVisible(show)
        self.card.b_panel.setChecked(show)
        if show:
            self.activateWindow()
            self.panel.search.setFocus()
        self.reposition()

    # modo mínimo abre ao passar o mouse
    def enterEvent(self, e):
        self._leave_timer.stop()
        if self.mode == "mini":
            self._hover_open = True
            self.pill.hide()
            self.card.show()
            self.reposition()
        super().enterEvent(e)

    def leaveEvent(self, e):
        if self._hover_open:
            self._leave_timer.start()
        super().leaveEvent(e)

    def _collapse_after_hover(self):
        if self._hover_open and not self.underMouse() and not self.panel.isVisible():
            self._hover_open = False
            if self.mode == "mini":
                self.card.hide()
                self.pill.show()
                self.reposition()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape and self.panel.isVisible():
            self.toggle_panel(False)
        else:
            super().keyPressEvent(e)

    def apply_transparency(self, on):
        for w in (self.card, self.panel, self.pill):
            w.setProperty("transparent", "true" if on else "false")
            w.style().unpolish(w)
            w.style().polish(w)

    # ---------- atualizações vindas do controlador ----------
    def set_track(self, track):
        title = track.get("title", "") if track else "Nada tocando"
        self.card.title.setText(title)
        self.card.channel.setText(track.get("channel", "") if track else "Abra a fila para buscar uma música")
        self.pill.title.setText(title)
        self.card.art.set_track(track.get("id") if track else None)
        dur = (track or {}).get("duration")
        self.card.t_dur.setText(fmt_time(dur) if dur else "0:00")

    def set_status(self, text):
        self.card.channel.setText(text)

    def set_playing(self, playing):
        name, tip = ("pause", "Pausar") if playing else ("play", "Tocar")
        self.card.b_play.setIcon(icons.icon(name, BG, 20))
        self.card.b_play.setToolTip(tip)
        self.pill.b_play.setIcon(icons.icon(name, BG, 16))

    def set_position(self, ms):
        if not self.card.seek.isSliderDown():
            self.card.seek.setValue(ms)
            self.card.t_pos.setText(fmt_time(ms / 1000))

    def set_duration(self, ms):
        self.card.seek.setRange(0, max(0, ms))
        if ms > 0:
            self.card.t_dur.setText(fmt_time(ms / 1000))

    def set_volume(self, v):
        self.card.vol.blockSignals(True)
        self.card.vol.setValue(v)
        self.card.vol.blockSignals(False)
        self.set_muted(v == 0)

    def set_muted(self, muted):
        self.card.b_vol.setIcon(icons.icon("mute" if muted else "volume", MUTED, 18))

    @staticmethod
    def _elide(label, text, width):
        return label.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, width)


# ---------------------------------------------------------------- aviso "Tocando agora"
class Toast(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.WindowTransparentForInput)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        frame = QFrame(self)
        frame.setObjectName("card")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(frame)
        lay = QHBoxLayout(frame)
        lay.setContentsMargins(10, 10, 16, 10)
        lay.setSpacing(12)
        self.art = Art(36, 8)
        lay.addWidget(self.art)
        col = QVBoxLayout()
        col.setSpacing(0)
        self.head = QLabel("TOCANDO AGORA")
        self.head.setStyleSheet(f"color: {MUTED}; font-size: 10px; letter-spacing: 1px;")
        self.text = ElideLabel()
        self.text.setStyleSheet("font-weight: 600; font-size: 13px;")
        self.text.setFixedWidth(280)
        col.addWidget(self.head)
        col.addWidget(self.text)
        lay.addLayout(col)
        self.anim = QPropertyAnimation(self, b"windowOpacity", self)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self._fade_out)

    def popup(self, text, head="TOCANDO AGORA", video_id=None, pixmap=None):
        self.head.setText(head)
        self.text.setText(text)
        self.art.set_track(video_id)
        if pixmap is not None:
            self.art.set_pixmap(pixmap)
        self.adjustSize()
        geo = QGuiApplication.primaryScreen().availableGeometry()
        self.move(geo.right() - self.width() - 24 + 1, geo.top() + 24)
        self.anim.stop()
        self.setWindowOpacity(0.0)
        self.show()
        self.anim.setDuration(180)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.start()
        self.timer.start(3200)

    def _fade_out(self):
        self.anim.stop()
        self.anim.setDuration(400)
        self.anim.setStartValue(self.windowOpacity())
        self.anim.setEndValue(0.0)
        try:
            self.anim.finished.disconnect()
        except (RuntimeError, TypeError):
            pass
        self.anim.finished.connect(self._hide_if_faded)
        self.anim.start()

    def _hide_if_faded(self):
        if self.windowOpacity() < 0.05:
            self.hide()
