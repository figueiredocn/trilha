"""Controlador: liga interface, motor de áudio, atalhos, bandeja e dados salvos."""
import os
import sys

from PySide6.QtCore import QObject, QPoint, QTimer, QUrl
from PySide6.QtGui import QAction, QActionGroup, QDesktopServices, QPixmap
from PySide6.QtNetwork import QLocalServer, QLocalSocket, QNetworkAccessManager, QNetworkRequest
from PySide6.QtWidgets import QApplication, QInputDialog, QMenu, QMessageBox, QSystemTrayIcon

import time

from . import __version__, icons, updater
from . import youtube as yt
from .engine import Engine
from .hotkeys import HotkeyListener
from .storage import LIKED, Store, data_dir
from .tasks import TaskRunner
from .ui import PlayerWindow, Toast, stylesheet

INSTANCE_KEY = "TrilhaPlayer-" + (os.environ.get("USERNAME") or os.environ.get("USER") or "user")
HISTORY_MAX = 200


class Controller(QObject):
    def __init__(self, app, show=True):
        super().__init__()
        self.app = app
        self.store = Store()
        s = self.store.settings
        self.tasks = TaskRunner(self)
        self.engine = Engine(self.tasks, self)
        self.results = []
        self.current_playlist = None
        self._muted_from = None
        self._radio_loading = False
        self._radio_asked_for = None     # rádio antecipado: 1 busca por música
        self._art_cache = {}
        self._prepare_timer = QTimer(self)
        self._prepare_timer.setSingleShot(True)
        self._prepare_timer.setInterval(4000)   # espera 4 s: não pesa no início da música nem ao pular rápido
        self._prepare_timer.timeout.connect(self._prepare_next)

        app.setStyleSheet(stylesheet(s.get("opacity", 0.6)))
        self.win = PlayerWindow(self)
        self.toast = Toast()
        self.net = QNetworkAccessManager(self)

        # motor -> interface
        e = self.engine
        e.positionChanged.connect(self.win.set_position)
        e.positionChanged.connect(self._check_audio_prefetch)
        e.durationChanged.connect(self._on_duration)
        e.playingChanged.connect(self._on_playing)
        e.loadingChanged.connect(self._on_loading)
        e.ended.connect(self._on_ended)
        e.failed.connect(self._on_failed)

        # atalhos globais (teclas de mídia + Ctrl+Alt)
        self.hotkeys = HotkeyListener(self)
        self.hotkeys.triggered.connect(self.on_hotkey)
        self.hotkeys.failed.connect(self._on_hotkeys_failed)
        self.hotkeys.start()

        self._build_tray()

        # estado salvo
        self.set_volume(s.get("volume", 70), save=False)
        self.win.set_volume(s.get("volume", 70))
        self.win.apply_transparency(s.get("transparent", False))
        self.refresh_lists()
        cur = self.current_track()
        self.win.set_track(cur)
        if cur:
            self.engine.track = cur
            self._load_art(cur)
        self.win.set_mode(s.get("mode", "normal"))
        if show:
            self.win.show()
            self.win.reposition()
        else:
            self.win.reposition()

        # atualizações: confere sozinho no máximo 1x por dia, 10 s depois de abrir
        self.update_info = None
        if show and time.time() - s.get("last_update_check", 0) > 20 * 3600:
            QTimer.singleShot(10000, lambda: self.check_updates(manual=False))

        if not yt.runtime_available():
            self.win.panel.banner.setText(
                "Falta o Deno, que o YouTube exige para tocar. Instale com:  winget install DenoLand.Deno  "
                "(ou coloque o deno.exe na pasta do Trilha) e reabra o app.")
            self.win.panel.banner.show()

    # ------------------------------------------------------------ fila
    def current_track(self):
        q, i = self.store.queue, self.store.data["queue_index"]
        return q[i] if 0 <= i < len(q) else None

    def play_index(self, i):
        q = self.store.queue
        if not (0 <= i < len(q)):
            return
        self.store.data["queue_index"] = i
        t = q[i]
        self._push_history(t)
        self.store.save()
        self.win.set_track(t)
        self.win.set_position(0)
        self._load_art(t)
        self.engine.load(t)
        self.refresh_lists()
        if self.store.settings.get("toast", True):
            self.toast.popup(t["title"], video_id=t["id"], pixmap=self._art_cache.get(t["id"]))

    def play_now(self, track):
        q = self.store.queue
        i = self.store.data["queue_index"]
        if 0 <= i < len(q):
            q.insert(i + 1, track)
            self.play_index(i + 1)
        else:
            q.append(track)
            self.play_index(len(q) - 1)

    def enqueue(self, tracks, play_if_idle=True):
        if not tracks:
            return
        idle = not self.engine.is_playing and self.engine.phase in ("idle", "failed")
        start = len(self.store.queue)
        self.store.queue.extend(tracks)
        self.store.save()
        if play_if_idle and idle:
            self.play_index(start)
        else:
            self.refresh_lists()

    def next(self):
        i = self.store.data["queue_index"]
        if i + 1 < len(self.store.queue):
            self.play_index(i + 1)
        elif self.store.settings.get("radio", True) and self.current_track():
            self._extend_with_radio(play=True)
        else:
            self.engine.stop()

    def prev(self):
        if self.engine.position() > 5000:
            self.engine.seek(0)
            return
        i = self.store.data["queue_index"]
        if i > 0:
            self.play_index(i - 1)
        else:
            self.engine.seek(0)

    def toggle(self):
        if self.current_track() is None:
            if self.store.queue:
                self.play_index(0)
            else:
                self.toggle_panel(True)
            return
        if self.engine.track is None:
            self.engine.track = self.current_track()
        self.engine.toggle()

    def stop(self):
        self.engine.stop()

    def seek(self, ms):
        self.engine.seek(ms)

    def clear_queue(self):
        cur = self.current_track()
        self.store.data["queue"] = [cur] if cur else []
        self.store.data["queue_index"] = 0 if cur else -1
        self.store.save()
        self.refresh_lists()

    # ------------------------------------------------------------ troca rápida (pré-carregamento)
    AUDIO_PREFETCH_MAX = 15 * 60     # só pré-baixa músicas de até 15 min
    AUDIO_PREFETCH_LEAD = 45_000     # começa a baixar quando faltam 45 s

    def next_track(self):
        q, i = self.store.queue, self.store.data["queue_index"]
        return q[i + 1] if 0 <= i + 1 < len(q) else None

    def _prepare_next(self):
        s = self.store.settings
        cur = self.current_track()
        if not cur:
            return
        nxt = self.next_track()
        if nxt is None:
            # fim da fila: no modo rádio, busca as parecidas antes da música acabar
            if (s.get("radio", True) and s.get("radio_early", True)
                    and self._radio_asked_for != cur["id"]):
                self._radio_asked_for = cur["id"]
                self._extend_with_radio(play=False)
            return
        if s.get("preload_url", True):
            self.engine.prefetch_url(nxt)

    def _check_audio_prefetch(self, pos):
        if not self.store.settings.get("preload_audio", True):
            return
        dur = self.engine.player.duration()
        if dur <= 0 or dur - pos > self.AUDIO_PREFETCH_LEAD:
            return
        nxt = self.next_track()
        if nxt and nxt.get("duration") and nxt["duration"] <= self.AUDIO_PREFETCH_MAX:
            self.engine.prefetch_audio(nxt)

    PERF_HELP = {
        "preload_url": (
            "Pré-carregar a próxima música",
            "Ligado: enquanto uma música toca, o Trilha já prepara a próxima. "
            "A troca entre músicas cai para menos de 1 segundo e quase não usa internet.",
            "Desligado: cada música só começa a carregar quando a anterior termina. "
            "Pode haver alguns segundos de silêncio entre elas. "
            "Use só se a sua internet for muito instável."),
        "preload_audio": (
            "Baixar antes a próxima música",
            "Ligado: nos últimos 45 segundos de cada música, a próxima é baixada (3 a 10 MB) "
            "e toca na hora, mesmo se a internet oscilar. Vale para músicas de até 15 minutos. "
            "O cache usa no máximo 400 MB no disco.",
            "Desligado: economiza internet e espaço em disco. "
            "Se \"Pré-carregar a próxima música\" estiver ligado, a troca continua rápida."),
        "radio_early": (
            "Rádio sem pausa",
            "Ligado: no modo rádio, as músicas parecidas são buscadas enquanto a última "
            "música da fila ainda toca. Não há espera quando a fila acaba.",
            "Desligado: as músicas parecidas só são buscadas quando a fila acaba "
            "(alguns segundos de espera). Usa um pouco menos de internet."),
    }

    def _explain_perf(self):
        QMessageBox.information(
            self.win, "Troca rápida de música",
            "Estas opções diminuem a espera entre uma música e outra, na fila, nas playlists "
            "e no modo rádio. Já vêm ligadas.\n\n"
            "Se o seu PC ou a sua internet forem mais fracos, desligue \"Baixar antes a próxima\" "
            "primeiro (é a que mais usa internet). As outras duas são leves.")

    def set_perf(self, key, on):
        self.store.settings[key] = bool(on)
        self.store.save()
        title, txt_on, txt_off = self.PERF_HELP[key]
        box = QMessageBox(self.win)
        box.setWindowTitle("Trilha")
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(f"{title}: {'ATIVADO' if on else 'DESATIVADO'}")
        box.setInformativeText(txt_on if on else txt_off)
        self.win.activateWindow()
        box.exec()
        if on:
            self._prepare_timer.start()

    def _extend_with_radio(self, play=False):
        if self._radio_loading:
            return
        cur = self.current_track()
        if not cur:
            return
        self._radio_loading = True
        if play:
            self.win.set_status("Modo rádio: buscando músicas parecidas…")

        def ok(tracks):
            self._radio_loading = False
            seen = {t["id"] for t in self.store.queue[-50:]}
            new = [t for t in tracks if t["id"] not in seen][:20]
            if not new:
                if play:
                    self.win.set_track(self.current_track())
                return
            start = len(self.store.queue)
            self.store.queue.extend(new)
            self.store.save()
            if play:
                self.play_index(start)
            else:
                self.refresh_lists()

        def fail(err):
            self._radio_loading = False
            if play:
                self.win.set_track(self.current_track())
                self.notify("Modo rádio", f"Não consegui buscar músicas parecidas: {err}")

        self.tasks.run(yt.radio, cur["id"], ok=ok, fail=fail)

    def _push_history(self, t):
        h = [x for x in self.store.history if x["id"] != t["id"]]
        h.insert(0, t)
        self.store.data["history"] = h[:HISTORY_MAX]

    # ------------------------------------------------------------ busca / links
    def submit_search(self, text):
        text = text.strip()
        if not text:
            return
        if yt.is_link(text):
            self.win.panel.search.clear()
            self.win.set_status("Lendo link…")

            def ok(tracks):
                self.win.set_track(self.current_track())
                if not tracks:
                    self.notify("Link", "Nenhuma música encontrada nesse link.")
                    return
                self.enqueue(tracks)
                self.win.panel.show_tab("queue")
                if len(tracks) > 1:
                    self.notify("Playlist adicionada", f"{len(tracks)} músicas na fila.")

            self.tasks.run(yt.resolve_link, text, ok=ok,
                           fail=lambda e: (self.win.set_track(self.current_track()),
                                           self.notify("Link", f"Não consegui abrir: {e}")))
            return
        self.win.panel.show_tab("results")
        lst = self.win.panel.results
        lst.clear()
        lst.empty_text = f"Buscando “{text}”…"
        lst.viewport().update()

        def ok(tracks):
            self.results = tracks
            lst.empty_text = "Nada encontrado."
            lst.set_tracks(tracks)

        def fail(err):
            lst.empty_text = f"Erro na busca: {err}"
            lst.viewport().update()

        self.tasks.run(yt.search, text, ok=ok, fail=fail)

    # ------------------------------------------------------------ listas do painel
    def _list(self, kind):
        if kind == "results":
            return self.results
        if kind == "queue":
            return self.store.queue
        if kind == "playlist":
            return self.store.playlists.get(self.current_playlist, [])
        if kind == "history":
            return self.store.history
        return []

    def play_from_list(self, kind, i):
        lst = self._list(kind)
        if not (0 <= i < len(lst)):
            return
        if kind == "queue":
            self.play_index(i)
        elif kind == "playlist":
            self.play_playlist(self.current_playlist, start=i)
        else:
            self.play_now(dict(lst[i]))

    def show_track_menu(self, kind, i, pos):
        lst = self._list(kind)
        if not (0 <= i < len(lst)):
            return
        t = dict(lst[i])
        m = QMenu(self.win)
        if kind == "queue":
            m.addAction("Tocar", lambda: self.play_index(i))
            rm = m.addAction("Remover da fila", lambda: self.remove_from_queue(i))
            rm.setEnabled(i != self.store.data["queue_index"])
        elif kind == "playlist":
            m.addAction("Tocar a partir daqui", lambda: self.play_playlist(self.current_playlist, start=i))
            m.addAction("Adicionar à fila", lambda: self.enqueue([t], play_if_idle=False))
            m.addAction("Remover da playlist", lambda: self.remove_from_playlist(self.current_playlist, i))
        else:
            m.addAction("Tocar agora", lambda: self.play_now(t))
            m.addAction("Adicionar à fila", lambda: self.enqueue([t], play_if_idle=False))
        sub = m.addMenu("Adicionar à playlist")
        for name in self.store.playlists:
            if not (kind == "playlist" and name == self.current_playlist):
                sub.addAction(name, lambda n=name: self.add_to_playlist(n, t))
        sub.addSeparator()
        sub.addAction("Nova playlist…", lambda: self.new_playlist_dialog(t))
        m.addSeparator()
        m.addAction("Abrir no YouTube", lambda: QDesktopServices.openUrl(
            QUrl(f"https://www.youtube.com/watch?v={t['id']}")))
        m.exec(pos)

    def remove_from_queue(self, i):
        q = self.store.queue
        qi = self.store.data["queue_index"]
        if 0 <= i < len(q) and i != qi:
            q.pop(i)
            if i < qi:
                self.store.data["queue_index"] = qi - 1
            self.store.save()
            self.refresh_lists()

    # ------------------------------------------------------------ playlists (salvas no disco)
    def add_to_playlist(self, name, track):
        pl = self.store.playlists.setdefault(name, [])
        if any(x["id"] == track["id"] for x in pl):
            self.notify(name, "Essa música já está na playlist.")
            return
        pl.append(dict(track))
        self.store.save()
        self.refresh_lists()
        self.toast.popup(track["title"], head=f"SALVA EM {name.upper()}", video_id=track["id"],
                         pixmap=self._art_cache.get(track["id"]))

    def remove_from_playlist(self, name, i):
        pl = self.store.playlists.get(name, [])
        if 0 <= i < len(pl):
            pl.pop(i)
            self.store.save()
            self.refresh_lists()

    def _ask_name(self, title, default=""):
        self.win.activateWindow()
        name, ok = QInputDialog.getText(self.win, title, "Nome da playlist:", text=default)
        name = name.strip()
        if not ok or not name:
            return None
        if name in self.store.playlists:
            QMessageBox.information(self.win, "Trilha", "Já existe uma playlist com esse nome.")
            return None
        return name

    def new_playlist_dialog(self, track=None):
        name = self._ask_name("Nova playlist")
        if not name:
            return
        self.store.playlists[name] = [dict(track)] if isinstance(track, dict) else []
        self.store.save()
        self.current_playlist = name
        self.refresh_lists()

    def save_queue_as_playlist(self):
        if not self.store.queue:
            return
        name = self._ask_name("Salvar fila como playlist")
        if not name:
            return
        self.store.playlists[name] = [dict(t) for t in self.store.queue]
        self.store.save()
        self.current_playlist = name
        self.refresh_lists()
        self.win.panel.show_tab("playlists")

    def delete_playlist(self, name):
        if not name or name not in self.store.playlists:
            return
        if name == LIKED:
            QMessageBox.information(self.win, "Trilha", "A playlist Curtidas não pode ser excluída.")
            return
        r = QMessageBox.question(self.win, "Excluir playlist",
                                 f"Excluir a playlist “{name}”? As músicas dela serão removidas.")
        if r == QMessageBox.StandardButton.Yes:
            del self.store.playlists[name]
            self.store.save()
            self.current_playlist = None
            self.refresh_lists()

    def select_playlist(self, name):
        if name and name != self.current_playlist:
            self.current_playlist = name
            self.win.panel.playlist.set_tracks(self.store.playlists.get(name, []))

    def play_playlist(self, name, start=0):
        tracks = self.store.playlists.get(name or "", [])
        if not tracks:
            return
        self.store.data["queue"] = [dict(t) for t in tracks]
        self.store.data["queue_index"] = -1
        self.play_index(start)

    def like(self):
        t = self.current_track()
        if t:
            self.add_to_playlist(LIKED, t)

    # ------------------------------------------------------------ interface
    def refresh_lists(self):
        p = self.win.panel
        q = self.store.queue
        qi = self.store.data["queue_index"]
        p.queue.set_tracks(q, qi)
        rest = max(0, len(q) - qi - 1) if qi >= 0 else len(q)
        p.queue_info.setText(f"{len(q)} músicas · {rest} a seguir" if q else "")
        p.history.set_tracks(self.store.history)
        names = list(self.store.playlists)
        if self.current_playlist not in names:
            self.current_playlist = names[0] if names else None
        p.pl_combo.blockSignals(True)
        p.pl_combo.clear()
        p.pl_combo.addItems(names)
        if self.current_playlist:
            p.pl_combo.setCurrentText(self.current_playlist)
        p.pl_combo.blockSignals(False)
        p.playlist.set_tracks(self.store.playlists.get(self.current_playlist, []))
        self._prepare_timer.start()   # a fila pode ter mudado: prepara a próxima de novo

    def toggle_panel(self, force=None):
        self.win.toggle_panel(force)

    def open_menu(self, button):
        """Mesmo menu da bandeja, aberto pelo botão "⋯" do player."""
        self.win.activateWindow()
        pos = button.mapToGlobal(button.rect().topLeft())
        hint = self.tray_menu.sizeHint()
        self.tray_menu.exec(pos - QPoint(hint.width() - button.width(), hint.height() + 4))

    def set_mode(self, mode):
        self.store.settings["mode"] = mode
        self.store.save()
        self.win.set_mode(mode)
        self.act_mini.setChecked(mode == "mini")

    def set_radio(self, on):
        self.store.settings["radio"] = bool(on)
        self.store.save()

    def set_volume(self, v, save=True):
        v = max(0, min(100, int(v)))
        self.engine.set_volume(v)
        self.store.settings["volume"] = v
        self.win.set_muted(v == 0)
        if save:
            self._save_later()

    def change_volume(self, delta):
        v = self.store.settings.get("volume", 70) + delta
        self.set_volume(v)
        self.win.set_volume(max(0, min(100, v)))

    def toggle_mute(self):
        v = self.store.settings.get("volume", 70)
        if v > 0:
            self._muted_from = v
            self.set_volume(0)
            self.win.set_volume(0)
        else:
            back = self._muted_from or 60
            self.set_volume(back)
            self.win.set_volume(back)

    def _save_later(self):
        if not hasattr(self, "_save_timer"):
            self._save_timer = QTimer(self)
            self._save_timer.setSingleShot(True)
            self._save_timer.setInterval(800)
            self._save_timer.timeout.connect(self.store.save)
        self._save_timer.start()

    def set_transparent(self, on):
        self.store.settings["transparent"] = bool(on)
        self.store.save()
        self.win.apply_transparency(on)

    def set_opacity(self, value):
        self.store.settings["opacity"] = value
        self.store.save()
        self.app.setStyleSheet(stylesheet(value))
        self.win.apply_transparency(self.store.settings.get("transparent", False))

    def set_toast(self, on):
        self.store.settings["toast"] = bool(on)
        self.store.save()

    def toggle_window(self):
        if self.win.isVisible():
            self.win.hide()
        else:
            self.win.show()
            self.win.reposition()

    def notify(self, title, text):
        if QSystemTrayIcon.supportsMessages():
            self.tray.showMessage(title, text, icons.app_icon(), 4000)

    # ------------------------------------------------------------ capa (miniatura)
    def _load_art(self, t):
        vid = t["id"]
        if vid in self._art_cache:
            self.win.card.art.set_pixmap(self._art_cache[vid])
            return
        req = QNetworkRequest(QUrl(f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg"))
        reply = self.net.get(req)

        def done():
            data = reply.readAll()
            reply.deleteLater()
            pm = QPixmap()
            if pm.loadFromData(bytes(data)):
                self._art_cache[vid] = pm
                cur = self.current_track()
                if cur and cur["id"] == vid:
                    self.win.card.art.set_pixmap(pm)
                    if self.toast.isVisible():
                        self.toast.art.set_pixmap(pm)

        reply.finished.connect(done)

    # ------------------------------------------------------------ eventos do motor
    def _on_duration(self, ms):
        self.win.set_duration(ms)

    def _on_playing(self, playing):
        self.win.set_playing(playing)
        self.act_play.setText("Pausar" if playing else "Tocar")

    def _on_loading(self, loading):
        if loading:
            self.win.set_status("Carregando…")
        else:
            t = self.current_track()
            self.win.set_status(t.get("channel", "") if t else "")

    def _on_ended(self):
        self.next()

    def _on_failed(self, msg):
        t = self.current_track()
        self.win.set_status("Não foi possível tocar esta música")
        self.notify("Erro ao tocar", f"{t['title'] if t else ''}\n{msg}")
        # pula para a próxima depois de um instante
        QTimer.singleShot(2500, self.next)

    # ------------------------------------------------------------ atalhos
    def on_hotkey(self, action):
        {
            "play_pause": self.toggle,
            "next": self.next,
            "prev": self.prev,
            "stop": self.stop,
            "vol_up": lambda: self.change_volume(+5),
            "vol_down": lambda: self.change_volume(-5),
            "toggle_window": self.toggle_window,
            "like": self.like,
        }.get(action, lambda: None)()

    def _on_hotkeys_failed(self, labels):
        self.notify("Alguns atalhos já estão em uso",
                    "Outro programa já usa: " + ", ".join(labels))

    # ------------------------------------------------------------ bandeja
    def _build_tray(self):
        s = self.store.settings
        self.tray = QSystemTrayIcon(icons.app_icon(), self)
        self.tray.setToolTip("Trilha — música do YouTube")
        m = QMenu()
        head = m.addAction(f"Trilha {__version__}")
        head.setEnabled(False)
        m.addSeparator()
        self.act_play = m.addAction("Tocar", self.toggle)
        m.addAction("Próxima", self.next)
        m.addAction("Anterior", self.prev)
        m.addSeparator()
        m.addAction("Mostrar / esconder player", self.toggle_window)
        m.addAction("Abrir fila e busca", lambda: (self.win.show(), self.toggle_panel(True)))
        self.act_mini = m.addAction("Modo mínimo")
        self.act_mini.setCheckable(True)
        self.act_mini.setChecked(s.get("mode") == "mini")
        self.act_mini.toggled.connect(lambda on: self.set_mode("mini" if on else "normal"))
        act_tr = m.addAction("Fundo transparente")
        act_tr.setCheckable(True)
        act_tr.setChecked(s.get("transparent", False))
        act_tr.toggled.connect(self.set_transparent)
        op = m.addMenu("Transparência")
        grp = QActionGroup(op)
        for label, val in (("Leve", 0.8), ("Média", 0.6), ("Forte", 0.4)):
            a = QAction(label, op, checkable=True)
            a.setChecked(abs(s.get("opacity", 0.6) - val) < 0.01)
            a.triggered.connect(lambda _=False, v=val: self.set_opacity(v))
            grp.addAction(a)
            op.addAction(a)
        perf = m.addMenu("Troca rápida de música")
        for key, label in (("preload_url", "Pré-carregar a próxima música"),
                           ("preload_audio", "Baixar antes a próxima (até 15 min)"),
                           ("radio_early", "Rádio sem pausa")):
            a = perf.addAction(label)
            a.setCheckable(True)
            a.setChecked(s.get(key, True))
            a.setToolTip(self.PERF_HELP[key][1])
            a.toggled.connect(lambda on, k=key: self.set_perf(k, on))
        perf.addSeparator()
        perf.addAction("O que é isso?", self._explain_perf)
        act_toast = m.addAction("Aviso ao trocar de música")
        act_toast.setCheckable(True)
        act_toast.setChecked(s.get("toast", True))
        act_toast.toggled.connect(self.set_toast)
        m.addSeparator()
        self.act_update = m.addAction("Verificar atualizações", lambda: self.check_updates(manual=True))
        m.addAction("Abrir pasta de dados", lambda: QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(data_dir()))))
        m.addSeparator()
        m.addAction("Sair", self.quit)
        self.tray_menu = m
        self.tray.setContextMenu(m)
        self.tray.activated.connect(self._tray_activated)
        self.tray.messageClicked.connect(self._message_clicked)
        self.tray.show()

    def _tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle_window()

    # ------------------------------------------------------------ atualizações (GitHub Releases)
    def check_updates(self, manual=False):
        self.act_update.setEnabled(False)
        self.act_update.setText("Verificando atualizações…")

        def done(info):
            self.store.settings["last_update_check"] = time.time()
            self.store.save()
            self._reset_update_action()
            if info is None:
                if manual:
                    QMessageBox.information(self.win, "Trilha", f"Você já está na versão mais nova ({__version__}).")
                return
            self.update_info = info
            self.act_update.setText(f"Atualizar para a versão {info['version']}")
            if manual:
                self.ask_update()
            elif self.store.settings.get("skip_version") != info["version"]:
                self.notify("Nova versão do Trilha", f"Versão {info['version']} disponível. Clique para atualizar.")

        def fail(err):
            self._reset_update_action()
            if manual:
                QMessageBox.warning(self.win, "Trilha",
                                    "Não consegui verificar atualizações agora.\n"
                                    "Confira sua internet e tente de novo mais tarde.\n\n"
                                    f"Detalhe: {err}")

        self.tasks.run(updater.check, ok=done, fail=fail)

    def _reset_update_action(self):
        self.act_update.setEnabled(True)
        if self.update_info:
            self.act_update.setText(f"Atualizar para a versão {self.update_info['version']}")
        else:
            self.act_update.setText("Verificar atualizações")
        try:
            self.act_update.triggered.disconnect()
        except (RuntimeError, TypeError):
            pass
        if self.update_info:
            self.act_update.triggered.connect(self.ask_update)
        else:
            self.act_update.triggered.connect(lambda: self.check_updates(manual=True))

    def _log_error(self, where, err):
        import traceback
        try:
            with open(data_dir() / "erro.log", "a", encoding="utf-8") as f:
                f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {where}: {err!r}\n")
                if isinstance(err, BaseException):
                    f.write("".join(traceback.format_exception(err)) + "\n")
        except OSError:
            pass

    def _message_clicked(self):
        if self.update_info:
            self.ask_update()

    def ask_update(self):
        info = self.update_info
        if not info:
            return
        notes = info["notes"][:900] or "Sem notas."
        box = QMessageBox(self.win)
        box.setWindowTitle("Atualizar o Trilha")
        box.setText(f"Versão {info['version']} disponível (você tem a {__version__}).")
        box.setInformativeText("Novidades:\n" + notes)
        b_now = box.addButton("Atualizar agora", QMessageBox.ButtonRole.AcceptRole)
        b_skip = box.addButton("Pular esta versão", QMessageBox.ButtonRole.DestructiveRole)
        box.addButton("Depois", QMessageBox.ButtonRole.RejectRole)
        self.win.activateWindow()
        box.exec()
        if box.clickedButton() is b_skip:
            self.store.settings["skip_version"] = info["version"]
            self.store.save()
            return
        if box.clickedButton() is not b_now:
            return
        if not info.get("url"):
            QDesktopServices.openUrl(QUrl(info["page"]))
            return
        self.act_update.setEnabled(False)
        self.act_update.setText("Baixando atualização…")
        self.notify("Trilha", "Baixando a atualização. O app vai reiniciar sozinho.")

        def ok(path):
            try:
                self.store.save()
                updater.run_installer(path)
                self.quit()
            except Exception as e:  # noqa: BLE001
                self._log_error("iniciar instalador", e)
                QMessageBox.warning(self.win, "Trilha",
                                    f"Não consegui iniciar o instalador:\n{e}\n\n"
                                    f"O instalador foi salvo em:\n{path}\nVocê pode abri-lo manualmente.")
                self._reset_update_action()

        def fail(err):
            self._log_error("baixar atualização", err)
            self._reset_update_action()
            QMessageBox.warning(self.win, "Trilha", f"Falha ao baixar a atualização:\n{err}")

        self.tasks.run(updater.download, info, ok=ok, fail=fail)

    def quit(self):
        try:
            self.store.save()
        finally:
            self.hotkeys.stop()
            self.engine.stop()
            self.tray.hide()
            self.app.quit()


