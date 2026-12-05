"""Autoteste usado pelo build automático (GitHub Actions) e pelo diagnóstico.

Trilha.exe --selftest <arquivo.log>
Verifica: módulos do Qt (incluindo QtMultimedia), interface, dados salvos, runtime JS,
busca no YouTube, endereço do stream e se o áudio começa a tocar.
Código de saída 0 = app íntegro (as partes de rede são informativas: o YouTube
às vezes bloqueia servidores de build).
"""
import os
import sys
import tempfile
import time
import traceback


def run(log_path):
    lines = []

    def log(msg):
        lines.append(msg)
        with open(log_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    os.environ["APPDATA"] = tempfile.mkdtemp(prefix="trilha-selftest-")
    code = 1
    try:
        from PySide6 import __version__ as qtver
        from PySide6.QtCore import QTimer
        from PySide6.QtMultimedia import QMediaDevices
        from PySide6.QtWidgets import QApplication

        from . import __version__
        from . import youtube as yt
        from .app import Controller

        log(f"Trilha {__version__} | PySide6 {qtver} | Python {sys.version.split()[0]}")
        app = QApplication.instance() or QApplication(sys.argv)
        log(f"Saídas de áudio: {len(QMediaDevices.audioOutputs())}")
        ctrl = Controller(app, show=False)
        log("OK interface e controlador criados")
        ctrl.store.playlists["Teste"] = [{"id": "x", "title": "t", "channel": "", "duration": 1}]
        ctrl.store.save()
        from .storage import Store
        assert "Teste" in Store().playlists
        log("OK playlists salvas e relidas do disco")
        log(f"Runtime JS encontrado: {yt.runtime_available()}")
        code = 0

        try:
            res = yt.search("lofi hip hop", 3)
            log(f"REDE busca: {len(res)} resultados -> {res[0]['title'] if res else '-'}")
            if res:
                url = yt.stream_url(res[0]["id"])
                log(f"REDE stream: OK ({url[:60]}...)")
                state = {"playing": False}
                ctrl.engine.playingChanged.connect(lambda p: state.update(playing=p or state["playing"]))
                ctrl.engine.failed.connect(lambda m: log(f"AUDIO falhou: {m}"))
                ctrl.engine.load(res[0])
                t0 = time.time()
                while time.time() - t0 < 25 and not state["playing"]:
                    app.processEvents()
                    time.sleep(0.05)
                pos = ctrl.engine.position()
                log(f"AUDIO tocando: {state['playing']} (posição {pos} ms, fase {ctrl.engine.phase})")
                ctrl.engine.stop()
        except Exception as e:  # noqa: BLE001
            log(f"REDE aviso: {e}")
        QTimer.singleShot(0, app.quit)
        ctrl.hotkeys.stop()
    except Exception:  # noqa: BLE001
        log("ERRO\n" + traceback.format_exc())
        code = 1
    log(f"RESULTADO: {'SUCESSO' if code == 0 else 'FALHA'}")
    return code
