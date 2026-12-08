"""Kaydırıcı yardımcıları (hız, yoğunluk) ve SceneView: Önizleme ve Yerleşim tuvalini çizer, sürüklemeyi yönetir.

Bağlı olduğu modüller: ayarlar, tema, parcaciklar, yerlesim
"""

import math

try:
    import tkinter as tk
except ImportError:  # sadece efekt testleri için
    tk = None

from .ayarlar import to_hex
from .tema import _mixhex, ACC, ACC_H, CANVAS_BG, CARD, CARD2, FONT_S, GRID1, GRID2, GRID3, LINE, MUTED, PINK, TXT
from .parcaciklar import draw_tick, popup_menu
from .yerlesim import SCENE_H, SCENE_W


# ----------------------------------------------------------------------------
# Uygulama
# OpenRGB ile motor iş parçacığı ve cihaz kanalları konuşur; arayüz sadece çizer.
# Arayüz motora self.cmds ile komut yollar, motor arayüze self.uiq ile haber verir.
# ----------------------------------------------------------------------------
SLIDER_INFO = {
    "speed": "Hız: efektin ne kadar hızlı aktığı ya da değiştiği. %1 çok yavaş, %100 en hızlı.",
    "bright": "Parlaklık: bütün cihazların genel ışık gücü. %0'da ışıklar söner; cihaz başına parlaklığı "
              "Cihazlar sayfasından ayrıca ayarlayabilirsin.",
    "intensity": "Yoğunluk: ışığın bir LED'den diğerine geçişi. %100'de ışık LED'den LED'e keskin atlar; "
                 "düşürdükçe yeni LED yumuşakça yanar, geride kalan LED yavaşça söner (iz bırakır). "
                 "Ölçek eşit aralıklıdır: her %10 benzer bir fark yaratır.",
}


# Kaydırıcıların %100 değeri (Ayarlar > Hız, parlaklık ve yoğunluk > ⚙). App açılışta ayarlardan doldurur.
#   speed_ms:     %100 hızda efektin bir turu (temel 1 sn'lik döngü) kaç ms sürer   (varsayılan 333 ms = 3 kat hız)
#   bright:       %100 parlaklık LED'lerin gerçek gücünün yüzde kaçı                 (varsayılan %100)
#   intensity_ms: %100 yoğunlukta LED'in sönme süresi (ms; 0 = anında)              (varsayılan 0)
# Kaydırıcının en küçük ucu (13.4): speed_min_ms (%1 hızda bir tur), bright_min (%0 parlaklık), intensity_min_ms (%1 yoğunlukta sönme)
SLIDER_MAX_DEFAULT = {"speed_ms": 333, "bright": 100, "intensity_ms": 0,
                      "speed_min_ms": 9990, "bright_min": 0, "intensity_min_ms": 1800}
SLIDER_MAX = dict(SLIDER_MAX_DEFAULT)
SLIDER_MAX_LIMITS = {"speed_ms": (50, 5000), "bright": (5, 100), "intensity_ms": (0, 2000),
                     "speed_min_ms": (50, 60000), "bright_min": (0, 100), "intensity_min_ms": (0, 10000)}


def set_slider_max(d):
    """Ayarlardaki değerleri sınırlar içinde SLIDER_MAX'a yazar (yerinde: bütün modüller aynı sözlüğü görür)."""
    d = dict(d or {})
    for k, (lo, hi) in SLIDER_MAX_LIMITS.items():
        dflt = SLIDER_MAX_DEFAULT[k]
        if k == "speed_min_ms" and k not in d:          # eski ayar: %1 hız, %100'ün otuzda biriydi
            dflt = SLIDER_MAX["speed_ms"] * 30
        try:
            v = float(d.get(k, dflt))
        except (TypeError, ValueError):
            v = dflt
        SLIDER_MAX[k] = int(round(max(lo, min(hi, v))))
    # en küçük uç en büyüğü geçemez (hız ve yoğunlukta büyük sayı = daha yavaş / daha uzun iz)
    SLIDER_MAX["speed_min_ms"] = max(SLIDER_MAX["speed_min_ms"], SLIDER_MAX["speed_ms"])
    SLIDER_MAX["bright_min"] = min(SLIDER_MAX["bright_min"], SLIDER_MAX["bright"])
    SLIDER_MAX["intensity_min_ms"] = max(SLIDER_MAX["intensity_min_ms"], SLIDER_MAX["intensity_ms"])
    return dict(SLIDER_MAX)


