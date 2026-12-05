"""Motor de áudio: QMediaPlayer (FFmpeg) tocando o stream de áudio do YouTube.

Fluxo: cache local -> stream direto -> (se falhar) baixa só o áudio e toca do cache.
"""
from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer

from . import youtube as yt

MS = QMediaPlayer.MediaStatus
PS = QMediaPlayer.PlaybackState


class Engine(QObject):
    positionChanged = Signal(int)
    durationChanged = Signal(int)
    playingChanged = Signal(bool)
    loadingChanged = Signal(bool)
    ended = Signal()
    failed = Signal(str)

    def __init__(self, tasks, parent=None):
        super().__init__(parent)
        self.tasks = tasks
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.player.positionChanged.connect(lambda v: self.positionChanged.emit(int(v)))
        self.player.durationChanged.connect(lambda v: self.durationChanged.emit(int(v)))
        self.player.playbackStateChanged.connect(
            lambda st: self.playingChanged.emit(st == PS.PlayingState))
        self.player.mediaStatusChanged.connect(self._on_status)
        self.player.errorOccurred.connect(self._on_error)
        self.track = None
        self.phase = "idle"   # idle | resolving | stream | downloading | local | failed
        self._req = 0

    # ---------- carregar ----------
    def load(self, track):
        self._req += 1
        req = self._req
        self.track = track
        self.player.stop()
        cached = yt.cached_file(track["id"])
        if cached:
            self.phase = "local"
            self._set_source(QUrl.fromLocalFile(cached), req)
            return
        self.phase = "resolving"
        self.loadingChanged.emit(True)
        self.tasks.run(
            yt.stream_url, track["id"],
            ok=lambda url, r=req: self._on_resolved(url, r),
            fail=lambda e, r=req: self._download(r),
        )

    def _on_resolved(self, url, req):
        if req != self._req:
            return
        self.phase = "stream"
        self._set_source(QUrl(url), req)

    def _set_source(self, qurl, req):
        if req != self._req:
            return
        self.player.setSource(qurl)
        self.player.play()

    def _download(self, req):
        if req != self._req or not self.track:
            return
        self.phase = "downloading"
        self.loadingChanged.emit(True)
        self.tasks.run(
            yt.download_audio, self.track["id"],
            ok=lambda path, r=req: self._on_downloaded(path, r),
            fail=lambda e, r=req: self._fail(str(e), r),
        )

    def _on_downloaded(self, path, req):
        if req != self._req:
            return
        self.phase = "local"
        self._set_source(QUrl.fromLocalFile(path), req)

    def _fail(self, msg, req):
        if req != self._req or self.phase == "failed":
            return
        self.phase = "failed"
        self.loadingChanged.emit(False)
        self.failed.emit(msg)

    # ---------- eventos do player ----------
    def _on_status(self, status):
        if status in (MS.LoadedMedia, MS.BufferedMedia):
            self.loadingChanged.emit(False)
        elif status == MS.EndOfMedia:
            self.ended.emit()
        elif status == MS.InvalidMedia:
            self._handle_error("Mídia inválida")

    def _on_error(self, error, message):
        if error != QMediaPlayer.Error.NoError:
            self._handle_error(message)

    def _handle_error(self, message):
        if self.phase == "stream":
            # stream falhou ou expirou: tenta baixar só o áudio
            self._download(self._req)
        elif self.phase == "local":
            self._fail(message or "Não foi possível tocar", self._req)

    # ---------- controles ----------
    @property
    def is_playing(self):
        return self.player.playbackState() == PS.PlayingState

    def toggle(self):
        if self.track is None:
            return
        if self.phase in ("idle", "failed"):
            self.load(self.track)
        elif self.is_playing:
            self.player.pause()
        else:
            self.player.play()

    def stop(self):
        self.player.stop()

    def seek(self, ms):
        self.player.setPosition(int(ms))

    def position(self):
        return self.player.position()

    def set_volume(self, value):
        v = max(0, min(100, int(value))) / 100
        self.audio.setVolume(v * v)   # curva mais natural ao ouvido
