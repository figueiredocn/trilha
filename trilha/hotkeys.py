"""Atalhos globais do Windows (funcionam com o jogo em primeiro plano).

Inclui as teclas de mídia do teclado (Play/Pause, Próxima, Anterior, Stop)
e os atalhos Ctrl+Alt. Usa RegisterHotKey, que não precisa de administrador.
"""
import sys
import threading

from PySide6.QtCore import QObject, Signal

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012

CA = MOD_CONTROL | MOD_ALT

# (ação, modificadores, tecla virtual, nome para exibir)
BINDINGS = [
    ("play_pause", 0, 0xB3, "Tecla de mídia Play/Pause"),
    ("next", 0, 0xB0, "Tecla de mídia Próxima"),
    ("prev", 0, 0xB1, "Tecla de mídia Anterior"),
    ("stop", 0, 0xB2, "Tecla de mídia Stop"),
    ("play_pause", CA, 0x20, "Ctrl+Alt+Espaço"),
    ("next", CA, 0x27, "Ctrl+Alt+→"),
    ("prev", CA, 0x25, "Ctrl+Alt+←"),
    ("vol_up", CA, 0x26, "Ctrl+Alt+↑"),
    ("vol_down", CA, 0x28, "Ctrl+Alt+↓"),
    ("toggle_window", CA, ord("M"), "Ctrl+Alt+M"),
    ("like", CA, ord("L"), "Ctrl+Alt+L"),
]


class HotkeyListener(QObject):
    triggered = Signal(str)
    failed = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._thread = None
        self._tid = None

    def start(self):
        if sys.platform != "win32":
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self._tid = kernel32.GetCurrentThreadId()

        failed = []
        ok_ids = []
        for i, (_action, mods, vk, label) in enumerate(BINDINGS, start=1):
            if user32.RegisterHotKey(None, i, mods | MOD_NOREPEAT, vk):
                ok_ids.append(i)
            else:
                failed.append(label)
        if failed:
            self.failed.emit(failed)

        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY:
                idx = int(msg.wParam)
                if 1 <= idx <= len(BINDINGS):
                    self.triggered.emit(BINDINGS[idx - 1][0])

        for i in ok_ids:
            user32.UnregisterHotKey(None, i)

    def stop(self):
        if sys.platform == "win32" and self._tid:
            import ctypes
            ctypes.windll.user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
