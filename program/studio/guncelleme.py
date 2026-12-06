"""Otomatik güncelleme: açılışta GitHub Releases'taki en yeni sürüme bakar; daha yeniyse sürüm notlarını
kullanıcıya gösterir (App._update_found), onaylanırsa zip'i indirir, program dosyalarının üstüne yazar,
indirilen dosyaları siler ve programı yeniden başlatır. Güncellemeden sonraki ilk açılışta o sürümün notları
"Yenilikler" olarak bir kez gösterilir (release_notes).
Kullanıcı verisine (ayarlar, loglar, runtime) dokunmaz. Yalnızca program rgb_studio.py ile açıldığında çalışır (testlerde çalışmaz).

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
KEEP = {"rgb_studio_ayarlar.json", "rgb_studio_ayarlar.json.yedek", "surumler", "loglar", "runtime", "RGB Studio.lnk", "__pycache__"}   # üstüne yazılmaz


def version_tuple(v):
    """'v11.12' / '11.12' -> (11, 12). Okunamazsa (0,)."""
    try:
        return tuple(int(x) for x in str(v).strip().lstrip("vV").split("."))
    except ValueError:
        return (0,)


def is_dev_copy():
    """Güncelleme yalnızca program gerçekten açıldığında (rgb_studio.py ile) yapılır; testler ya da başka betikler
    içinden çalışırken yapılmaz. Klasörde .git olması artık engel değil (İbrahim'in proje klasörü de güncellenir)."""
    import sys
    return os.path.basename(sys.argv[0] if sys.argv else "").lower() != "rgb_studio.py"


def _get(url, timeout=6):
    req = urllib.request.Request(url, headers={"User-Agent": "RGB-Studio-guncelleme",
                                               "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


def _release_notes(data):
    return str(data.get("body") or "").strip()


def check_latest():
    """(sürüm, zip adresi, sürüm notları) ya da daha yeni sürüm yoksa None."""
    with _get(LATEST_URL) as r:
        data = json.loads(r.read().decode("utf-8"))
    ver = str(data.get("tag_name") or "").lstrip("vV")
    if version_tuple(ver) <= version_tuple(APP_VERSION):
        return None
    zips = [a for a in data.get("assets") or [] if str(a.get("name", "")).lower().endswith(".zip")]
    if not zips:
        return None
    return ver, zips[0]["browser_download_url"], _release_notes(data)


def release_notes(ver=None):
    """Bir sürümün GitHub Releases notları (yoksa boş)."""
    ver = ver or APP_VERSION
    with _get(f"https://api.github.com/repos/{REPO}/releases/tags/v{ver}") as r:
        return _release_notes(json.loads(r.read().decode("utf-8")))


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


def find(on_found):
    """Arka planda çalışır: yeni sürüm varsa on_found(sürüm, adres, notlar) çağırır (kurmaz)."""
    if is_dev_copy():
        return
    try:
        found = check_latest()
        if found:
            on_found(*found)
    except Exception as e:
        _log(f"yeni sürüm denetlenemedi: {e}")


def install_async(ver, url, on_installed, on_error=None):
    """Arka planda çalışır: kullanıcı onayladıktan sonra kurar ve on_installed(sürüm) çağırır."""
    try:
        install(url)
        _log(f"{APP_VERSION} -> {ver} güncellendi")
        on_installed(ver)
    except Exception as e:
        _log(f"güncelleme yapılamadı: {e}")
        if on_error:
            on_error(str(e))


def whats_new(on_notes):
    """Arka planda çalışır: bu sürümün notlarını okuyup on_notes(sürüm, notlar) çağırır."""
    try:
        notes = release_notes(APP_VERSION)
        if notes:
            on_notes(APP_VERSION, notes)
    except Exception as e:
        _log(f"sürüm notları okunamadı: {e}")


KEEP_OLD = 3          # surumler/ klasöründe en fazla bu kadar eski sürüm kalır


def trim_old_versions(keep=KEEP_OLD):
    """surumler/ klasöründeki eski tek dosya sürümlerinden (rgb_studio_vX.Y.py) yalnızca en yeni `keep`
    tanesini bırakır. Program klasöründe ve bir üst klasörde (proje klasörü) bakar. Silinenleri döndürür."""
    import re
    removed = []
    for d in {os.path.join(APP_DIR, "surumler"), os.path.join(os.path.dirname(APP_DIR), "surumler")}:
        try:
            names = [n for n in os.listdir(d) if re.fullmatch(r"rgb_studio_v[\d.]+\.py", n, re.I)]
        except OSError:
            continue
        names.sort(key=lambda n: version_tuple(n[len("rgb_studio_v"):-3]), reverse=True)
        for n in names[keep:]:
            try:
                os.remove(os.path.join(d, n))
                removed.append(n)
            except OSError:
                pass
    if removed:
        _log("eski sürümler silindi: " + ", ".join(removed))
    return removed


def _log(msg):
    try:
        write_log(msg, "guncelleme")
    except Exception:
        pass
