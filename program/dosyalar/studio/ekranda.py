"""Uygulamayı ya da siteyi seçilen ekranda açar (14.4): kurulu uygulamalar ve oyunlar listelenir (`uygulamalar`), açılan pencere bulunur,
o ekrana taşınır ve büyütülür (site: ayrı tarayıcı penceresi, F11 ile tam ekran). İzin denetimi köprüdedir (`phone_mouse`).

Açılacak şey ("ac"): "https://…", "steam://rungameid/…", Epic'in "com.epicgames.launcher://apps/…" adresi, "dosya:C:\\…" (exe ya da kısayol)
ya da Başlat menüsü kimliği (AppID). Her şey explorer.exe üzerinden açılır: RGB Studio yönetici
olarak çalışır, açtığı uygulamaya bu hak geçmemeli.

Bağlı olduğu modüller: ayarlar (APP_DIR, tr_key), duvar (steam_kutuphaneleri), fare (ekranlar, pencereler), kayit (write_log), surec, tuslar (send_key)
"""
import base64
import ctypes
import functools
import glob
import io
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from html.parser import HTMLParser
from urllib.parse import quote, urljoin

from . import fare
from .ayarlar import APP_DIR, tr_key
from .duvar import steam_kutuphaneleri
from .kayit import write_log
from .surec import exe_adi
from .tuslar import send_key

ADRES = re.compile(r"https?://[^\s\"'<>`]{3,900}")      # kısayolun seçenek alanı ~1000 karakter
YOUTUBE = re.compile(r"https://(www\.)?youtube\.com/")
STEAM = "steam://rungameid/"           # Başlat menüsündeki Steam oyunlarının kimliği de böyledir
EPIC = "com.epicgames.launcher://apps/"
DOSYA = "dosya:"                       # exe'nin ya da kısayolun yolu; Başlat menüsü kimliği de yol olabildiği için ayrı yazılır
SITE_SN, UYGULAMA_SN, OYUN_SN = 20, 60, 180      # pencere bu kadar beklenir (mağaza önce kendisi açılır, oyunu eşitler)
SIMGE_SN = 6                           # site ikonu aranırken toplam süre: telefon 8 sn sonra bağlantı koptu sanır
YERLESME_SN = 10                       # açılış resmi (splash) kapanıp asıl pencere gelebilir: bu kadar izlenir
_KABUK = {"Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Windows.UI.Core.CoreWindow", "XamlExplorerHostIslandWindow"}
_ELE = re.compile(r"\.(chm|html?|txt|url|pdf)$|^https?:|uninstall|unins\d+|kaldır", re.I)        # yardım dosyası, bağlantı, kaldırıcı
# oyundan önce pencere açan mağazalar: oyun beklenirken onların penceresi sayılmaz
_MAGAZA = ("steam.exe", "steamwebhelper.exe", "epicgameslauncher.exe", "epicwebhelper.exe", "eadesktop.exe", "ealauncher.exe", "upc.exe",
           "ubisoftconnect.exe", "launcher.exe", "launcherpatcher.exe", "socialclubhelper.exe", "rockstarservice.exe")
_YAN_EXE = re.compile(r"unins|setup|install|redist|crash|report|updat|helper|anti-?cheat|service|clicktorun", re.I)      # programın kendisi olmayan exe'ler
_GEREC = re.compile(r"redistributable|runtime|çalışma zamanı|webview|drivers\b|sürücü|chipset|\bsdk\b|\.net\b", re.I)      # açılacak penceresi olmayan kurulumlar
_NO_WINDOW = 0x08000000
EKLENEN = []                           # bilgisayarda elle eklenen programlar [{"ad", "ac"}] (ayar `phone_programs`; Kopru yazar)
_liste = None


def _powershell(komut, sure=30):
    return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                           "[Console]::OutputEncoding=[Text.Encoding]::UTF8;" + komut],
                          capture_output=True, encoding="utf-8", errors="replace", timeout=sure, creationflags=_NO_WINDOW).stdout


