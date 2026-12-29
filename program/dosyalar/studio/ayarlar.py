"""Ayarlar dosyası (DEFAULTS, load_settings, save_settings), program sürümü (APP_VERSION),
Türkçe sıralama (tr_key) ve OpenRGB cihaz taraması (scan_devices).

Bağlı olduğu modüller: efektler, temel, tepkiler
"""

import json
import os
import shutil
from types import SimpleNamespace

from .temel import clamp
from .efektler import RainbowWave
from .tepkiler import lock_led_map, norm_led_name
from .tuslar import layout_iso


APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # program/ klasörü
# Kullanıcının açtığı klasör: içinde yalnızca RGB Studio.exe ve dosyalar/ (APP_DIR) durur (13.3)
ROOT_DIR = os.path.dirname(APP_DIR) if os.path.basename(APP_DIR).lower() == "dosyalar" else APP_DIR
SETTINGS_FILE = os.path.join(APP_DIR, "rgb_studio_ayarlar.json")

# ----------------------------------------------------------------------------
# Ayarlar
# ----------------------------------------------------------------------------
SETTINGS_VERSION = 5
DEFAULTS = {
    "version": SETTINGS_VERSION,
    "host": "127.0.0.1", "port": 6742,
    "c1": [139, 92, 246], "c2": [217, 70, 239],
    "speed": 1.0, "brightness": 100,
    "effect": RainbowWave.name,
    "selected": [],        # aktif bölgeler
    "kb_layout": "",         # klavye düzeni (tuslar.LAYOUTS); "": Windows'un düzeni
    "phone_remote": False,   # telefondan kontrol (kapalıyken ağa açılmaz)
    "phone_host": "",        # telefon adresi: "" = kendiliğinden (yerel_ip), yoksa telefon.adresler()'den biri
    "phone_power": False,    # telefon bilgisayarı uyutabilsin / kapatabilsin
    "phone_mouse": False,    # telefon fareyi ve klavyeyi kullanabilsin (fare.py)
    "phone_files": False,    # telefon pano ve dosya aktarabilsin (aktarim.py)
    "phone_uac": False,      # ... yönetici izni (UAC) ekranında da (izin_ekrani.py)
    "screen_items": [{"ad": "YouTube", "ac": "https://www.youtube.com/"}],      # telefondaki Ekran sayfasının kısayolları (ekranda.py)
    "kipler": [{"id": "oyun", "ad": "Oyun modu", "isik": "kapali", "duvar": ["#000000"] * 8, "ac": []}],      # Modlar sayfası (kipler.py)
    "deste_semalar": [],     # tuş ızgarasının kayıtlı düzenleri: tek sayfa ya da bütün sayfalar (deste.py)
    "deste": {"yatay": True, "gecis_dikey": False, "boy": "5x3", "boylar": [], "programlar": [], "yan": None, "acik": True, "karart": 5, "karanlik_saat": False, "saat_kay": "yatay", "saat_x": 50, "saat_y": 50, "saat_boy": 22, "saat_isik": 54, "titre": True, "dongu": True, "onay": True, "tuslar": [      # telefondaki tuş ızgarası (deste.py)
        {"is": "guc", "d": "", "ad": "Işıklar", "simge": "💡", "renk": ""},
        {"is": "kip", "d": "oyun", "ad": "Oyun modu", "simge": "🎮", "renk": ""},
        {"is": "ac", "d": "https://www.youtube.com/", "ad": "YouTube", "simge": "📺", "renk": "", "ekran": 1},
        {"is": "parlaklik", "d": 30, "ad": "Kısık", "simge": "🌙", "renk": ""},
        {"is": "parlaklik", "d": 100, "ad": "Tam ışık", "simge": "☀", "renk": ""},
        {"is": "medya", "d": "onceki", "ad": "Önceki", "simge": "⏮", "renk": ""},
        {"is": "medya", "d": "oynat", "ad": "Oynat", "simge": "⏯", "renk": ""},
        {"is": "medya", "d": "sonraki", "ad": "Sonraki", "simge": "⏭", "renk": ""},
        {"is": "medya", "d": "ses_kis", "ad": "Ses kıs", "simge": "🔉", "renk": ""},
        {"is": "medya", "d": "ses_ac", "ad": "Ses aç", "simge": "🔊", "renk": ""},
        {"is": "sessiz", "d": "", "ad": "Sessiz", "simge": "🔇", "renk": ""},
        {"is": "bilgisayar", "d": "uyut", "ad": "Uyut", "simge": "💤", "renk": ""}]},
    "kip_onceki": None,      # şemalı mod açıkken önceki ışıklar (kipler.py)
    "phone_programs": [],    # telefondan açılabilsin diye bilgisayarda elle eklenen programlar: [{"ad", "ac"}] (ekranda.py)
    "phone_tunnel": False,   # ev dışından erişim (uzak.py)
    "phone_note": None,      # telefonun tünel adresini öğrendiği not: {"konu", "anahtar"} (ilk açılışta üretilir)
    "phone_tokens": [],      # eşleşmiş telefonlar: [{"ad", "ozet", "deste": kendi ızgarası (yalnızca senkron kapalıysa)}]
    "known": [],           # görülmüş bölgeler; yeni gelen (ör. RAM) otomatik aktif olur
    "fans": [],            # fan bağlı bölgeler
    "color_order": {},     # {bölge: "BGR"} renk kanalı sırası düzeltmesi
    "fan_cfg": {},         # {fan adı: {"mode", "pct", "preset"}}
    "palette": [{"rgb": [139, 92, 246], "on": True}, {"rgb": [217, 70, 239], "on": True},
                {"rgb": [0, 200, 255], "on": False}, {"rgb": [255, 120, 0], "on": False}],
    "flow": "Ayrı ayrı",   # efekt akışı
    "direction": "Soldan sağa",
    "layout": {},          # {bölge: {"x","y","w","h","vertical","rev"}} yerleşim alanında
    "zone_cfg": {},        # {bölge: {"bright": 0-100}}
    "fan_names": {},       # {fan adı: kullanıcının verdiği ad}
    "hide_idle_fans": False,
    "menu_dar": False,     # sol menü daraltılmış mı
    "isik_panel": 800,     # Işıklar sayfasında sol panelin genişliği (piksel; kenarından sürüklenir)
    "fps": 144,            # motorun kare hızı (yerlesim.FPS_CHOICES)
    "intensity": 100,      # yoğunluk: LED'den LED'e geçişin sertliği (%100 = anında)
    # kaydırıcıların %100 (en büyük) ve en küçük değeri; kaydırıcı ikisinin arasını yüzdeler
    "slider_max": {"speed_ms": 333, "bright": 100, "intensity_ms": 0, "speed_min_ms": 9990, "bright_min": 0,
                   "intensity_min_ms": 1800},
    "color_switch": "list",   # Renk değiştir: "list" atadığım renkler sırayla, "random" rastgele
    "react_light": {"kb": None, "ms": None},     # tuş ışığı tepkisinin rengi [r, g, b]; None = tepki renklerinden kendisi seçer
    "react_time": {"kb": None, "ms": None},      # tuş ışığının süresi (sn); None = türün kendi süresi (tepkiler.react_life)
    "react_colors": [[255, 0, 0], [255, 140, 0], [255, 230, 0], [0, 220, 0], [0, 200, 255], [139, 92, 246]],
    "lock_keys": {"caps": False, "num": False, "scroll": False},
    "lock_color": [0, 255, 140],
    "ttb_auto": False,       # görev çubuğu görünümü açık: TranslucentTB RGB Studio ile açılıp kapanır (gorev_cubugu.py)
    "renk_kaynak": "",       # renk uyumu: "" kapalı | "duvar" | "tema" (Kopru._renk_uygula)
    "renk_son": None,        # duvar kağıdında bulunan son [birinci, ikinci] renk; açılışta tema hemen o renkte gelsin
    "renk_gorev": None,      # görev çubuğunun boyanmadan önceki renkleri; None = boyalı değil
    "duvar_oto": True,       # ekran takılıp çıkarılınca o ekran sayısına uyan duvar kağıdına geçilir (Kopru._duzen_bak)
    "duvar_duzen": {},       # {"son": ekran sayısı, ekran.anahtar: o dizilişte son kullanılan duvar-studio-* klasörü}
    "we_path": "",           # Wallpaper Engine klasörü (Tema sayfası); boş = Steam'den bulunur
    "dpi": {},               # fare DPI kademeleri (dpi.py)
    "keys": {"on": False, "profiles": [], "macros": []},     # tuş atamaları ve makrolar (tuslar.py)
    "hotkeys": [],                   # kısayol tuşları [{"keys": ["ctrl", "m"], "action": "mode" | "color"}]
    "lock_flash": True,              # kilit tuşu açılıp kapanınca kısa yanıp sönsün (12.6)
    "lock_flash_color": [255, 255, 255],
    "oyun_isik": {},                 # oyuna tepki veren ışıklar (oyun_isik.py): açık mı, sunucunun gizli anahtarı
    "oyun_tepki": {},                # ... hangi tepkiler açık {oyun_isik.OYUN_TEPKILERI anahtarı: bool}, "haric": {tepki: yanmayan bölgeler}
    "mode": "",            # aktif mod anahtarı: "b:<hazır mod adı>" ya da "c:<kendi mod no>"
    "isik_ekran": 0,       # Ekran rengi modunun izlediği ekran (fare.ekranlar sırası; 0 ana ekran)
    "animasyon": {"secim": "Pacman", "dosya": ""},      # Animasyondan ışıklara modu (ekran_rengi.SECIM) ve son seçilen dosyanın adı
    "isi": {"kaynak": "CPU", "alt": 40, "ust": 80, "uyari": False,      # Sıcaklık efekti ve ısı uyarısı (isi.temizle); haric: o uyarının yanmadığı bölgeler
            "uyarilar": {"Ekran kartı": {"acik": False, "derece": 85, "haric": []}, "CPU": {"acik": True, "derece": 85, "haric": []}}},
    "custom_modes": [],    # [{"id", "name", "base", "palette", "speed", "intensity"}]; katmanlı modda base "Atölye" + "tarif" (atolye.py)
    "favorites": [],       # mod anahtarları
    "layout_presets": [],  # [{"name", "fav", "layout", "flow", "direction"}]
    "zone_modes": {},      # cihaza özel mod {bölge: mod anahtarı} (yoksa genel mod)
    "zone_bright": {},     # telefondan bir cihaza / gruba verilen parlaklık {bölge: %}: modun kendi parlaklığının yerine geçer
    "ortak_hiz": False,    # telefondan verilen hız cihaza özel modlarda da geçerli mi
    "hidden_fans": [],
    "orgb_mode": "Tepside küçültülmüş",
    "orgb_watch": True,
    "priority_mode": True,         # ışıkta öncelik bizde: çakışan program varken renkleri sürekli yeniden yaz
    "auto_close_conflicts": False, # çakışan ışık programlarını otomatik kapat
    "audio_auto": False,           # ses çıkışını öncelik sırasına göre otomatik seç (ses_cikis.py)
    "audio_mic": True,             # otomatik geçişte aynı aygıtın mikrofonu da ses girişi olsun
    "audio_mic_once": None,        # {"mic": geçilen mikrofon, "once": ondan önceki giriş}; ses o aygıttan ayrılınca geri alınır
    "audio_order": [],             # ses çıkışı kimlikleri, öncelik sırasıyla
    "audio_hidden": [],            # gizlenen (otomatik geçişte atlanan) ses çıkışları
    "audio_ek": [],                # varsayılan çıkışla aynı anda çalan öteki çıkışlar (coklu_cikis.py)
    "audio_names": {},             # {kimlik: son görülen ad} (takılı olmayan cihazı da adıyla göstermek için)
    "pil_uyari": 25,               # kulaklığın pili bu %'ye inince klavye ışığı uyarır (ses_cikis.PIL_ESIK); 0: kapalı
    "pil_uyarildi": [],            # bu düşüşte uyarısı verilmiş kulaklıklar
    "theme": "Mor",            # hazır tema adı ya da kullanıcı teması adı
    "kendi_dugmeler": [],      # Tema > Kendi düğmelerim: [{"ad", "html", "css"}] (tema.dugme_temizle)
    "kendi_yataylar": [],      # Tema > Kendi kaydırıcılarım: aynı biçimde
    "kendi_dikeyler": [],
    "user_themes": [],         # [{"name", "colors": tema.theme_full biçimi: renkler + bütün görünüm ayarları}]
    "dev_ads": False,          # Geliştirici: reklam alanlarını test için göster (Project Ads hazırlığı)
    "license_key": "",         # Project Ads: destekçi anahtarı (varsa reklam yok)
    "hidden_zones": [],        # Cihazlar sayfasında gizlenen bölgeler
    "layout_center": [500.0, 310.0],
    "scene_size": [1000.0, 620.0],     # sahnenin (cihazların taşınabildiği alanın) boyutu; çerçeve sürüklenir
    "sahne_esya": [],          # sahnedeki ışıksız eşyalar: [{"tur": "ekran" | "kasa", "ad", "boyut", "dik", "kutu": [x, y, en, boy]}] (duzen.py)
    "tray_items": ["power", "next_mode", "favorites"],   # sistem simgesi menüsünde görünecekler
    "kapali": [],              # kapatılan özellikler (ozellikler.py)
    "oto_program": False,      # modlar programa göre kendiliğinden açılsın (kipler.oto_bak)
    "oto_saat": False,         # ... saate göre
    "yokluk": False,           # bilgisayar başında yokken ışıklar kısılsın / sönsün (yokluk.py)
    "yokluk_dk": 10,           # ... kaç dakika dokunulmayınca (yokluk.SURELER)
    "yokluk_isik": "sondur",   # ... "kis" | "sondur"
    "bildirim": False,         # bildirim ışığı özelliği (bildirim.py)
    "isi_uyari": None,         # ısı uyarısı özelliği; None: ilk açılışta ozellikler.yukselt yazar
    "oyun": None,              # oyun ışığı özelliği; None: aynısı
    "bildirim_isik": {},       # ... Işıklar > Mod'da açık mı, uygulamaları, renkleri ve cihazları (bildirim.temizle)
    "mod_renk": {},            # Mod sekmesindeki modların seçilen işaret renkleri {"isi" | "oyun" | "bildirim": "#rrggbb"}; ilk renkleri isiklar.js MODLAR'da
    "katli_paneller": [],      # başlığından kapatılan paneller: "sayfa:panel"
    "ipucu": "soru",           # açıklamalar: "yazi" | "soru" (soru işareti) | "gizli"
    "pawnio_ram": None,        # PawnIO sorusu yanıtlanırken takılı RAM modelleri; None = hiç sorulmadı (Kopru.pawnio_sor)
    "we_var": None,            # Wallpaper Engine son açılışta kurulu muydu (sonradan kurulunca bir kez sorulur)
    "kip_parlak": None,        # mod açıkken ekranların önceki parlaklığı {monitörün anahtarı: %} (kipler.py)
    "kip_eq": None,            # mod açıkken önceki ekolayzır ayarı (Kopru._kip_eq)
    "eq": {},                  # ekolayzır (ekolayzir.eq_temizle)
    "karsilama": False,        # ilk açılış penceresi gösterilsin (karsilama.js); yalnızca hiç ayar dosyası yokken True olur (load_settings)
    "auto_update": True,       # açılışta GitHub'daki yeni sürümü indirip kur
}
PREVIEW_LEDS = 36
AUTO_FAN_LEDS = 60          # LED sayısı girilmemiş ARGB girişine otomatik verilen değer
TEST_LEDS = 120             # LED sayısı bulma testinde açılan kapasite
RESCAN_EVERY = 10.0         # saniye; OpenRGB'de yeni bulunan cihazları yakalamak için
ORDERS = tuple(sorted(("RGB", "RBG", "GRB", "GBR", "BRG", "BGR")))
PERIPHERALS = {"KEYBOARD", "MOUSE", "MOUSEMAT", "HEADSET", "HEADSET_STAND", "GAMEPAD", "KEYPAD", "SPEAKER",
               "MICROPHONE", "ACCESSORY"}
