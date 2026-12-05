"""Verificação de atualizações pelas Releases do GitHub.

Cada versão publicada no GitHub tem um instalador "Trilha-X.Y.Z-Setup.exe".
O app consulta a última release, compara com a versão atual e, se o usuário aceitar,
baixa o instalador e o executa em modo silencioso (ele fecha e reabre o Trilha sozinho).
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

from . import __version__

REPO = "figueiredocn/trilha"
API_LATEST = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{REPO}/releases"
UA = f"Trilha/{__version__} (+https://github.com/{REPO})"


def parse_version(text):
    nums = re.findall(r"\d+", text or "")
    return tuple(int(n) for n in nums[:3]) + (0,) * (3 - len(nums[:3]))


def is_newer(remote, local=__version__):
    return parse_version(remote) > parse_version(local)


def check():
    """Retorna dict com a nova versão, ou None se já estiver atualizado. Bloqueante."""
    req = urllib.request.Request(API_LATEST, headers={
        "User-Agent": UA, "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:      # ainda não há nenhuma versão publicada
            return None
        raise
    tag = data.get("tag_name", "")
    if not is_newer(tag):
        return None
    asset = next((a for a in data.get("assets", [])
                  if a.get("name", "").lower().endswith("-setup.exe")), None)
    return {
        "version": tag.lstrip("vV"),
        "notes": (data.get("body") or "").strip(),
        "page": data.get("html_url") or RELEASES_PAGE,
        "url": asset["browser_download_url"] if asset else None,
        "size": asset.get("size", 0) if asset else 0,
        "name": asset["name"] if asset else None,
    }


def download(info, progress=None):
    """Baixa o instalador para a pasta temporária. Bloqueante. Retorna o caminho."""
    dest = os.path.join(tempfile.gettempdir(), info["name"] or f"Trilha-{info['version']}-Setup.exe")
    req = urllib.request.Request(info["url"], headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r, open(dest + ".part", "wb") as f:
        total = int(r.headers.get("Content-Length") or info.get("size") or 0)
        done = 0
        while True:
            chunk = r.read(256 * 1024)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            if progress and total:
                progress(int(done * 100 / total))
    os.replace(dest + ".part", dest)
    return dest


def run_installer(path):
    """Executa o instalador em silêncio depois que o app fechar (o instalador reabre o Trilha)."""
    if sys.platform != "win32":
        raise RuntimeError("Atualização automática só no Windows")
    cmd = f'ping -n 3 127.0.0.1 >nul & start "" "{path}" /SILENT /SP- /NOCANCEL /SUPPRESSMSGBOXES'
    subprocess.Popen(["cmd", "/c", cmd], creationflags=0x08000000)  # CREATE_NO_WINDOW