def steam_oyunlari():
    """Kurulu Steam oyunları [{"ad", "ac"}]."""
    cikti = []
    for kutuphane in steam_kutuphaneleri():
        for yol in glob.glob(os.path.join(glob.escape(kutuphane), "steamapps", "appmanifest_*.acf")):
            try:
                with open(yol, encoding="utf-8", errors="replace") as f:
                    d = dict(re.findall(r'"(appid|name|StateFlags)"\s+"([^"]*)"', f.read()))
                if int(d["StateFlags"]) & 4 and d["appid"].isdigit() and d["appid"] != "228980":      # 4: kurulu; 228980: Steam'in ortak paketi
                    cikti.append({"ad": d["name"].strip(), "ac": STEAM + d["appid"]})
            except (OSError, KeyError, ValueError):      # yarım yazılmış dosya
                pass
    return cikti


def _epic():
    """Kurulu Epic Games oyunları: (ad, ac, exe)."""
    for yol in glob.glob(os.path.join(glob.escape(os.environ.get("PROGRAMDATA", "")), "Epic", "EpicGamesLauncher", "Data", "Manifests", "*.item")):
        try:
            with open(yol, encoding="utf-8-sig") as f:
                d = json.load(f)
            uygulama = d["AppName"]
            if d["LaunchExecutable"] and not d.get("bIsIncompleteInstall") and d.get("MainGameAppName") in (None, "", uygulama):      # ötekiler eklenti (DLC)
                kimlik = quote(f"{d['CatalogNamespace']}:{d['CatalogItemId']}:{uygulama}", safe="")
                yield d["DisplayName"].strip(), f"{EPIC}{kimlik}?action=launch&silent=true", os.path.join(d["InstallLocation"], d["LaunchExecutable"])
        except (OSError, KeyError, ValueError, TypeError, AttributeError):      # yarım yazılmış dosya
            pass


def _asil_exe(simge, klasor):
    """Kurulu programın exe'si: simgesinin alındığı exe, yoksa klasöründeki en büyük exe; bulunamazsa ""."""
    exe = os.path.expandvars(re.sub(r",\s*-?\d+$", "", simge.strip()).strip('" '))
    if exe.lower().endswith(".exe") and not _YAN_EXE.search(os.path.basename(exe)) and "\\windows\\installer\\" not in exe.lower() and os.path.isfile(exe):
        return exe
    klasor = klasor.strip('" ')
    if not klasor:
        return ""
    try:
        with os.scandir(klasor) as l:
            return max(((d.stat().st_size, d.path) for d in l if d.name.lower().endswith(".exe") and not _YAN_EXE.search(d.name)), default=(0, ""))[1]
    except OSError:
        return ""


def _kurulu_programlar():
    """Windows'un Uygulamalar listesindeki programlar (EA, Rockstar, Ubisoft, GOG oyunları da burada): (ad, exe)."""
    import winreg as w
    yol = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
    for kok, gorunum in ((w.HKEY_LOCAL_MACHINE, w.KEY_WOW64_64KEY), (w.HKEY_LOCAL_MACHINE, w.KEY_WOW64_32KEY), (w.HKEY_CURRENT_USER, 0)):
        try:
            liste = w.OpenKey(kok, yol, 0, w.KEY_READ | gorunum)
        except OSError:
            continue
        with liste:
            for i in range(w.QueryInfoKey(liste)[0]):
                try:
                    with w.OpenKey(liste, w.EnumKey(liste, i)) as k:
                        d = {ad: deger for ad, deger, _ in (w.EnumValue(k, j) for j in range(w.QueryInfoKey(k)[1]))}
                except OSError:                  # o sırada kaldırılıyor
                    continue
                ad = str(d.get("DisplayName") or "").strip()
                if ad and not d.get("SystemComponent") and not d.get("ParentKeyName") and not _GEREC.search(ad):
                    exe = _asil_exe(str(d.get("DisplayIcon") or ""), str(d.get("InstallLocation") or ""))
                    if exe:
                        yield ad, exe