FAN_DEVICE_TYPES = {"MOTHERBOARD", "LEDSTRIP", "COOLER", "CASE", "UNKNOWN"}
FAN_HINTS = ("D_LED", "D LED", "DLED", "ARGB", "ADDRESSABLE", "LED_C", "LED C", "FAN")
DEVICE_TR = {"MOTHERBOARD": "Anakart", "DRAM": "RAM", "GPU": "Ekran kartı", "COOLER": "Soğutucu",
             "LEDSTRIP": "LED şerit", "KEYBOARD": "Klavye", "MOUSE": "Fare", "MOUSEMAT": "Mousepad",
             "HEADSET": "Kulaklık", "HEADSET_STAND": "Kulaklık standı", "GAMEPAD": "Oyun kolu",
             "LIGHT": "Lamba", "SPEAKER": "Hoparlör", "STORAGE": "Disk", "CASE": "Kasa",
             "MICROPHONE": "Mikrofon", "ACCESSORY": "Aksesuar", "KEYPAD": "Tuş takımı"}


def _read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def animasyon_dosyasi():
    """Animasyondan ışıklara modunda seçilen GIF / videonun küçültülmüş kareleri."""
    return os.path.join(os.path.dirname(SETTINGS_FILE), "runtime", "animasyon.bin")


