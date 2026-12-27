"""Yerleşim (sahne 1000x620) hesapları: varsayılan yerleşim, LED konumları, ARGB fan halkaları (fan_layout),
akış sırası (projector). Arayüzden bağımsız, saf hesap.

Bağlı olduğu modüller: yok
"""

import math


# ----------------------------------------------------------------------------
# Yerleşim (sahne): cihazların masadaki/kasadaki yeri, efekt akış yönü
# ----------------------------------------------------------------------------

FPS = 144                              # varsayılan kare hızı (ayar: fps)
FPS_CHOICES = (30, 60, 144, 165, 244)  # Sistem > Kare hızı
FLOWS = ("Ayrı ayrı", "Birleşik")                                  # alfabetik
DIRECTIONS = ("Aşağıdan yukarı", "Yukarıdan aşağı", "Sağdan sola", "Soldan sağa", "Merkezden dışa",
              "Dıştan merkeze")                                    # bilerek sabit sıra (alfabetik değil)
SCENE_W, SCENE_H = 1000.0, 620.0          # varsayılan (ve en küçük) sahne
SCENE = [SCENE_W, SCENE_H]                # şu anki sahne: kullanıcı çerçeveyi sürükleyip büyütebilir (ayar scene_size)
SCENE_LIMIT = (8000.0, 5000.0)


def set_scene_size(w, h):
    """Sahne boyutunu sınırlar içinde SCENE'e yazar (yerinde: bütün modüller aynı listeyi görür)."""
    try:
        SCENE[0] = max(SCENE_W, min(SCENE_LIMIT[0], float(w)))
        SCENE[1] = max(SCENE_H, min(SCENE_LIMIT[1], float(h)))
    except (TypeError, ValueError):
        SCENE[:] = [SCENE_W, SCENE_H]
    return list(SCENE)
VIRTUAL = 120               # birleşik akışta tüm cihazlar bu uzunlukta tek bir şerit gibi hesaplanır


FARE_YERI = {"x": 740.0, "y": 450.0, "w": 80.0, "h": 110.0, "vertical": True, "rev": False}


def _fare_bolgeleri(info, existing):
    """Bölgeleri ayrı gelen farede (Rival 3: 4 tek LED) yeri olmayan ya da üst üste duran bölgeleri alt alta dizer."""
    out, fareler = {}, {}
    for z in info:
        if z["dtype"] == "MOUSE" and not z["mat"]:
            fareler.setdefault(z["dev_index"], []).append(z["zid"])
    for zidler in fareler.values():
        dizilecek = [z for z in zidler if z not in existing or box4(existing[z]) == box4(FARE_YERI)]
        if len(zidler) < 2 or (len(dizilecek) == 1 and dizilecek[0] in existing):      # tek başına orada duran elle konmuştur
            continue
        adim = 160.0 / len(zidler)
        for z in dizilecek:
            out[z] = {**FARE_YERI, **existing.get(z, {}), "y": 420.0 + zidler.index(z) * adim, "h": adim - 4, "vertical": False}
    return out


def default_layout(info, existing, fans):
    """Yerleşimi olmayan bölgeler için başlangıç yeri: kasa içi üstte, klavye altta, fare sağında.
    Eski sürümün üst üste kaydettiği fare bölgeleri de yeni yerleriyle döner."""
    out = _fare_bolgeleri(info, existing)
    fan_x, case_i, per_x = 40.0, 0, 860.0
    def is_fan(z):   # motor ilk taradığında fan işaretleri henüz gelmemiş olabilir: girişin adına da bak
        return z["zid"] in fans or (z["fan_ok"] and z["fan_hint"] and z["n"] > 1)

    taken_fan = sum(1 for z in info if z["zid"] in existing and is_fan(z))
    fan_x += taken_fan * 90
    for z in info:
        zid = z["zid"]
        if zid in existing or zid in out:
            continue
        if is_fan(z):
            out[zid] = {"x": fan_x, "y": 40.0, "w": 60.0, "h": 300.0, "vertical": True, "rev": False}
            fan_x += 90
        elif z["group"] == "Kasa içi":
            col, row = divmod(case_i, 4)
            out[zid] = {"x": 330.0 + col * 250, "y": 40.0 + row * 80, "w": 220.0, "h": 50.0,
                        "vertical": False, "rev": False}
            case_i += 1
        elif z["mat"]:
            out[zid] = {"x": 250.0, "y": 420.0, "w": 460.0, "h": 150.0, "vertical": False, "rev": False}
        elif z["dtype"] == "MOUSE":
            out[zid] = dict(FARE_YERI)
        else:
            out[zid] = {"x": per_x, "y": 420.0, "w": 110.0, "h": 60.0, "vertical": False, "rev": False}
            per_x = min(SCENE_W - 120, per_x + 20)
    return out