# Başlat menüsü + masaüstündeki programlar ve oyun kısayolları (belge, klasör ve site kısayolları değil)
_LISTELE = """$w=New-Object -ComObject WScript.Shell
$m=foreach($k in 'Desktop','CommonDesktopDirectory'){Get-ChildItem -LiteralPath ([Environment]::GetFolderPath($k)) -File -ErrorAction SilentlyContinue|Where-Object{
 $_.Extension -eq '.exe' -or ($_.Extension -in '.lnk','.url' -and ($h=$w.CreateShortcut($_.FullName).TargetPath) -and ($h -like '*.exe' -or ($_.Extension -eq '.url' -and $h -notmatch '^(https?|file):')))
}|ForEach-Object{[pscustomobject]@{Name=$_.BaseName;AppID='dosya:'+$_.FullName}}}
ConvertTo-Json @(@(Get-StartApps|Select-Object Name,AppID)+@($m)|Where-Object{$_})"""


def _sade(ad):
    """Aynı programın iki yerdeki adı eşleşsin: sürüm numarası, parantez, ™ ve büyük / küçük harf farkı atılır."""
    return re.sub(r"\(.*|\W|(?<=\s)v?\d+(\.\d+)+.*|[™®©]", "", ad).casefold()


def uygulamalar(yenile=False):
    """Açılabilen uygulamalar ve oyunlar [{"ad", "ac"}], Türkçe sıralı: Başlat menüsü, Steam, elle eklenenler; sonra adı bunlarda olmayan
    Epic oyunları, masaüstündekiler ve Windows'un Uygulamalar listesindekiler."""
    global _liste
    if _liste is None or yenile:
        ham = [{"ad": u["Name"], "ac": u["AppID"]} for u in json.loads(_powershell(_LISTELE) or "[]") if u["Name"] and '"' not in u["AppID"]]
        baslat_m = [u for u in ham if not u["ac"].startswith(DOSYA) and not _ELE.search(u["ac"]) and not _ELE.search(u["ad"])]
        liste = {u["ac"]: u for u in [*baslat_m, *steam_oyunlari(), *EKLENEN]}      # Başlat menüsünde de olan oyun bir kez
        adlar = {_sade(u["ad"]) for u in liste.values()}
        for u in [*({"ad": ad, "ac": ac} for ad, ac, _ in _epic()), *(u for u in ham if u["ac"].startswith(DOSYA) and not _YAN_EXE.search(u["ad"])),
                  *({"ad": ad, "ac": DOSYA + exe} for ad, exe in _kurulu_programlar())]:
            if _sade(u["ad"]) not in adlar:
                adlar.add(_sade(u["ad"]))
                liste[u["ac"]] = u
        _liste = sorted(liste.values(), key=lambda u: tr_key(u["ad"]))
    return _liste


# ---- uygulamanın / sitenin simgesi (telefondaki tuş) ----
def _steam_simgesi(no):
    """Oyunun simge dosyası: Windows'un kaldırma listesindeki .ico, yoksa Steam'in küçük resmi; bulunamazsa ""."""
    import winreg
    for gorunum in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Steam App {no}", 0, winreg.KEY_READ | gorunum) as k:
                yol = winreg.QueryValueEx(k, "DisplayIcon")[0]
            if os.path.isfile(yol):
                return yol
        except OSError:
            pass
    # steam_kutuphaneleri'nin ilki Steam'in kendi klasörüdür; adı 40 haneli olan 32 x 32 simgedir, ötekiler afiş
    klasor = os.path.join(next(iter(steam_kutuphaneleri()), ""), "appcache", "librarycache", no)
    return next((y for y in glob.glob(os.path.join(glob.escape(klasor), "*.jpg")) if re.fullmatch(r"[0-9a-f]{40}\.jpg", os.path.basename(y))), "")