def load_settings():
    s = dict(DEFAULTS)
    s["karsilama"] = not (os.path.exists(SETTINGS_FILE) or os.path.exists(SETTINGS_FILE + ".yedek"))
    try:
        try:
            old = _read_json(SETTINGS_FILE)
        except ValueError:
            old = _read_json(SETTINGS_FILE + ".yedek")   # bozuk dosya: son sağlam kopya (dosya yoksa ilk kurulum)
        if old.get("version") == SETTINGS_VERSION:
            s.update(old)
        else:   # eski sürüm: renk/hız/parlaklık/efekt taşınır, cihaz seçimleri sıfırlanır
            for k in ("c1", "c2", "speed", "brightness", "effect", "host", "port"):
                if k in old:
                    s[k] = old[k]
    except (OSError, ValueError):
        pass
    return s


def save_settings(s):
    """Güvenli yazma: önce geçici dosyaya yazılır, diske işlenir, sonra tek adımda yerine konur. Elektrik kesilir /
    bilgisayar kapanırsa ayar dosyası yarım kalıp sıfırlanmaz; bir önceki sağlam dosya .yedek olarak durur.
    Dönüş: yazıldı mı."""
    tmp = SETTINGS_FILE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(json.dumps(s, ensure_ascii=False, indent=2))      # json.dump parça parça yazdığı için üç kat yavaş
            f.flush()
            os.fsync(f.fileno())
        if os.path.exists(SETTINGS_FILE):
            try:
                _read_json(SETTINGS_FILE)                      # sağlamsa yedeğe kopyala (asıl dosya hiç eksik kalmaz)
                shutil.copy2(SETTINGS_FILE, SETTINGS_FILE + ".yedek")
            except (OSError, ValueError):
                pass
        os.replace(tmp, SETTINGS_FILE)
        return True
    except (OSError, TypeError, ValueError):
        try:
            os.remove(tmp)
        except OSError:
            pass
        return False


