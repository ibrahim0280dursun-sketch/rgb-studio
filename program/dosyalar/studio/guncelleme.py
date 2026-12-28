"""Otomatik güncelleme: açılışta GitHub Releases'taki en yeni sürüme bakar; daha yeniyse sürüm notlarını
kullanıcıya gösterir (App._update_found), onaylanırsa zip'i indirir, program dosyalarının üstüne yazar,
indirilen dosyaları siler ve programı yeniden başlatır. Zip, yanındaki .imza dosyasıyla doğrulanmadan açılmaz. Kurmadan önce o anki sürüm yedek/ klasörüne alınır; yeni sürüm
açılınca yedek silinir (drop_backup), açılamazsa rgb_studio.py yedeği geri koyar. 13.3 öncesi klasör düzeninden
(her şey RGB Studio.exe'nin yanında) gelen kurulumu migrate_old_layout / clean_old_layout yeni düzene taşır. Güncellemeden sonraki ilk açılışta o sürümün notları
"Yenilikler" olarak bir kez gösterilir (whats_new).
Kullanıcı verisine (ayarlar, loglar, runtime) dokunmaz. Yalnızca program rgb_studio.py ile açıldığında çalışır (testlerde çalışmaz).

Bağlı olduğu modüller: ayarlar, kayit
"""

import base64
import hashlib
import os
import re
import shutil
import tempfile
import urllib.request
import zipfile

from .ayarlar import APP_DIR, APP_VERSION, ROOT_DIR
from .kayit import write_log

REPO = "ibrahim0280dursun-sketch/rgb-studio"
# api.github.com kullanılmaz: anahtarsız istek orada IP başına saatte 60 ile sınırlı, dolunca 403 (rate limit exceeded) döner
RELEASES_URL = f"https://github.com/{REPO}/releases"
# Sürümleri imzalayan anahtarın herkese açık yarısı. Gizli yarısı GitHub Secrets'ta (GUNCELLEME_ANAHTARI): kaybolursa
# kurulu programlar yeni sürümü kendiliğinden kuramaz.
ACIK_ANAHTAR = "B181BF8126B4827CE9B57E1C1B3D24E618E4F08D00DFAB91F14BB821A715034E4D8415C9A7FAE2198B5ED5DF7AD823B8C7A94DEE3A09B94E7CB0D1B9FF8A5EF3849334FA6D1C8E98B4D8485AB032A83062C0667BA24B159CBAC3BBC31813ADFFDC80A5CCA585AB3664C245C1EE3CEDDCCF0B6D96ED3EB45A4BAAA811FE6E0B9E0A753F98AC25F3ACF68CF7701C9ADEC7B6DE2E754D28DBCEEA6A2AD8FF4BE0B1459C4FAAE2F96A888E404173011A186B7E328F014AA49F90D4C0C32CDF77AF5DEBA7124DD544F6F62F637BC193CC4D5BF1DDC1C5BA04717D28E4F4CE889DDB879483811CD089F10B1E0059305B8EAB21D83736153E851BE2D1F11A889B912B4C28AAEF10A7AED69EFD4FD55525FF93D6ED0952B1A7E99AD0C4BDFCB399F22DCD01F3884C91A6CB2F140ED1809E65A16E15F66B4A78D78F3557E868FEFEA3B9D6AF1F853661FDC8EDD28A81325F067FAF5C32897200E0908F06D5F634371A0F3FC86AB47AE9B7E28C6D34C0346DA14CA077355331C9AD7DA586BF1E33576A6029"  # noqa: E501
BACKUP = "yedek"      # güncellemeden önceki sürüm; yeni sürüm açılınca silinir
KEEP = {"rgb_studio_ayarlar.json", "rgb_studio_ayarlar.json.yedek", "loglar", "runtime", "RGB Studio.lnk", "__pycache__",
        "kurulum_kaydi.json", "rgb_studio_custom.ico", "ayar_yedekleri", BACKUP}   # üstüne yazılmaz, yedeğe girmez


