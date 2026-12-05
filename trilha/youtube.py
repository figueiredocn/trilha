"""Tudo que fala com o YouTube (via yt-dlp). Nenhuma janela de navegador é aberta.

Funções bloqueantes: sempre chame pelo TaskRunner (thread separada).
"""
import glob
import os
import shutil
import sys

from yt_dlp import YoutubeDL

from .storage import app_dir, cache_dir

CACHE_LIMIT_MB = 400
AUDIO_FORMAT = "bestaudio[ext=m4a]/bestaudio/best"


def _runtimes():
    """O YouTube exige um runtime JavaScript (Deno ou Node 22+) para o yt-dlp.
    Procura primeiro ao lado do programa, depois no PATH."""
    found = {}
    for name in ("deno", "node"):
        exe = name + (".exe" if sys.platform == "win32" else "")
        local = app_dir() / exe
        path = str(local) if local.is_file() else shutil.which(name)
        if path:
            found[name] = {"path": path}
    return found


def runtime_available() -> bool:
    return bool(_runtimes())


def _ydl(**extra):
    opts = {"quiet": True, "no_warnings": True, "noprogress": True, "socket_timeout": 15}
    rt = _runtimes()
    if rt:
        opts["js_runtimes"] = rt
    opts.update(extra)
    return YoutubeDL(opts)


def _track(e):
    vid = e.get("id")
    if not vid:
        return None
    dur = e.get("duration")
    return {
        "id": vid,
        "title": e.get("title") or vid,
        "channel": e.get("channel") or e.get("uploader") or "",
        "duration": int(dur) if dur else None,
    }


def _entries(info):
    out = []
    for e in info.get("entries") or []:
        if not e:
            continue
        t = _track(e)
        if t:
            out.append(t)
    return out


def search(query: str, n: int = 15):
    with _ydl(extract_flat=True) as y:
        info = y.extract_info(f"ytsearch{n}:{query}", download=False)
    return _entries(info)


def is_link(text: str) -> bool:
    t = text.strip().lower()
    return "youtube.com/" in t or "youtu.be/" in t


def resolve_link(url: str):
    """Link de vídeo -> [faixa]; link de playlist -> [faixas]."""
    with _ydl(extract_flat="in_playlist", playlistend=200) as y:
        info = y.extract_info(url.strip(), download=False)
    if info.get("_type") == "playlist" or info.get("entries"):
        return _entries(info)
    t = _track(info)
    return [t] if t else []


def radio(video_id: str, limit: int = 30):
    """Mix automático do YouTube (playlist RD<id>) = músicas parecidas."""
    url = f"https://www.youtube.com/watch?v={video_id}&list=RD{video_id}"
    with _ydl(extract_flat="in_playlist", playlistend=limit) as y:
        info = y.extract_info(url, download=False)
    return [t for t in _entries(info) if t["id"] != video_id]


def stream_url(video_id: str) -> str:
    """Endereço direto do áudio (sem baixar nada)."""
    with _ydl(format=AUDIO_FORMAT, noplaylist=True) as y:
        info = y.extract_info(f"https://www.youtube.com/watch?v={video_id}", download=False)
    return info["url"]


def cached_file(video_id: str):
    for p in glob.glob(str(cache_dir() / f"{glob.escape(video_id)}.*")):
        if not p.endswith((".part", ".ytdl", ".tmp")):
            return p
    return None


def download_audio(video_id: str) -> str:
    """Plano B: se o stream falhar, baixa só o áudio para o cache e toca local."""
    out = str(cache_dir() / "%(id)s.%(ext)s")
    with _ydl(format=AUDIO_FORMAT, noplaylist=True, outtmpl=out) as y:
        y.download([f"https://www.youtube.com/watch?v={video_id}"])
    path = cached_file(video_id)
    if not path:
        raise RuntimeError("Download do áudio falhou")
    prune_cache()
    return path


def prune_cache(limit_mb: int = CACHE_LIMIT_MB):
    files = [os.path.join(cache_dir(), f) for f in os.listdir(cache_dir())]
    files = [f for f in files if os.path.isfile(f)]
    files.sort(key=os.path.getmtime)
    total = sum(os.path.getsize(f) for f in files)
    limit = limit_mb * 1024 * 1024
    while files and total > limit:
        f = files.pop(0)
        try:
            total -= os.path.getsize(f)
            os.remove(f)
        except OSError:
            pass


def fmt_time(seconds):
    if seconds is None:
        return "—"
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"
