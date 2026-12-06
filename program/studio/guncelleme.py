"""Otomatik güncelleme: açılışta GitHub Releases'taki en yeni sürüme bakar; daha yeniyse zip'i indirir,
program dosyalarının üstüne yazar, indirilen dosyaları siler ve programı yeniden başlatır.
Kullanıcı verisine (ayarlar, loglar, runtime) dokunmaz. Geliştirme klasöründe (.git varsa) çalışmaz.

Bağlı olduğu modüller: ayarlar, kayit
"""

import json
import os
import shutil
import tempfile
import urllib.request
import zipfile

from .ayarlar import APP_DIR, APP_VERSION
from .kayit import write_log

REPO = "ibrahim0280dursun-sketch/rgb-studio"
LATEST_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
KEEP = {"rgb_studio_ayarlar.json", "loglar", "runtime", "RGB Studio.lnk", "__pycache__"}   # üstüne yazılmaz


def version_tuple(v):
    """'v11.12' / '11.12' -> (11, 12). Okunamazsa (0,)."""
    try:
        return tuple(int(x) for x in str(v).strip().lstrip("vV").split("."))
    except ValueError:
        return (0,)


def is_dev_copy():
    """Kod deposunun içinden çalışıyorsa (geliştirme) güncelleme yapılmaz."""
    return os.path.isdir(os.path.join(os.path.dirname(APP_DIR), ".git")) or os.path.isdir(os.path.join(APP_DIR, ".git"))


def _get(url, timeout=6):
    req = urllib.request.Request(url, headers={"User-Agent": "RGB-Studio-guncelleme",
                                               "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


def check_latest():
    """(sürüm, zip adresi) ya da daha yeni sürüm yoksa None."""
    with _get(LATEST_URL) as r:
        data = json.loads(r.read().decode("utf-8"))
    ver = str(data.get("tag_name") or "").lstrip("vV")
    if version_tuple(ver) <= version_tuple(APP_VERSION):
        return None
    zips = [a for a in data.get("assets") or [] if str(a.get("name", "")).lower().endswith(".zip")]
    if not zips:
        return None
    return ver, zips[0]["browser_download_url"]


def install(url, app_dir=None):
    """Zip'i indirir, program klasörünün üstüne açar ve geçici dosyaları siler."""
    app_dir = app_dir or APP_DIR
    tmp = tempfile.mkdtemp(prefix="rgb_studio_guncelleme_")
    try:
        zpath = os.path.join(tmp, "guncelleme.zip")
        with _get(url, timeout=60) as r, open(zpath, "wb") as f:
            shutil.copyfileobj(r, f)
        out = os.path.join(tmp, "acilan")
        with zipfile.ZipFile(zpath) as z:
            z.extractall(out)
        # zip içinde tek klasör ("RGB Studio/") varsa onun içi kopyalanır
        items = os.listdir(out)
        src = os.path.join(out, items[0]) if len(items) == 1 and os.path.isdir(os.path.join(out, items[0])) else out
        if not os.path.isfile(os.path.join(src, "rgb_studio.py")):
            raise RuntimeError("güncelleme zip'inde rgb_studio.py yok")
        for name in os.listdir(src):
            if name in KEEP:
                continue
            s, d = os.path.join(src, name), os.path.join(app_dir, name)
            if os.path.isdir(s):
                shutil.copytree(s, d, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
            else:
                shutil.copy2(s, d)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)        # indirilen zip ve açılan dosyalar silinir


def run(on_installed):
    """Arka planda çalışır: yeni sürüm varsa kurar ve on_installed(sürüm) çağırır. Hata olursa sessizce loglar."""
    if is_dev_copy():
        return
    try:
        found = check_latest()
        if not found:
            return
        ver, url = found
        install(url)
        write_log(f"{APP_VERSION} -> {ver} güncellendi", "guncelleme")
        on_installed(ver)
    except Exception as e:
        try:
            write_log(f"güncelleme yapılamadı: {e}", "guncelleme")
        except Exception:
            pass