def intensity_tau(pct):
    """Yoğunluk %'sini geçiş süresine (sn) çevirir. Logaritmik: her %10 adım gözle benzer bir fark yaratır
    (eski doğrusal hesapta %80'in üstü neredeyse aynı görünüyordu). %100 = SLIDER_MAX['intensity_ms']
    (varsayılan 0 = anında), %1 ≈ 1.8 sn iz."""
    pct = max(1.0, min(100.0, float(pct)))
    hi, lo = SLIDER_MAX["intensity_ms"] / 1000, SLIDER_MAX["intensity_min_ms"] / 1000     # %100 ve %1'deki süre
    if pct >= 99.5 or lo <= hi:
        return hi
    a = max(0.012, hi)
    return max(hi, a * (max(lo, a) / a) ** ((100 - pct) / 99))


def _speed_range():
    smax = 1000.0 / max(1, SLIDER_MAX["speed_ms"])
    smin = 1000.0 / max(1, SLIDER_MAX["speed_min_ms"])       # varsayılanda %100'ün otuzda biri (0.1 - 3.0 kat)
    return min(smin, smax * 0.999), smax


def speed_from_pct(pct):
    lo, hi = _speed_range()
    return lo + (hi - lo) * (max(1, min(100, pct)) - 1) / 99


def pct_from_speed(speed):
    lo, hi = _speed_range()
    return int(round(1 + (max(lo, min(hi, speed)) - lo) / (hi - lo) * 99))


def bright_from_pct(pct):
    """Parlaklık kaydırıcısı (%) -> gerçek parlaklık (0-1): %100 = SLIDER_MAX['bright']."""
    lo, hi = SLIDER_MAX["bright_min"], SLIDER_MAX["bright"]
    return (lo + (hi - lo) * max(0.0, min(100.0, float(pct))) / 100) / 100


def fit_dots(pos, box, gap=1.5):
    """Çizim için LED konumları ve yarıçap. Kenara çok yakın LED'ler (ör. elle konumlanmış fare LED'leri kutunun
    tam kenarında) yarıçapları kadar içeri alınır: nokta kutunun çizgisine ve üstteki başlığa taşmaz (12.8).
    Motorun kullandığı konumlar değişmez; yalnızca çizim."""
    if not pos:
        return pos, 2.0
    x, y, w, h = box
    far = (x - 1e6, y - 1e6, w + 2e6, h + 2e6)
    r = min(dot_radius(pos, far), max(1.0, min(w, h) * 0.45))     # yalnızca komşulara göre
    m = r + gap
    cx, cy = x + w / 2, y + h / 2
    dx = max(abs(px - cx) for px, _ in pos)
    dy = max(abs(py - cy) for _, py in pos)
    kx = min(1.0, max(0.0, w / 2 - m) / dx) if dx > 1e-9 else 1.0
    ky = min(1.0, max(0.0, h / 2 - m) / dy) if dy > 1e-9 else 1.0
    if kx >= 1.0 and ky >= 1.0:
        return pos, dot_radius(pos, box)
    new = [(cx + (px - cx) * kx, cy + (py - cy) * ky) for px, py in pos]
    return new, dot_radius(new, box)