def box4(box):
    return (box["x"], box["y"], box["w"], box["h"])


def linear_u(n, direction):
    """Tek sıra LED'lerde akış sırası: soldan sağa = LED sırası, merkezden dışa = ortadan (n/2) iki yana."""
    if n <= 1:
        return [0.0] * n
    c = (n - 1) / 2
    out = []
    for i in range(n):
        t = i / (n - 1)
        if direction in ("Sağdan sola", "Aşağıdan yukarı"):
            u = 1 - t
        elif direction == "Merkezden dışa":
            u = abs(i - c) / c
        elif direction == "Dıştan merkeze":
            u = 1 - abs(i - c) / c
        else:
            u = t
        out.append(u)
    return out


def fan_layout(n, box, fan):
    """ARGB fan halkaları. Dönüş: (LED konumları, her LED'in fan içi sırası ve fan LED sayısı,
    halka türü bilgisi [0=iç, 1=dış], çizim için fan çemberleri)."""
    count = max(1, min(n, int(fan.get("count", 3))))
    x, y, w, h = box4(box)
    vertical = h >= w
    cell = (h if vertical else w) / count
    R = max(4.0, min(cell, w if vertical else h) * 0.42)
    per = [n // count] * count
    per[-1] += n - sum(per)
    ring = fan.get("ring", FAN_RINGS[0])
    inner_ratio = float(fan.get("inner", 0.4))
    start = math.radians(float(fan.get("start", -90)))
    sign = 1 if fan.get("cw", True) else -1
    pos, seq, radial, circles = [], [], [], []
    for f in range(count):
        cx = x + w / 2 if vertical else x + cell * (f + 0.5)
        cy = y + cell * (f + 0.5) if vertical else y + h / 2
        k = per[f]
        if ring == "İç + dış" and k > 1:
            if fan.get("inner_leds"):          # kullanıcı fan başına iç halka LED sayısını seçtiyse
                ki = max(1, min(k - 1, int(fan["inner_leds"])))
            else:
                ki = max(1, min(k - 1, int(round(k * inner_ratio))))
            # her LED hangi halkada: sıralı = önce ilk halkanın hepsi, sonra öteki;
            # ardışık = 1. LED ilk halkada, 2. öteki halkada, 3. ilk halkada ... (biri bitince kalanlar ötekine)
            first_inner = fan.get("first", "İç") != "Dış"
            cnt = {0: ki, 1: k - ki}
            a_, b_ = (0, 1) if first_inner else (1, 0)
            rings = []
            if fan.get("order", "Sıralı") == "Ardışık":
                left = dict(cnt)
                turn = a_
                for _ in range(k):
                    if left[turn] == 0:
                        turn = 1 - turn
                    rings.append(turn)
                    left[turn] -= 1
                    turn = 1 - turn
            else:
                rings = [a_] * cnt[a_] + [b_] * cnt[b_]
            seen_ring = {0: 0, 1: 0}
            for j, rg in enumerate(rings):
                q, n_r = seen_ring[rg], cnt[rg]
                seen_ring[rg] += 1
                rad = R * 0.5 if rg == 0 else R
                a = start + sign * 2 * math.pi * q / max(1, n_r)
                pos.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
                seq.append((j, k))
                radial.append(0.0 if rg == 0 else 1.0)
            circles.append((cx, cy, R))
            continue
        elif ring == "İç çerçeve":
            groups = [(k, R * 0.55, 0.0)]
        else:
            groups = [(k, R, 1.0)]
        j = 0
        for cnt, rad, ru in groups:
            for q in range(cnt):
                if k == 1:                    # tek LED (ör. LED_C2): fanın tam ortasında
                    pos.append((cx, cy))
                    seq.append((j, k))
                    radial.append(ru)
                    j += 1
                    continue
                a = start + sign * 2 * math.pi * q / max(1, cnt)
                pos.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
                seq.append((j, k))
                radial.append(ru)
                j += 1
        circles.append((cx, cy, R))
    if box.get("rev"):
        pos.reverse()
        seq.reverse()
        radial.reverse()
    return pos, seq, radial, circles


def custom_positions(n, box):
    """LED yerleşimi penceresinde elle yerleştirilen LED'ler (kutuya göre 0..1). Yoksa None."""
    cp = box.get("custom_pos")
    if not cp or len(cp) != n:
        return None
    x, y, w, h = box4(box)
    return [(x + max(0.0, min(1.0, fx)) * w, y + max(0.0, min(1.0, fy)) * h) for fx, fy in cp]


def mouse_template(n):
    """Fare şablonu: 1 üstte, sağda sıra, 1 altta, solda sıra (saat yönünde, üstten başlar)."""
    if n <= 0:
        return []
    if n < 4:
        return [((i + 0.5) / n, 0.5) for i in range(n)]
    side = (n - 2) // 2
    right, left = side, n - 2 - side
    out = [(0.5, 0.08)]
    out += [(0.9, 0.25 + 0.5 * (i + 0.5) / right) for i in range(right)]
    out += [(0.5, 0.92)]
    out += [(0.1, 0.75 - 0.5 * (i + 0.5) / left) for i in range(left)]
    return out


def ring_template(n):
    return [(0.5 + 0.4 * math.cos(-math.pi / 2 + 2 * math.pi * i / n),
             0.5 + 0.4 * math.sin(-math.pi / 2 + 2 * math.pi * i / n)) for i in range(n)]


def led_positions(n, mat, box):
    """Bölgedeki her LED'in yerleşim alanındaki konumu."""
    custom = custom_positions(n, box)
    if custom is not None:
        return custom
    x, y, w, h = box4(box)
    rev = box.get("rev", False)
    if mat:
        W, H, col, row = mat
        out = []
        for i in range(n):
            c = (W - 1 - col[i]) if rev else col[i]
            if box.get("vertical"):      # döndürülmüş klavye: sütunlar yukarıdan aşağı, satırlar sağdan sola
                out.append((x + (H - 1 - row[i] + 0.5) / H * w, y + (c + 0.5) / W * h))
            else:
                out.append((x + (c + 0.5) / W * w, y + (row[i] + 0.5) / H * h))
        return out
    if n <= 1:
        return [(x + w / 2, y + h / 2)] * n
    out = []
    for i in range(n):
        t = (i + 0.5) / n
        if rev:
            t = 1 - t
        out.append((x + w / 2, y + t * h) if box.get("vertical") else (x + t * w, y + h / 2))
    return out


CENTER_DIRS = ("Merkezden dışa", "Dıştan merkeze")
FAN_RINGS = ("Dış çerçeve", "İç + dış", "İç çerçeve")


def projector(points, direction, center=None):
    """Konumu 0..1 aralığında bir 'akış sırası'na çevirir (seçilen başlangıç ve yöne göre).
    center verilirse merkezden/merkeze yönleri o noktayı merkez alır (yerleşim alanının merkezi)."""
    if not points:
        return lambda px, py: 0.0
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    sw, sh = max(1e-6, x1 - x0), max(1e-6, y1 - y0)
    cx, cy = center if center else ((x0 + x1) / 2, (y0 + y1) / 2)
    # merkeze en yakın LED = başlangıç (0), en uzak = son (1): ışık tam merkezdeki LED'den doğar
    ds = [math.hypot(px - cx, py - cy) for px, py in points]
    dmin = min(ds)
    md = max(1e-6, max(ds) - dmin)
    return {
        "Soldan sağa": lambda px, py: (px - x0) / sw,
        "Sağdan sola": lambda px, py: (x1 - px) / sw,
        "Yukarıdan aşağı": lambda px, py: (py - y0) / sh,
        "Aşağıdan yukarı": lambda px, py: (y1 - py) / sh,
        "Merkezden dışa": lambda px, py: max(0.0, math.hypot(px - cx, py - cy) - dmin) / md,
        "Dıştan merkeze": lambda px, py: 1 - max(0.0, math.hypot(px - cx, py - cy) - dmin) / md,
    }.get(direction, lambda px, py: (px - x0) / sw)