TR_ALPHA = "abcçdefgğhıijklmnoöprsştuüvyz"


def tr_key(text):
    """Türkçe alfabeye göre sıralama anahtarı (ç, ğ, ı, ö, ş, ü doğru yerde)."""
    t = str(text).replace("I", "ı").replace("İ", "i").lower()
    key = []
    for ch in t:
        if ch in TR_ALPHA:
            key.append(20 + TR_ALPHA.index(ch))
        elif ch.isdigit():
            key.append(5 + int(ch) if ch in "0123456789" else 15)
        elif ch.isspace():
            key.append(0)
        else:
            key.append(100 + ord(ch))
    return key


def to_hex(c):
    return "#%02x%02x%02x" % tuple(clamp(x) for x in c)


def type_name(obj):
    t = getattr(obj, "type", None)
    return str(getattr(t, "name", t)).upper()


def reorder(c, order):
    if order == "RGB":
        return c
    return tuple(c["RGB".index(ch)] for ch in order)


def matrix_columns(zone):
    """Matris bölge (klavye) ise: (genişlik, yükseklik, led->sütun, led->satır). Değilse None."""
    mm = getattr(zone, "matrix_map", None)
    if type_name(zone) != "MATRIX" or not mm or not mm[0]:
        return None
    n = len(zone.leds)
    h, w = len(mm), len(mm[0])
    col, row = [0] * n, [0] * n
    seen = False
    for r, line in enumerate(mm):
        for c, v in enumerate(line):
            if v is not None and 0 <= v < n:
                col[v], row[v], seen = c, r, True
    # ISO tuşları (Enter'ın solu, sol Shift'in yanı) ABD matrisinde yoktur: (0, 0) kalırsa dalga sol üst köşeden çıkar
    names = {norm_led_name(getattr(l, "name", "")): i for i, l in enumerate(zone.leds)}
    placed = {v for line in mm for v in line}
    for name, left in (("#", "'"), ("\\ (iso)", "left shift")):
        i, j = names.get(name), names.get(left)
        if i is not None and i not in placed and j in placed:
            col[i], row[i] = min(w - 1, col[j] + 1), row[j]
            e = names.get("enter")
            if name == "#" and layout_iso() and e in placed and (col[e], row[e]) == (col[i], row[i]):
                col[e] = min(w - 1, col[e] + 1)          # ISO klavyede Enter bir sütun sağdadır, yerinde # (Türkçe Q'da ,) durur
    return (w, h, col, row) if seen else None