def _kabuk_resmi(yer, boy):
    """Kabuktaki öğenin (dosya yolu ya da "shell:AppsFolder\\kimlik") simgesi (PIL); Windows'un gösterdiği resim."""
    from ctypes import wintypes as W
    from PIL import Image
    ole, shell, gdi = ctypes.OleDLL("ole32"), ctypes.OleDLL("shell32"), ctypes.WinDLL("gdi32")
    com = lambda p, i, *a: ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *[type(x) for x in a])(
        ctypes.cast(p, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents[i])(p, *a)
    iid, nesne, resim = (ctypes.c_byte * 16)(), ctypes.c_void_p(), ctypes.c_void_p()
    ole.CoUninitialize.restype = None
    ole.CoInitializeEx.restype = ctypes.c_long          # S_FALSE / başka kipte açılmış: hata değil
    acildi = ole.CoInitializeEx(None, 0) >= 0
    try:
        ole.IIDFromString("{bcc18b79-ba16-442f-80c4-8a59c30c463b}", iid)      # IShellItemImageFactory
        shell.SHCreateItemFromParsingName(ctypes.c_wchar_p(yer), None, iid, ctypes.byref(nesne))
        com(nesne, 3, W.SIZE(boy, boy), ctypes.c_int(4), ctypes.pointer(resim))      # GetImage, SIIGBF_ICONONLY
        gdi.GetDIBits.argtypes = [W.HDC, W.HANDLE, W.UINT, W.UINT, ctypes.c_void_p, ctypes.c_void_p, W.UINT]
        gdi.CreateCompatibleDC.restype, gdi.DeleteDC.argtypes = W.HDC, [W.HDC]
        bilgi = (ctypes.c_byte * 40)()                  # BITMAPINFOHEADER: 32 bit, yukarıdan aşağı
        ctypes.memmove(bilgi, b"".join(int(v).to_bytes(n, "little", signed=True) for v, n in ((40, 4), (boy, 4), (-boy, 4), (1, 2), (32, 2))), 16)
        ham, dc = ctypes.create_string_buffer(boy * boy * 4), gdi.CreateCompatibleDC(None)
        try:
            if gdi.GetDIBits(dc, resim, 0, boy, ham, bilgi, 0) != boy:
                raise OSError("simge okunamadı")
        finally:
            gdi.DeleteDC(dc)
        return Image.frombytes("RGBA", (boy, boy), ham.raw, "raw", "BGRa")      # BGRa: saydamlıkla çarpılmış renk
    finally:
        if resim:
            gdi.DeleteObject(resim)
        if nesne:
            com(nesne, 2)
        if acildi:
            ole.CoUninitialize()


class _SiteIkonlari(HTMLParser):
    """Sayfanın <link rel="icon"> ve apple-touch-icon satırları: [(boy, adres)]."""
    def __init__(self):
        super().__init__()
        self.liste = []

    def handle_starttag(self, etiket, ozellikler):
        o = {k: v or "" for k, v in ozellikler}
        rel = o.get("rel", "").lower().split()
        elma = any(r.startswith("apple-touch-icon") for r in rel)
        if etiket == "link" and o.get("href") and (elma or "icon" in rel) and "svg" not in o.get("type", "") + o["href"][-4:]:      # PIL SVG açamaz
            boy = re.match(r"\d+", o.get("sizes", ""))
            self.liste.append((int(boy[0]) if boy else 180 if elma else 16, o["href"]))


def _site_simgesi(adres):
    """Sitenin kendi ikonu (PIL): sayfada yazanların en büyüğü, yoksa /favicon.ico."""
    from PIL import Image
    son = time.monotonic() + SIMGE_SN

    def indir(a, sinir):
        if not ADRES.fullmatch(a):           # sayfadaki bağlantı file: gibi başka bir yere gitmesin
            raise ValueError("adres geçersiz")
        istek = urllib.request.Request(a, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)", "Accept-Language": "tr"})
        with urllib.request.urlopen(istek, timeout=max(.1, min(3, son - time.monotonic()))) as y:
            return y.read(sinir), y.url
    bulunan = _SiteIkonlari()
    try:
        ham, adres = indir(adres, 1 << 20)
        bulunan.feed(ham.decode("utf-8", "replace"))
    except Exception:                        # sayfa programlara kapalı olabilir: /favicon.ico çoğunda yine açılır
        pass
    hata = None
    adaylar = sorted([*bulunan.liste, (64, "/apple-touch-icon.png")], key=lambda x: -x[0])[:3]      # sayfada küçüğü yazsa da çoğu sitede bu büyüğü durur
    for a in [*(a for _, a in adaylar), "/favicon.ico"]:
        try:
            with Image.open(io.BytesIO(indir(urljoin(adres, a), 1 << 20)[0])) as r:      # .ico: en büyük boyu açılır
                return r.convert("RGBA")
        except Exception as e:
            hata = e
    raise hata


@functools.lru_cache(200)
def _simge(ac, boy):
    from PIL import Image
    if ADRES.fullmatch(ac):
        r = _site_simgesi(ac)
    elif ac.startswith(STEAM):
        with Image.open(_steam_simgesi(ac[len(STEAM):])) as r:
            r = r.convert("RGBA")
    elif ac.startswith(EPIC):
        r = _kabuk_resmi(next(exe for _, a, exe in _epic() if a == ac), boy)
    else:
        r = _kabuk_resmi(ac[len(DOSYA):] if ac.startswith(DOSYA) else "shell:AppsFolder\\" + ac, boy)
    r.thumbnail((boy, boy))
    b = io.BytesIO()
    r.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def simge(ac, boy=96):
    """Uygulamanın ya da sitenin simgesi "data:image/png;base64,…"; bulunamazsa "" (saklanmaz: internet o an kesik olabilir)."""
    try:
        return _simge(ac, boy)
    except Exception as e:                   # siteden gelen bozuk yanıt / resim her tür hata verebilir
        write_log(f"Simge ({ac}): {e!r}")
        return ""


def tarayici():
    """Varsayılan tarayıcının exe yolu; bulunamazsa ""."""
    # Windows'a sorulur: kayıt defterindeki UserChoice eski seçimde (Edge) kalabiliyor, yenisi UserChoiceLatest'te
    yol, boy = ctypes.create_unicode_buffer(1024), ctypes.c_ulong(1024)
    hata = ctypes.windll.shlwapi.AssocQueryStringW(0x1000, 2, "https", "open", yol, ctypes.byref(boy))     # ASSOCF_IS_PROTOCOL, ASSOCSTR_EXECUTABLE
    return yol.value if not hata and os.path.isfile(yol.value) else ""


def _kisayolla(hedef, secenek="", klasor=""):
    """explorer.exe programa seçenek ya da çalışma klasörü geçiremez: bunlar bir kısayolun içine yazılır, explorer onu açar."""
    lnk = os.path.join(APP_DIR, "runtime", "ekranda.lnk")
    os.makedirs(os.path.dirname(lnk), exist_ok=True)
    q = lambda s: s.replace("'", "''")
    _powershell(f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{q(lnk)}');$s.TargetPath='{q(hedef)}';"
                f"$s.Arguments='{q(secenek)}';$s.WorkingDirectory='{q(klasor)}';$s.Save()")
    return subprocess.Popen(["explorer.exe", lnk])


def baslat(ac):
    """Uygulamayı ya da siteyi (ayrı pencerede) açar; taşımaz."""
    if ac.startswith(STEAM):
        return subprocess.Popen(["explorer.exe", ac])
    if ac.startswith(EPIC):                # Epic'in masaüstüne koyduğu kısayolun aynısı
        url = os.path.join(APP_DIR, "runtime", "ekranda.url")
        os.makedirs(os.path.dirname(url), exist_ok=True)
        with open(url, "w", encoding="ascii") as f:
            f.write(f"[InternetShortcut]\nURL={ac}\n")
        return subprocess.Popen(["explorer.exe", url])
    if ac.startswith(DOSYA):
        yol = ac[len(DOSYA):]
        if not os.path.isfile(yol):
            raise FileNotFoundError(yol)
        if yol.lower().endswith((".lnk", ".url")):
            return subprocess.Popen(["explorer.exe", yol])
        return _kisayolla(yol, klasor=os.path.dirname(yol))
    if not ADRES.fullmatch(ac):
        return subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + ac])
    exe = tarayici()
    if not exe:
        return subprocess.Popen(["explorer.exe", ac])
    return _kisayolla(exe, ("-new-window" if os.path.basename(exe).lower() == "firefox.exe" else "--new-window") + f' "{ac}"')