def dot_radius(pos, box):
    """LED noktasının yarıçapı (yerleşim birimi): komşu LED'e değmez ve cihaz kutusunun dışına taşmaz."""
    if not pos:
        return 2.0
    x, y, w, h = box
    pts = pos if len(pos) <= 400 else pos[::max(1, len(pos) // 400)]
    uniq = list(dict.fromkeys((round(px, 2), round(py, 2)) for px, py in pts))
    nn = float("inf")
    for i, (ax, ay) in enumerate(uniq):
        for bx, by in uniq[i + 1:]:
            d = math.hypot(ax - bx, ay - by)
            if d < nn:
                nn = d
    edge = min(min(px - x, x + w - px, py - y, y + h - py) for px, py in uniq)
    r = min(nn * 0.42, max(1.0, edge) * 0.9, 22.0)
    return max(1.0, r)


class SceneView:
    """Cihazları yerleşimdeki yerlerinde, LED'leri canlı renkleriyle çizer. editable=True ise sürüklenebilir."""

    def __init__(self, app, parent, editable=False, selectable=False):
        """editable: Yerleşim sayfası (sürükle, seç, ⚙). selectable: Önizleme sayfası (yalnızca seç ve grupla;
        seçim app.preview_multi, gruplar app.preview_groups, cihaza özel mod app.zone_modes)."""
        self.app, self.editable, self.selectable = app, editable, selectable and not editable
        self.canvas = tk.Canvas(parent, bg=CANVAS_BG, highlightthickness=0, height=280)
        self.canvas.pack(fill="both", expand=True)
        self.key = None
        self.dots, self.last, self.scene, self.tags = {}, {}, [], {}
        self.sel = None
        self.drag = None
        self.geo = (1.0, 0.0, 0.0)
        self.band = None          # alan seçimi: [x0, y0, dikdörtgen, ctrl, önceki seçim]
        self.canvas.bind("<Configure>", lambda e: self.invalidate())
        self.canvas.bind("<Motion>", self._hover_motion, add="+")      # başlık kartı ipucu
        self.canvas.bind("<Leave>", lambda e: (setattr(self, "_tip_key", None), self._hide_tip()), add="+")
        if self.selectable:
            self.canvas.bind("<ButtonPress-1>", self._press_select)
        if editable:
            self.canvas.bind("<ButtonPress-1>", self._press)
        if self.selectable or editable:
            self.canvas.bind("<B1-Motion>", self._motion)
            self.canvas.bind("<ButtonRelease-1>", self._release)
            self.canvas.bind("<ButtonPress-3>", self._press3)       # sağ tuş: alan seç, bırakınca hızlı menü
            self.canvas.bind("<B3-Motion>", self._motion3)
            self.canvas.bind("<ButtonRelease-3>", self._release3)
            for seq in ("<Control-a>", "<Control-A>"):
                self.canvas.bind(seq, self._select_all)
            self.canvas.bind("<Enter>", self._grab_focus, add="+")

    # ---- seçim: Ctrl+A ve fareyle alan seçimi (iki sayfada da) ----
    def _apply_sel(self, ids):
        if self.selectable:
            self.app._pv_select(set(ids))
        else:
            self.app._layout_select(set(ids))
        self.key = None

    def _grab_focus(self, e=None):
        """Fare tuvalin üstündeyken Ctrl+A çalışsın (yazı kutusu odaktaysa odağı çalma)."""
        try:
            f = self.canvas.focus_get()
            if f is None or f.winfo_class() not in ("Entry", "Text", "Spinbox"):
                self.canvas.focus_set()
        except Exception:
            pass

    def _select_all(self, e=None):
        self._apply_sel(t["id"] for t in self.scene)
        return "break"

    def _start_band(self, e, ctrl):
        self.band = [e.x, e.y, None, ctrl, set(self._selset())]

    def _band_ids(self, x0, y0, x1, y1):
        """Alanın içine herhangi bir yeri giren kutular."""
        s, ox, oy = self.geo
        ax0, ax1 = (min(x0, x1) - ox) / s, (max(x0, x1) - ox) / s
        ay0, ay1 = (min(y0, y1) - oy) / s, (max(y0, y1) - oy) / s
        return {t["id"] for t in self.scene
                if t["box4"][0] <= ax1 and t["box4"][0] + t["box4"][2] >= ax0
                and t["box4"][1] <= ay1 and t["box4"][1] + t["box4"][3] >= ay0}

    def _band_motion(self, e):
        b = self.band
        if b[2] is None:
            if abs(e.x - b[0]) < 4 and abs(e.y - b[1]) < 4:
                return
            b[2] = self.canvas.create_rectangle(b[0], b[1], e.x, e.y, outline=ACC_H, dash=(4, 3), width=1)
        self.canvas.coords(b[2], b[0], b[1], e.x, e.y)

    def _band_release(self, e):
        b, self.band = self.band, None
        if b[2] is None:                     # sürüklemeden boşluğa tıkladı: Ctrl yoksa seçim temizlenir
            if not b[3]:
                self._apply_sel(set())
            return
        self.canvas.delete(b[2])
        ids = self._band_ids(b[0], b[1], e.x, e.y)
        self._apply_sel((b[4] | ids) if b[3] else ids)

    # ---- sağ tuş: basılı tutup alan seç, bırakınca seçililer için hızlı menü ----
    def _press3(self, e):
        self.canvas.focus_set()
        self.drag = None
        self._start_band(e, bool(getattr(e, "state", 0) & 0x0004))

    def _motion3(self, e):
        if self.band:
            self._band_motion(e)

    def _release3(self, e):
        b = self.band
        if b is not None and b[2] is not None:          # alan seçti
            self._band_release(e)
        else:                                           # tek tıklama: tıklanan kutu seçili değilse onu seç
            self.band = None
            idx = self._hit(e.x, e.y)
            if idx is not None:
                zid = self.scene[idx]["id"]
                if zid not in self._selset():
                    if self.selectable:
                        g = self.app._pv_group_of(zid)
                        self._apply_sel(set(g["members"]) if g else {zid})
                    else:
                        self._apply_sel({zid})
        items = self.app._pv_menu_items() if self.selectable else self.app._layout_menu_items()
        self.last_menu = items
        popup_menu(self.canvas, items, getattr(e, "x_root", 0), getattr(e, "y_root", 0))

    def invalidate(self):
        self.key = None

    def draw(self, scene, preview):
        cv = self.canvas
        W, H = max(cv.winfo_width(), 200), max(cv.winfo_height(), 150)
        groups = tuple((g["id"], g["name"], tuple(g["members"])) for g in getattr(self.app, "layout_groups", []))
        if self.selectable:
            groups = tuple((g["id"], g["name"], tuple(g["members"])) for g in getattr(self.app, "preview_groups", []))
            groups += (tuple(sorted((getattr(self.app, "zone_modes", None) or {}).items())),)
        key = (W, H, frozenset(self._selset()) if (self.editable or self.selectable) else None, groups,
               getattr(self.app, "layout_center", None),
               tuple((t["id"], t["label"], tuple(round(v, 1) for v in t["box4"]),
                      tuple(round(c, 1) for p in t["pos"][:2] + t["pos"][-1:] for c in p)) for t in scene))
        if key != self.key:
            self._rebuild(scene, W, H)
            self.key = key
        for tid, dots in self.dots.items():
            cols = preview.get(tid)
            if not cols:
                continue
            for dot, c in zip(dots, cols):
                hx = to_hex(c)
                if self.last.get(dot) != hx:
                    cv.itemconfigure(dot, fill=hx)
                    self.last[dot] = hx

    def _selset(self):
        return getattr(self.app, "preview_multi" if self.selectable else "layout_multi", set())

    def _groups(self):
        return getattr(self.app, "preview_groups" if self.selectable else "layout_groups", [])

    def _press_select(self, e):
        """Önizleme: kutuya / kutucuğa tıklayınca seç ya da seçimden çıkar (grup üyeleri birlikte)."""
        self.canvas.focus_set()
        idx = self._hit(e.x, e.y)
        if idx is None:
            self._start_band(e, bool(getattr(e, "state", 0) & 0x0004))
            return
        else:
            self.app._pv_toggle(self.scene[idx]["id"])
        self.key = None

    def _rebuild(self, scene, W, H):
        cv = self.canvas
        cv.delete("all")
        self.dots, self.last, self.tags, self.scene = {}, {}, {}, list(scene)
        s = min((W - 30) / SCENE_W, (H - 30) / SCENE_H)
        ox, oy = (W - SCENE_W * s) / 2, (H - SCENE_H * s) / 2
        self.geo = (s, ox, oy)
        # başlık kartı pencereyle ölçeklenir: kutular arasındaki boşluğa (yerleşimde ~30 birim) sığsın
        self.HEAD = int(max(14, min(24, round(25 * s))))
        self.CHK = self.HEAD - 6
        self.HEAD_FONT = ("Segoe UI Semibold", int(max(7, min(10, self.HEAD // 2 - 1))))
        self._draw_grid(s, ox, oy)            # 12.8: Önizleme de Yerleşim'le aynı görünür (ızgara, dolu kutular)
        over, self._heads, self._tip_key = [], [], None
        for idx, t in enumerate(scene):
            x, y, w, h = t["box4"]
            tag = f"t{idx}"
            self.tags[tag] = t["id"]
            X, Y = ox + x * s, oy + y * s
            sel = (self.editable or self.selectable) and t["id"] in self._selset()
            cv.create_rectangle(X, Y, X + w * s, Y + h * s, outline=ACC if sel else LINE, width=2 if sel else 1,
                                fill=CARD, tags=(tag,))
            label = t["label"]
            if self.selectable:
                mk = (getattr(self.app, "zone_modes", None) or {}).get(t["id"])
                if mk:
                    label += "  ·  " + self.app._mode_name(mk)
            over.append((tag, X, Y, w * s, label, sel))     # yazı ve kutucuklar en sonda, her şeyin önünde
            for cx, cy, R in t.get("circles") or []:          # ARGB fan halkası çerçeveleri
                CX, CY = ox + cx * s, oy + cy * s
                cv.create_oval(CX - R * s * 1.12, CY - R * s * 1.12, CX + R * s * 1.12, CY + R * s * 1.12,
                               outline=LINE, width=2, tags=(tag,))
                cv.create_oval(CX - R * s * 0.22, CY - R * s * 0.22, CX + R * s * 0.22, CY + R * s * 0.22,
                               fill=CARD2, outline="", tags=(tag,))
            pos, rr = fit_dots(t["pos"], t["box4"])            # noktalar kutunun çizgisine / başlığa taşmaz
            r = max(1.5, rr * s)     # pencere büyüdükçe noktalar da büyür
            dots = []
            for px, py in pos:
                X2, Y2 = ox + px * s, oy + py * s
                dots.append(cv.create_oval(X2 - r, Y2 - r, X2 + r, Y2 + r, fill="#000", outline="", tags=(tag,)))
            self.dots[t["id"]] = dots
        for tag, X, Y, Wpx, label, sel in over:      # başlık kartı: onay kutusu, ad (…), ⚙ — kutunun genişliğinde
            self._draw_head(X, Y, Wpx, label, sel, tag)
        if self.selectable:
            self._draw_groups(s, ox, oy)
        if self.editable:
            self._draw_groups(s, ox, oy)
            self._draw_center(s, ox, oy)      # eksenler ve merkez cihazların ÖNÜNDE çizilir
        try:
            cv.tag_raise("head")              # başlık kartları grup çizgilerinin önünde
        except Exception:
            pass

    HEAD_FONT = ("Segoe UI Semibold", 9)

    def _head_y(self, Y):
        """Başlık kartının üst kenarı: kutunun hemen üstünde (tuvalden taşarsa kutunun içinde)."""
        return Y - self.HEAD if Y - self.HEAD >= 2 else Y

    def _fit_text(self, text, px):
        """Yazıyı px genişliğe sığdırır; uzarsa sonu '…' ile kısalır."""
        try:
            from tkinter import font as tkfont
            f = tkfont.Font(font=self.HEAD_FONT)
            meas = f.measure
        except Exception:
            meas = lambda t: 6 * len(t)
        if px <= 8:
            return ""
        if meas(text) <= px:
            return text
        while text and meas(text + "…") > px:
            text = text[:-1]
        return (text.rstrip() + "…") if text else ""

    def _draw_head(self, X, Y, Wpx, label, sel, tag):
        """Cihazın başlık kartı: kutuyla aynı genişlikte, içinde seçim kutucuğu, cihaz adı (sığmazsa …) ve
        Yerleşim'de ⚙ (LED yerleşimi). Fare başlığın üstündeyken adın tamamı görünür."""
        cv = self.canvas
        hy = self._head_y(Y)
        edit = self.editable or self.selectable
        head_tag = tag + "_head"
        fill = _mixhex(CARD2, ACC, 0.35) if sel else CARD2
        cv.create_rectangle(X, hy, X + Wpx, hy + self.HEAD, fill=fill, outline=ACC if sel else LINE,
                            width=2 if sel else 1, tags=(tag, head_tag, "head"))
        left = X + 4
        if edit:
            c0 = self._chk_rect(X, Y)
            cv.create_rectangle(*c0, fill=ACC if sel else CARD, outline=ACC_H if sel else LINE, tags=(tag, head_tag, "head"))
            if sel:
                draw_tick(cv, c0[0], c0[1], c0[2] - c0[0], tags=(tag, head_tag, "head"))
            left = c0[2] + 5
        right = X + Wpx - 4
        if self.editable:
            g0 = self._gear_rect(X, Y, Wpx)
            cv.create_rectangle(*g0, fill=CARD, outline=LINE, tags=(tag, head_tag, "head"))
            cv.create_text((g0[0] + g0[2]) / 2, (g0[1] + g0[3]) / 2, text="⚙", fill=TXT,
                           font=("Segoe UI Symbol", self.HEAD_FONT[1]), tags=(tag, head_tag, "head"))
            right = g0[0] - 4
        short = self._fit_text(label, right - left)
        cv.create_text(left, hy + self.HEAD / 2, text=short, anchor="w", fill=TXT if sel else MUTED,
                       font=self.HEAD_FONT, tags=(tag, head_tag, "head"))
        if short != label:                       # kısaldıysa: üstüne gelince tam ad (_hover_motion)
            self._heads.append(((X, hy, X + Wpx, hy + self.HEAD), label))

    def _hover_motion(self, e):
        """Fare bir başlık kartının üstündeyse kısaltılmış adın tamamını gösterir. Öğe bağlantısı (tag_bind
        Enter/Leave) KULLANMA: ipucu çizilince Tk 'current' öğeyi yeniden seçer, Enter/Leave sonsuz döngüye
        girip arayüz donuyordu (12.3'te 'üstüne gelince çöktü')."""
        hit = next((h for h in getattr(self, "_heads", []) if h[0][0] <= e.x <= h[0][2] and h[0][1] <= e.y <= h[0][3]),
                   None)
        key = hit[0] if hit else None
        if key == getattr(self, "_tip_key", None):
            return
        self._tip_key = key
        if hit:
            self._show_tip(hit[1], hit[0][0], hit[0][1])
        else:
            self._hide_tip()

    def _show_tip(self, text, x, y):
        cv = self.canvas
        self._hide_tip()
        try:
            tid = cv.create_text(x + 4, y - 4, text=text, anchor="sw", fill=TXT, font=self.HEAD_FONT, tags=("tip",),
                                 state="disabled")
            bb = cv.bbox(tid)
            if bb and bb[1] < 0:                  # tuvalin üstüne taşarsa başlığın altında
                cv.move(tid, 0, self.HEAD + 8 + (bb[3] - bb[1]))
                bb = cv.bbox(tid)
            W = cv.winfo_width()
            if bb and W > 1 and bb[2] > W - 2:
                cv.move(tid, W - 2 - bb[2], 0)
                bb = cv.bbox(tid)
            if bb:
                r = cv.create_rectangle(bb[0] - 6, bb[1] - 3, bb[2] + 6, bb[3] + 3, fill=CARD, outline=ACC,
                                        tags=("tip",), state="disabled")
                cv.tag_raise(tid, r)
        except Exception:
            pass

    def _hide_tip(self):
        try:
            self.canvas.delete("tip")
        except Exception:
            pass

    CHK = 15
    HEAD = CHK + 8                # başlık kartının yüksekliği (px)

    def _chk_rect(self, X, Y):
        hy = self._head_y(Y) + 3
        return (X + 3, hy, X + 3 + self.CHK, hy + self.CHK)

    def _gear_rect(self, X, Y, Wpx):
        hy = self._head_y(Y) + 3
        return (X + Wpx - 3 - self.CHK, hy, X + Wpx - 3, hy + self.CHK)

    def _draw_groups(self, s, ox, oy):
        """Grupları kesik çizgili çerçeveyle gösterir."""
        cv = self.canvas
        by_id = {t["id"]: t for t in self.scene}
        for g in self._groups():
            boxes = [by_id[m]["box4"] for m in g["members"] if m in by_id]
            if not boxes:
                continue
            x0 = min(b[0] for b in boxes) - 10
            y0 = min(b[1] for b in boxes) - 6 - (getattr(self, "HEAD", 0) + 2) / s   # başlık kartı da içeride
            x1 = max(b[0] + b[2] for b in boxes) + 10
            y1 = max(b[1] + b[3] for b in boxes) + 10
            cv.create_rectangle(ox + x0 * s, oy + y0 * s, ox + x1 * s, oy + y1 * s, outline=PINK, dash=(5, 4),
                                width=1)
            cv.create_text(ox + x0 * s + 4, oy + y1 * s + 3, text="▣ " + g["name"], anchor="nw", fill=PINK,
                           font=FONT_S)

    def _draw_grid(self, s, ox, oy):
        """Grafik kâğıdı gibi arka plan: her 50 birimde ince, her 250 birimde belirgin çizgi; merkez işaretli."""
        cv = self.canvas
        W, H = SCENE_W * s, SCENE_H * s
        cv.create_rectangle(ox, oy, ox + W, oy + H, fill=_mixhex(CANVAS_BG, "#000000", 0.2), outline=LINE)
        for k in range(0, int(SCENE_W) + 1, 50):
            x = ox + k * s
            cv.create_line(x, oy, x, oy + H, fill=GRID1 if k % 250 else GRID2)
        for k in range(0, int(SCENE_H) + 1, 50):
            y = oy + k * s
            cv.create_line(ox, y, ox + W, y, fill=GRID1 if k % 250 else GRID2)

    def _draw_center(self, s, ox, oy):
        cv = self.canvas
        W, H = SCENE_W * s, SCENE_H * s
        mx, my = getattr(self.app, "layout_center", (SCENE_W / 2, SCENE_H / 2))
        cx, cy = ox + mx * s, oy + my * s
        cv.create_line(cx, oy, cx, oy + H, fill=GRID3, dash=(6, 4), tags=("center",))
        cv.create_line(ox, cy, ox + W, cy, fill=GRID3, dash=(6, 4), tags=("center",))
        cv.create_oval(cx - 9, cy - 9, cx + 9, cy + 9, outline=ACC_H, width=2, fill=CANVAS_BG, tags=("center",))
        cv.create_oval(cx - 3, cy - 3, cx + 3, cy + 3, fill=ACC_H, outline="", tags=("center",))
        cv.create_text(cx + 12, cy - 12, text="MERKEZ", anchor="sw", fill=ACC_H, font=FONT_S, tags=("center",))

    def _hit(self, ex, ey):
        s, ox, oy = self.geo
        sx, sy = (ex - ox) / s, (ey - oy) / s
        for idx in range(len(self.scene) - 1, -1, -1):
            x, y, w, h = self.scene[idx]["box4"]
            top = max(8, (self.HEAD + 2) / s)       # başlık kartı da kutuya dahil
            if x - 8 <= sx <= x + w + 8 and y - top <= sy <= y + h + 8:
                return idx
        return None

    def _press(self, e):
        self.canvas.focus_set()
        s, ox, oy = self.geo
        mx, my = getattr(self.app, "layout_center", (SCENE_W / 2, SCENE_H / 2))
        if math.hypot(e.x - (ox + mx * s), e.y - (oy + my * s)) <= 12:      # merkez işaretini tut
            self.drag = [e.x, e.y, "center", 0.0, 0.0]
            return
        idx = self._hit(e.x, e.y)
        ctrl = bool(getattr(e, "state", 0) & 0x0004)
        multi = getattr(self.app, "layout_multi", set())
        if idx is None:
            self.drag = None
            self._start_band(e, ctrl)
            return
        zid = self.scene[idx]["id"]
        x, y, w, h = self.scene[idx]["box4"]
        X, Y = ox + x * s, oy + y * s
        c0, g0 = self._chk_rect(X, Y), self._gear_rect(X, Y, w * s)
        if c0[0] - 2 <= e.x <= c0[2] + 2 and c0[1] - 2 <= e.y <= c0[3] + 2:     # seçim kutucuğu
            self.drag = None
            self.app._layout_toggle(zid)
            return
        if g0[0] - 2 <= e.x <= g0[2] + 2 and g0[1] - 2 <= e.y <= g0[3] + 2:
            self.drag = None
            self.app._layout_select({zid})
            self.app._led_editor(zid)
            return
        if ctrl:                                     # Ctrl + tıklama: seçime ekle / çıkar
            self.drag = None
            self.app._layout_toggle(zid)
            return
        if zid in multi and len(multi) > 1:          # seçili gruptan birini tuttu: hepsi birlikte taşınır
            ids = [z for z in multi if any(t["id"] == z for t in self.scene)]
        else:
            ids = [zid]
            self.app._layout_select({zid})
        self.app.layout_sel = zid
        self.drag = [e.x, e.y, ids, 0.0, 0.0]
        self.key = None

    def _motion(self, e):
        if self.band:
            self._band_motion(e)
            return
        if not self.drag:
            return
        dx, dy = e.x - self.drag[0], e.y - self.drag[1]
        self.drag[0], self.drag[1] = e.x, e.y
        self.drag[3] += dx
        self.drag[4] += dy
        if self.drag[2] == "center":
            self.canvas.move("center", dx, dy)
            return
        rev = {v: k for k, v in self.tags.items()}
        for zid in self.drag[2]:
            if zid in rev:
                self.canvas.move(rev[zid], dx, dy)

    def _release(self, e):
        if self.band:
            self._band_release(e)
            return
        if self.drag and self.drag[2] == "center":
            s, ox, oy = self.geo
            self.app._move_center((e.x - ox) / s, (e.y - oy) / s)
            self.drag = None
            return
        if self.drag and (abs(self.drag[3]) > 0 or abs(self.drag[4]) > 0):
            s = self.geo[0]
            self.app._move_boxes(self.drag[2], self.drag[3] / s, self.drag[4] / s)
        self.drag = None