def _bolgeler(d, dtype):
    """Cihazın bölgeleri. Her ışığını ayrı bölge veren fare (Rival 3: 4 tek LED) tek bölge olur: sahnede tek fare, LED'leri içinde."""
    if dtype != "MOUSE" or len(d.zones) < 2 or any(type_name(z) == "MATRIX" for z in d.zones):
        return d.zones
    return [SimpleNamespace(name="Whole Mouse", type="LINEAR", matrix_map=None, leds=[l for z in d.zones for l in z.leds])]


def scan_devices(client):
    """OpenRGB cihazlarını tarar. Dönüş: (id -> (cihaz, bölge), arayüz bilgi listesi).
    Aynı isimli cihazlar (ör. 2 RAM) konumlarından ayırt edilir, biri diğerini ezmez."""
    zones, info = {}, []
    used, kind_count = {}, {}
    for di, d in enumerate(client.devices):
        dtype = type_name(d)
        modes = [str(getattr(m, "name", "")).lower() for m in (getattr(d, "modes", None) or [])]
        no_direct = bool(modes) and not any(m in ("direct", "custom") for m in modes)
        dev_index = getattr(d, "id", di)
        offset = 0
        loc = str(getattr(getattr(d, "metadata", None), "location", "") or "")
        base = f"{d.name} @{loc}" if loc else d.name
        used[base] = used.get(base, 0) + 1
        dev_key = base if used[base] == 1 else f"{base} #{used[base]}"
        kind_tr = DEVICE_TR.get(dtype, "Cihaz")
        kind_count[kind_tr] = kind_count.get(kind_tr, 0) + 1
        for z in _bolgeler(d, dtype):
            n = len(z.leds)
            z_start, offset = offset, offset + n
            ztype = type_name(z)
            if hasattr(z, "leds_max"):
                lo, hi = z.leds_min, z.leds_max
            elif ztype not in ("SINGLE", "MATRIX") and dtype in FAN_DEVICE_TYPES:
                lo, hi = 0, 1024          # anakart ARGB (Digital LED) girişleri boyutlandırılabilir
            else:
                lo = hi = n
            if n == 0 and not hi:
                continue
            zid = f"{dev_key}|{z.name}"
            mat = matrix_columns(z)
            zones[zid] = (d, z)
            info.append({
                "zid": zid, "dev": d.name, "zone": z.name, "n": n, "lo": lo or 0, "hi": hi or 0,
                "kind_tr": kind_tr, "kind_no": kind_count[kind_tr], "mat": mat,
                "fan_ok": mat is None and dtype in FAN_DEVICE_TYPES,
                "fan_hint": any(k in z.name.upper() for k in FAN_HINTS),
                "slow": dtype == "DRAM" or no_direct, "dtype": dtype,
                "dev_index": dev_index, "z_start": z_start,
                "group": "Çevre birimleri" if dtype in PERIPHERALS else "Kasa içi",
                # LED adları: tuş tepkileri klavye / fare türüne bakar; kilit tuşları her cihazda aranır
                "keys": {norm_led_name(getattr(l, "name", "")): k for k, l in enumerate(z.leds)},
                "lock_leds": lock_led_map([norm_led_name(getattr(l, "name", "")) for l in z.leds]),
            })
    # aynı türden birden fazla cihaz varsa numarala (RAM 1, RAM 2)
    totals = {}
    for z in info:
        totals[z["kind_tr"]] = max(totals.get(z["kind_tr"], 0), z["kind_no"])
    for z in info:
        z["title"] = f"{z['kind_tr']} {z['kind_no']}" if totals[z["kind_tr"]] > 1 else z["kind_tr"]
    return zones, info


def signature(info):
    return tuple((z["zid"], z["n"]) for z in info)


APP_VERSION = "15.2"