def version_tuple(v):
    """'v11.12' / '11.12' -> (11, 12). Okunamazsa (0,)."""
    try:
        return tuple(int(x) for x in str(v).strip().lstrip("vV").split("."))
    except ValueError:
        return (0,)


def is_dev_copy():
    """Güncelleme yalnızca program gerçekten açıldığında (rgb_studio.py ile) yapılır; testler ya da başka betikler
    içinden çalışırken yapılmaz. Klasörde .git olması artık engel değil (proje klasörü de güncellenir)."""
    import sys
    return os.path.basename(sys.argv[0] if sys.argv else "").lower() != "rgb_studio.py"


def _get(url, timeout=6):
    req = urllib.request.Request(url, headers={"User-Agent": "RGB-Studio-guncelleme"})
    return urllib.request.urlopen(req, timeout=timeout)


def _bolumler(metin):
    """CHANGELOG.md metni -> [(sürüm, notları)], en yeni üstte."""
    return [(ad.strip(), g.strip()) for ad, _, g in (b.partition("\n") for b in re.split(r"(?m)^## ", metin)[1:])]


def check_latest():
    """(sürüm, zip adresi, sürüm notları) ya da daha yeni sürüm yoksa None."""
    with _get(RELEASES_URL + "/latest") as r:
        ver = r.url.rsplit("/", 1)[-1].lstrip("vV")          # .../releases/tag/v14.118 adresine yönlenir
    if version_tuple(ver) <= version_tuple(APP_VERSION):
        return None
    notlar = ""
    try:
        with _get(f"https://raw.githubusercontent.com/{REPO}/v{ver}/CHANGELOG.md") as r:
            notlar = dict(_bolumler(r.read().decode("utf-8"))).get(ver, "")
    except Exception as e:                # notlar okunamasa da güncelleme sunulur
        _log(f"sürüm notları okunamadı: {e}")
    return ver, f"{RELEASES_URL}/download/v{ver}/RGB-Studio-v{ver}.zip", notlar      # zip'in adı: surum.yml


def imza_dogru(veri, imza):
    """`imza` (base64), `veri` için sürüm anahtarıyla mı atılmış? RSA, PKCS#1 v1.5, SHA-256."""
    n = int(ACIK_ANAHTAR, 16)
    boy = (n.bit_length() + 7) // 8
    ozet = bytes.fromhex("3031300d060960864801650304020105000420") + hashlib.sha256(veri).digest()
    try:
        sayi = int.from_bytes(base64.b64decode(imza, validate=True), "big")
    except ValueError:
        return False
    return sayi < n and pow(sayi, 65537, n).to_bytes(boy, "big") == b"\0\1" + b"\xff" * (boy - len(ozet) - 3) + b"\0" + ozet


