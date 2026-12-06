"""Persistência local: playlists, fila, histórico e configurações.

Tudo fica em %APPDATA%\\Trilha\\dados.json (no Windows). O arquivo é gravado de
forma atômica (arquivo temporário + replace) e mantém um backup .bak, então as
playlists não se perdem se o app fechar no meio de uma gravação.
"""
import copy
import json
import os
import sys
from pathlib import Path

LIKED = "Curtidas"

DEFAULT = {
    "version": 1,
    "settings": {
        "volume": 70,
        "transparent": False,
        "opacity": 0.6,
        "radio": True,
        "mode": "normal",        # normal | mini
        "toast": True,
        "preload_url": True,     # troca rápida: pré-resolve o endereço da próxima
        "preload_audio": True,   # troca rápida: pré-baixa a próxima (até 15 min)
        "radio_early": True,     # rádio busca as parecidas antes da fila acabar
    },
    "queue": [],
    "queue_index": -1,
    "playlists": {LIKED: []},
    "history": [],
}


def app_dir() -> Path:
    """Pasta do programa (ao lado do .exe quando empacotado)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home() / ".config")
    p = Path(base) / "Trilha"
    p.mkdir(parents=True, exist_ok=True)
    return p


def cache_dir() -> Path:
    p = data_dir() / "cache"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _merge(default, loaded):
    """Completa chaves que faltam (útil quando versões novas adicionam opções)."""
    out = copy.deepcopy(default)
    if isinstance(loaded, dict):
        for k, v in loaded.items():
            if k in out and isinstance(out[k], dict) and isinstance(v, dict) and k == "settings":
                out[k].update(v)
            else:
                out[k] = v
    return out


class Store:
    def __init__(self, path: Path | None = None):
        self.path = path or (data_dir() / "dados.json")
        self.data = self._load()

    def _load(self):
        for candidate in (self.path, self.path.with_suffix(".json.bak")):
            try:
                with open(candidate, "r", encoding="utf-8") as f:
                    data = _merge(DEFAULT, json.load(f))
                    data["playlists"].setdefault(LIKED, [])
                    return data
            except FileNotFoundError:
                continue
            except (json.JSONDecodeError, OSError):
                continue
        return copy.deepcopy(DEFAULT)

    def save(self):
        tmp = self.path.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        if self.path.exists():
            try:
                os.replace(self.path, self.path.with_suffix(".json.bak"))
            except OSError:
                pass
        os.replace(tmp, self.path)

    # atalhos
    @property
    def settings(self):
        return self.data["settings"]

    @property
    def queue(self):
        return self.data["queue"]

    @property
    def playlists(self):
        return self.data["playlists"]

    @property
    def history(self):
        return self.data["history"]
