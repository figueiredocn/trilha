"""Verificação de atualizações pelas Releases do GitHub.

Cada versão publicada no GitHub tem um instalador "Trilha-X.Y.Z-Setup.exe".
O app consulta a última release, compara com a versão atual e, se o usuário aceitar,
baixa o instalador e o executa em modo silencioso (ele fecha e reabre o Trilha sozinho).
"""
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request

from . import __version__

REPO = "figueiredocn/trilha"
RELEASES_PAGE = f"https://github.com/{REPO}/releases"
UA = f"Trilha/{__version__} (+https://github.com/{REPO})"


def parse_version(text):
    nums = re.findall(r"\d+", text or "")
    return tuple(int(n) for n in nums[:3]) + (0,) * (3 - len(nums[:3]))


def is_newer(remote, local=__version__):
    return parse_version(remote) > parse_version(local)


def _get(url, method="GET", timeout=15):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
    return urllib.request.urlopen(req, timeout=timeout)


def _latest_tag():
    """Descobre a última versão pelo redirecionamento de /releases/latest
    (página pública: não usa a API do GitHub, que limita 60 consultas/hora por IP)."""
    try:
        with _get(f"{RELEASES_PAGE}/latest", method="HEAD") as r:
            final = r.geturl()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    m = re.search(r"/releases/tag/([^/?#]+)", final)
    return m.group(1) if m else None


def _notes(tag, version):
    """Novidades da versão, lidas do CHANGELOG.md daquela tag."""
    try:
        with _get(f"https://raw.githubusercontent.com/{REPO}/{tag}/CHANGELOG.md", timeout=10) as r:
            text = r.read().decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return ""
    m = re.search(rf"^## \[?{re.escape(version)}\]?.*?\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1).strip() if m else ""


def check():
    """Retorna dict com a nova versão, ou None se já estiver atualizado. Bloqueante."""
    tag = _latest_tag()
    if not tag or not is_newer(tag):
        return None
    version = tag.lstrip("vV")
    name = f"Trilha-{version}-Setup.exe"
    return {
        "version": version,
        "notes": _notes(tag, version),
        "page": f"{RELEASES_PAGE}/tag/{tag}",
        "url": f"https://github.com/{REPO}/releases/download/{tag}/{name}",
        "size": 0,
        "name": name,
    }


def download(info, progress=None):
    """Baixa o instalador para a pasta temporária. Bloqueante. Retorna o caminho."""
    folder = os.path.join(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir(), "Trilha", "updates")
    os.makedirs(folder, exist_ok=True)
    dest = os.path.join(folder, info["name"] or f"Trilha-{info['version']}-Setup.exe")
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
    """Abre o instalador em modo silencioso (ele espera o Trilha fechar e o reabre no fim).

    Usa ShellExecute direto, sem cmd.exe: funciona com qualquer pasta atual e também
    quando o Trilha foi instalado "para todos" (aí o Windows pede permissão).
    """
    if sys.platform != "win32":
        raise RuntimeError("Atualização automática só no Windows")
    import ctypes
    path = os.path.abspath(path)
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    params = "/SILENT /SP- /NOCANCEL /SUPPRESSMSGBOXES /CLOSEAPPLICATIONS"
    rc = ctypes.windll.shell32.ShellExecuteW(None, "open", path, params, os.path.dirname(path), 1)
    if rc <= 32:
        raise OSError(f"ShellExecute falhou (código {rc}) ao abrir {path}")