def _copy_code(src, dst):
    for name in os.listdir(src):
        if name in KEEP:
            continue
        s, d = os.path.join(src, name), os.path.join(dst, name)
        if os.path.isdir(s):
            shutil.copytree(s, d, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            os.makedirs(dst, exist_ok=True)
            shutil.copy2(s, d)


def install(url, ver, app_dir=None):
    """Zip'i indirir, imzasını doğrular, o anki sürümü yedekler, program dosyalarının üstüne açar ve geçici dosyaları siler."""
    app_dir = app_dir or APP_DIR
    tmp = tempfile.mkdtemp(prefix="rgb_studio_guncelleme_")
    try:
        zpath = os.path.join(tmp, "guncelleme.zip")
        with _get(url, timeout=60) as r, open(zpath, "wb") as f:
            shutil.copyfileobj(r, f)
        with _get(url + ".imza") as r:
            imza = r.read(4096)
        with open(zpath, "rb") as f:
            ozet = hashlib.file_digest(f, "sha256").hexdigest()
        if not imza_dogru(f"rgb-studio {ver} {ozet}".encode(), imza):      # sürüm de imzalı: eski zip yenisi diye verilemez
            raise RuntimeError("güncelleme imzası doğrulanamadı")
        out = os.path.join(tmp, "acilan")
        with zipfile.ZipFile(zpath) as z:
            z.extractall(out)
        # zip içinde tek klasör ("RGB Studio/") varsa onun içi kopyalanır
        items = os.listdir(out)
        src = os.path.join(out, items[0]) if len(items) == 1 and os.path.isdir(os.path.join(out, items[0])) else out
        if os.path.isdir(os.path.join(src, "dosyalar")):        # 13.3: program dosyaları zip'te dosyalar/ içinde
            src = os.path.join(src, "dosyalar")
        if not os.path.isfile(os.path.join(src, "rgb_studio.py")):
            raise RuntimeError("güncelleme zip'inde rgb_studio.py yok")
        backup = os.path.join(app_dir, BACKUP)
        shutil.rmtree(backup, ignore_errors=True)
        _copy_code(app_dir, backup)
        try:
            _copy_code(src, app_dir)
        except Exception:                # yarım kalan kopya: eski sürümü geri koy
            _copy_code(backup, app_dir)
            shutil.rmtree(backup, ignore_errors=True)
            raise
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
        install(url, ver)
        _log(f"{APP_VERSION} -> {ver} güncellendi")
        on_installed(ver)
    except Exception as e:
        _log(f"güncelleme yapılamadı: {e}")
        if on_error:
            on_error(str(e))


def whats_new(on_notes):
    """Arka planda çalışır: bu sürümün notlarını (programla gelen CHANGELOG.md) okuyup on_notes(sürüm, notlar) çağırır."""
    try:
        notes = dict(_yerel_notlar()).get(APP_VERSION)
        if notes:
            on_notes(APP_VERSION, notes)
    except Exception as e:
        _log(f"sürüm notları okunamadı: {e}")


def _yerel_notlar():
    """Bilgisayardaki CHANGELOG.md'nin bölümleri. Yayın zip'inde dosyalar/ içindedir (surum.yml),
    depoda kökte; ikisi de varsa (kendini güncelleyen proje klasörü) yenisi okunur."""
    yollar = [os.path.join(APP_DIR, "CHANGELOG.md")]
    if os.path.basename(ROOT_DIR) == "program":                # kurulu programın üst klasörü bizim değildir
        yollar.append(os.path.join(os.path.dirname(ROOT_DIR), "CHANGELOG.md"))
    yollar = [y for y in yollar if os.path.isfile(y)]
    if not yollar:
        return []
    with open(max(yollar, key=os.path.getmtime), encoding="utf-8") as f:
        return _bolumler(f.read())


def tum_notlar():
    """Sürüm notları sayfası: [{"surum", "notlar": [satır]}], en yeni üstte."""
    return [{"surum": ad, "notlar": [" ".join(re.sub(r"\*\*|`", "", n).split()) for n in re.split(r"(?m)^- ", g)[1:]]} for ad, g in _yerel_notlar()]


def drop_backup():
    """Yeni sürüm sorunsuz açıldı: güncellemeden önce alınan yedek silinir."""
    shutil.rmtree(os.path.join(APP_DIR, BACKUP), ignore_errors=True)


# ---- 13.3 öncesi klasör düzeni: her şey (kod, ayarlar, loglar, runtime) RGB Studio.exe'nin yanındaydı ----
OLD_STATE = ("rgb_studio_ayarlar.json", "rgb_studio_ayarlar.json.yedek", "kurulum_kaydi.json", "rgb_studio_custom.ico",
             "RGB Studio.lnk", "loglar", "runtime")
OLD_CODE = ("arayuz", "kurulum.py", "kaldirma.py", "Kaldir.bat", "KURULUM REHBERİ.txt", "rgb_studio.ico",
            "rgb_studio_exe.ico", "__pycache__", "surumler", "studio")        # studio en son: işaret odur
STUBS = {"rgb_studio.py": "eski_duzen", "Kurulum.bat": "dosyalar\\Kurulum.bat"}     # ad: içinde geçmesi gereken yazı


def _remove(p):
    try:
        if os.path.isdir(p):
            shutil.rmtree(p)
        elif os.path.exists(p):
            os.remove(p)
        else:
            return False
        return True
    except OSError:
        return False


def migrate_old_layout(root=None, app_dir=None):
    """Üst klasörde kalmış ayarları, logları ve runtime'ı dosyalar/ içine alır (eskisi daha yeniyse üstüne yazar).
    Her açılışta çağrılır; taşınacak bir şey yoksa hiçbir şey yapmaz. runtime yalnızca kopyalanır (eski görev onu açar)."""
    root, app_dir = root or ROOT_DIR, app_dir or APP_DIR
    if root == app_dir:
        return
    for name in OLD_STATE:
        s, d = os.path.join(root, name), os.path.join(app_dir, name)
        if name in ("loglar", "runtime") and not os.path.isfile(os.path.join(root, "rgb_studio.py")) \
                and not os.path.isfile(os.path.join(root, "runtime", "base_python.txt")):
            continue                     # adı genel klasörler: yalnızca gerçekten eski kurulumsa dokun
        try:
            if os.path.isdir(s):
                if name != "runtime" or not os.path.isfile(os.path.join(d, "base_python.txt")):
                    try:
                        shutil.copytree(s, d, dirs_exist_ok=True)
                    except shutil.Error as e:        # kilitli dosya (açık kopyanın tarayıcı önbelleği): gerisi kopyalandı
                        _log(f"eski düzenden eksik taşındı ({name}): {str(e)[:300]}")
                if name == "runtime":                # ._pth dosyaları runtime'ın tam yolunu taşır
                    for f in os.listdir(d):
                        if f.endswith("._pth"):
                            p = os.path.join(d, f)
                            with open(p, encoding="utf-8") as fh:
                                text = fh.read()
                            if s in text:
                                with open(p, "w", encoding="utf-8") as fh:
                                    fh.write(text.replace(s, d))
            elif os.path.isfile(s):
                if not os.path.exists(d) or os.path.getmtime(s) > os.path.getmtime(d):
                    shutil.copy2(s, d)
            else:
                continue
            if name != "runtime":       # eski otomatik başlatma görevi onu açar: clean_old_layout siler
                _remove(s)
        except OSError as e:
            _log(f"eski düzenden taşınamadı ({name}): {e}")


def clean_old_layout(stubs=False, root=None, app_dir=None):
    """Üst klasörde kalan eski program dosyalarını siler. `stubs`: RGB Studio.exe ve otomatik başlatma artık
    dosyalar/ içini açıyorsa yönlendirme dosyaları da (rgb_studio.py, Kurulum.bat) silinir.
    Dönüş: eski program dosyaları silindiyse True."""
    root, app_dir = root or ROOT_DIR, app_dir or APP_DIR
    if root == app_dir:
        return False
    cleaned = False
    if os.path.isfile(os.path.join(root, "studio", "ayarlar.py")):      # gerçekten eski kurulum
        for name in OLD_CODE:
            cleaned = _remove(os.path.join(root, name))
    if stubs:
        for name, mark in STUBS.items():
            p = os.path.join(root, name)
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    ours = mark in f.read()
            except OSError:
                continue
            if ours:
                _remove(p)
        if os.path.isfile(os.path.join(root, "runtime", "base_python.txt")):
            _remove(os.path.join(root, "runtime"))
    if cleaned:
        _log("13.3 öncesi klasör düzeni temizlendi")
    return cleaned


def _log(msg):
    try:
        write_log(msg, "guncelleme")
    except Exception:
        pass