# ---- pencereler ----
def _user32():
    from ctypes import wintypes as W
    u = ctypes.WinDLL("user32")
    for ad in ("GetWindowTextLengthW", "IsWindow", "IsWindowVisible", "IsIconic", "IsZoomed"):
        getattr(u, ad).argtypes = [W.HWND]
    u.GetForegroundWindow.restype = u.GetWindow.restype = W.HWND
    u.GetWindow.argtypes = [W.HWND, W.UINT]
    u.GetWindowTextW.argtypes = u.GetClassNameW.argtypes = [W.HWND, W.LPWSTR, ctypes.c_int]
    u.GetWindowLongW.argtypes = u.ShowWindowAsync.argtypes = [W.HWND, ctypes.c_int]
    u.GetWindowRect.argtypes = [W.HWND, ctypes.POINTER(W.RECT)]
    u.GetWindowThreadProcessId.argtypes = [W.HWND, ctypes.c_void_p]
    u.SetWindowPos.argtypes = [W.HWND, W.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.UINT]
    u.PostMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
    return u


U = _user32() if sys.platform == "win32" else None


def _metin(islev, h):
    b = ctypes.create_unicode_buffer(512)
    islev(h, b, 512)
    return b.value


def _yer(h):
    from ctypes import wintypes as W
    r = W.RECT()
    U.GetWindowRect(h, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


def _surec(h):
    p = ctypes.c_ulong()
    U.GetWindowThreadProcessId(h, ctypes.byref(p))
    return p.value


def _exe(h):
    return exe_adi(_surec(h))


def _asil_pencere(h):
    """Kullanıcının uygulama diye gördüğü pencere mi (katman, araç penceresi, kabuk, bizim pencerelerimiz değil)?"""
    if not h or not U.IsWindowVisible(h) or U.GetWindow(h, 4) or not U.GetWindowTextLengthW(h):       # 4: sahibi olan pencere (ileti kutusu)
        return False
    if U.GetWindowLongW(h, -20) & fare.KATMAN or _metin(U.GetClassNameW, h) in _KABUK or fare.gizli_mi(h):
        return False
    sol, ust, sag, alt = _yer(h)
    return _surec(h) != os.getpid() and (U.IsIconic(h) or sag - sol >= 300 and alt - ust >= 200)


def acik_programlar():
    """Penceresi olan programların adları ("oyun.exe"). Dosya Gezgini hep açıktır, sayılmaz."""
    return sorted({_exe(h) for h in fare._pencereler() if _asil_pencere(h)} - {"", "explorer.exe"})


def yerlestir(h, sira, site):
    """Pencereyi ekrana taşır, öne getirir ve büyütür. Kendisi tam ekran olan (oyun) yerinde kalır."""
    tum = fare.ekranlar()
    hedef = tum[sira]
    onde = fare.one_getir(h)
    tam = _yer(h) in tum
    if tam and (not site or _yer(h) == hedef):
        return
    if tam:                                # F11'deki tarayıcı başka ekranda: önce çık
        if not onde:
            return
        _f11()
    if U.IsZoomed(h):
        U.ShowWindowAsync(h, 9)
        time.sleep(.2)
    sol, ust, en, boy = hedef[0], hedef[1], hedef[2] - hedef[0], hedef[3] - hedef[1]
    boyut = 0 if U.GetWindowLongW(h, -16) & 0x40000 else 1       # WS_THICKFRAME yoksa boyu değişmez (SWP_NOSIZE)
    U.SetWindowPos(h, None, sol + en // 8, ust + boy // 8, en * 3 // 4, boy * 3 // 4, 0x4000 | 0x10 | 4 | boyut)
    time.sleep(.3)
    if not site:
        if not boyut:
            U.ShowWindowAsync(h, 3)
    elif U.GetForegroundWindow() == h:     # tuş başka pencereye gitmesin
        _f11()


def _f11():
    send_key("sc:57", True)
    send_key("sc:57", False)
    time.sleep(.6)


class Ekranda:
    def __init__(self):
        self._acik = {}                    # ac -> (pencere, süreç): yeniden açılınca aynı pencere gelir
        self._sira = 0                     # son istek; yenisi gelince eskisi pencere aramayı bırakır

    def ac(self, ac, ekran, bekle=6):
        """Açar ve ekrana yerleştirir. Pencere `bekle` saniyede yerleştiyse True; yoksa arkada sürer, False."""
        ekran = ekran if 0 <= ekran < len(fare.ekranlar()) else 0
        self._sira += 1
        bitti = threading.Event()
        threading.Thread(target=self._is, args=(ac, ekran, self._sira, bitti), name="ekranda", daemon=True).start()
        return bitti.wait(bekle)

    def kucult(self, ac):
        """Buradan açılan pencere öndeyse simge durumuna küçültür (kapatmaz: kaydedilmemiş iş kaybolmasın); değilse False."""
        h = self._onceki(ac)
        if not h or U.GetForegroundWindow() != h:
            return False
        U.ShowWindowAsync(h, 6)
        return True

    def kapat(self, ac, bekle=3):
        """Buradan açılan pencereyi arkada da olsa kapatır: çarpısına basmak gibidir, program kaydetmeyi sorabilir. Dönüş: kapandı mı; açık değilse None."""
        h = self._onceki(ac)
        if not h:
            return None
        kayit = self._acik.pop(ac)         # önce silinir: açılışı izleyen _is, kapananı açılış resmi sanmasın
        U.PostMessageW(h, 0x10, 0, 0)      # WM_CLOSE
        son = time.time() + bekle
        while time.time() < son:
            if not (U.IsWindow(h) and U.IsWindowVisible(h)):
                return True
            time.sleep(.1)
        self._acik.setdefault(ac, kayit)
        return False

    def _is(self, ac, ekran, sira, bitti):
        try:
            site = bool(ADRES.fullmatch(ac))
            h = self._onceki(ac)
            if h:
                yerlestir(h, ekran, site)
                fare.imlec_goturu(ekran)
                return bitti.set()
            if YOUTUBE.match(ac):          # yeni arama: önceki video arkada çalmaya devam etmesin
                for eski in [k for k in self._acik if YOUTUBE.match(k)]:
                    p = self._onceki(eski)
                    if p and "youtube" in _metin(U.GetWindowTextW, p).lower():     # yüklenirken başlık adrestir: youtube.com/…
                        U.PostMessageW(p, 0x10, 0, 0)      # WM_CLOSE
                    self._acik.pop(eski)
            exe = os.path.basename(tarayici()).lower() if site else ""
            once, on = set(fare._pencereler()), U.GetForegroundWindow()
            baslat(ac)
            oyun = ac.startswith((STEAM, EPIC, DOSYA)) and os.path.basename(ac).lower() not in _MAGAZA
            son = time.time() + (SITE_SN if site else OYUN_SN if oyun else UYGULAMA_SN)
            while time.time() < son and sira == self._sira:
                time.sleep(.2)
                h = self._bul(once, on, exe, _MAGAZA if oyun else ())      # oyun beklenir, mağazanın "Başlatılıyor" penceresi değil
                if not h:
                    continue
                time.sleep(.5)             # pencere kendi yerini ayarlasın, sonra taşınsın
                yerlestir(h, ekran, site)
                self._acik[ac] = h, _surec(h)
                fare.imlec_goturu(ekran)
                bitti.set()
                izle = time.time() + YERLESME_SN
                while not site and time.time() < izle and sira == self._sira and U.IsWindow(h):
                    time.sleep(.2)
                if site or U.IsWindow(h) or ac not in self._acik:      # sonuncusu: telefondan kapatıldı
                    return
                once.discard(h)            # açılış resmiymiş: asıl pencereyi aramayı sürdür
            if not bitti.is_set():
                write_log(f"Ekranda aç: pencere bulunamadı ({ac})")
        except Exception as e:
            write_log(f"Ekranda aç ({ac}): {e!r}")

    @staticmethod
    def _bul(once, on, exe, haric=()):
        """Açılıştan sonra beliren pencere; yoksa zaten açıkken öne gelen (tek kopya çalışan uygulama)."""
        uygun = lambda h: _asil_pencere(h) and (not exe or _exe(h) == exe) and not (haric and _exe(h) in haric)
        yeni = next((h for h in fare._pencereler() if h not in once and uygun(h)), None)
        if yeni or exe:
            return yeni
        h = U.GetForegroundWindow()
        return h if h and h != on and uygun(h) else None

    def _onceki(self, ac):
        h, surec = self._acik.get(ac, (None, 0))
        return h if h and U.IsWindow(h) and U.IsWindowVisible(h) and _surec(h) == surec else None