def _already_running():
    sock = QLocalSocket()
    sock.connectToServer(INSTANCE_KEY)
    if sock.waitForConnected(300):
        sock.write(b"show")
        sock.flush()
        sock.waitForBytesWritten(300)
        sock.disconnectFromServer()
        return True
    return False


def _create_mutex():
    """Mutex nomeado: o instalador usa para saber se o Trilha está aberto."""
    if sys.platform == "win32":
        import ctypes
        return ctypes.windll.kernel32.CreateMutexW(None, False, "TrilhaAppMutex")
    return None


def run():
    app = QApplication(sys.argv)
    app.setApplicationName("Trilha")
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(icons.app_icon())

    if _already_running():
        return 0

    QLocalServer.removeServer(INSTANCE_KEY)
    server = QLocalServer()
    server.listen(INSTANCE_KEY)

    app.setProperty("trilha_mutex", _create_mutex())  # mantém o mutex vivo até o app fechar
    minimized = "--minimized" in sys.argv
    ctrl = Controller(app, show=not minimized)
    if minimized:
        QTimer.singleShot(1500, lambda: ctrl.notify(
            "Trilha", "Rodando na bandeja. Use as teclas de mídia ou Ctrl+Alt+M para mostrar."))

    def on_conn():
        c = server.nextPendingConnection()
        if c:
            c.readyRead.connect(lambda: (ctrl.win.show(), ctrl.win.reposition()))

    server.newConnection.connect(on_conn)
    app.aboutToQuit.connect(ctrl.store.save)
    return app.exec()
