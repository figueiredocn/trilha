"""Roda funções lentas (yt-dlp) em segundo plano e devolve o resultado na thread da interface."""
import threading

from PySide6.QtCore import QObject, Signal


class TaskRunner(QObject):
    _done = Signal(int, object, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._callbacks = {}
        self._next = 0
        self._done.connect(self._dispatch)

    def run(self, fn, *args, ok=None, fail=None):
        self._next += 1
        token = self._next
        self._callbacks[token] = (ok, fail)

        def work():
            try:
                result = fn(*args)
                self._done.emit(token, result, None)
            except Exception as exc:  # noqa: BLE001
                self._done.emit(token, None, exc)

        threading.Thread(target=work, daemon=True).start()
        return token

    def _dispatch(self, token, result, error):
        ok, fail = self._callbacks.pop(token, (None, None))
        if error is None:
            if ok:
                ok(result)
        elif fail:
            fail(error)
