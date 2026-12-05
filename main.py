import os
import sys
import traceback
from pathlib import Path


def _log_crash():
    """Se o app quebrar ao abrir, grava o erro e mostra uma janela (em vez de fechar em silêncio)."""
    text = traceback.format_exc()
    base = Path(os.environ.get("APPDATA") or Path.home()) / "Trilha"
    try:
        base.mkdir(parents=True, exist_ok=True)
        (base / "erro.log").write_text(text, encoding="utf-8")
    except OSError:
        pass
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(
            None, f"O Trilha não conseguiu abrir.\n\n{text[-1500:]}\n\nDetalhes em {base / 'erro.log'}",
            "Trilha — erro", 0x10)
    else:
        print(text, file=sys.stderr)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        from trilha.selftest import run as selftest
        i = sys.argv.index("--selftest")
        log = sys.argv[i + 1] if len(sys.argv) > i + 1 else "selftest.log"
        os._exit(selftest(log))
    try:
        from trilha.app import run
        sys.exit(run())
    except SystemExit:
        raise
    except Exception:  # noqa: BLE001
        _log_crash()
        sys.exit(1)
