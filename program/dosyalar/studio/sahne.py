"""Kaydırıcıların yüzde <-> gerçek değer hesapları (hız, parlaklık, yoğunluk) ve LED noktalarını sahnedeki kutuya sığdırma.

Bağlı olduğu modüller: yok
"""

import math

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
