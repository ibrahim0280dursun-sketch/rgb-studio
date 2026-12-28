"""Kopru'nun Işıklar sayfası: sahne, seçim, modlar, Efekt Atölyesi, palet, yerleşim, gruplar, tepkiler, kısayollar, LED yerleşimi.
Kopru mixin'i: kurallar kopru.py'nin başında, alanlar `Kopru.__init__`'te.

Bağlı olduğu modüller: atolye, ayarlar, deste, efektler, ekran_rengi, modlar, oyunlar, sahne, ses, tarif, tema, tepkiler, vitrin, yerlesim
"""

import base64
import json
import os

from . import atolye, deste, tarif, vitrin
from .ayarlar import animasyon_dosyasi, to_hex, tr_key
from .efektler import color_badge
from .ekran_rengi import AnimasyonIsik, DOSYA_FPS, DUVAR, EKRAN, EkranRengi, SATIR, SECIM, SUTUN
from .modlar import DENEME
from .oyunlar import OYUNLAR
from .sahne import fit_dots, SLIDER_INFO, SLIDER_MAX, SLIDER_MAX_DEFAULT, SLIDER_MAX_LIMITS, pct_from_speed, speed_from_pct
from .ses import AUDIO, FOCUS, THR_STEPS
from .tema import hex_to_rgb
from .tepkiler import (clean_react_time, HOTKEY_ACTIONS, hotkey_label, INPUT, KB_REACTIONS, led_label, MOUSE_REACTIONS, react_life,
                       REACT_MAX, REACT_MIN)
from .yerlesim import box4, DIRECTIONS, fan_layout, FLOWS, led_positions, mouse_template, ring_template, SCENE, set_scene_size


EN_COK_SN = 30              # seçilen GIF / videonun ışıklarda dönen en uzun bölümü


def _rgb(h):
    return tuple(max(0, min(255, int(v))) for v in hex_to_rgb(str(h)))     # "#-1-1-1" gibi taşan değer paleti bozmasın


def _renkler(liste):
    """Sayfadan gelen [{rgb: "#rrggbb", on}] -> App'in palet biçimi."""
    return [{"rgb": _rgb(c["rgb"]), "on": bool(c.get("on", True))} for c in liste or []]


class KopruIsik:
    # ================= Işıklar sayfası =================
    def sahne(self):
        """Sahnedeki kutular ve LED konumları (1000×620'lik alanda). Canlı renkler ayrı gelir (_kare)."""
        a = self._app
        with a.lock:
            scene = a.scene_ui
            center = list(a.layout_center)
            sekil = {z: b["sekil"] for z, b in a.layout.items() if b.get("sekil")}
        self._son_sahne = scene
        return {"en": SCENE[0], "boy": SCENE[1], "merkez": center, "gizli": list(a.s.get("hidden_zones") or []),
                "esyalar": a.s.get("sahne_esya") or [],
                "kutular": [{"id": t["id"], "ad": t["label"], "kutu": [round(v, 1) for v in t["box4"]],
                             "pos": [[round(x, 1), round(y, 1)] for x, y in pos], "r": round(r, 2), "sekil": sekil.get(t["id"]),
                             "daire": [[round(v, 1) for v in c] for c in t.get("circles") or []]}
                            for t in scene for pos, r in [fit_dots(t["pos"], t["box4"])]]}   # noktalar kutudan / başlıktan taşmaz

    def sahne_ac(self, acik):
        self._son_kare = None           # yeni açılan (ya da yenilenen) sayfanın elinde kare yok
        self._sahne_acik = bool(acik)

    def _kare(self):
        """Canlı kare: {bölge: "rrggbb…"} ve sahne değiştiyse y=true (sayfa sahne() ile yeniden alır)."""
        a = self._app
        with a.lock:
            pv, scene = a.preview, a.scene_ui
        try:
            k = {z: bytes(v for c in cols for v in c).hex() for z, cols in pv.items()}
        except (TypeError, ValueError):
            return None
        return {"k": k, "y": scene is not self._son_sahne}

    def isik_ipucu(self):
        """Işıklar sayfası açıkken 2 saniyede bir sorulur."""
        a, ipucu = self._app, ""
        if (a._ses_ister(a.mode_key) or a._ses_ister(DENEME)) and self._acik("sarki"):
            ipucu = AUDIO.error or "♪  Bilgisayarda çalan sesi dinliyor. Bir şarkı aç."
        elif EKRAN.active.is_set() and EKRAN.error or DUVAR.active.is_set() and DUVAR.error:
            ipucu = EKRAN.error or DUVAR.error
        elif EKRAN.active.is_set():
            ipucu = "Ekranda görüntü okunamıyor (korumalı video ya da siyah ekran): son renkler " + \
                ("sesle dalgalanıyor." if self._acik("sarki") else "kısık duruyor.") if EKRAN.siyah else "Ekranın renklerini izliyor."
        elif DUVAR.active.is_set() and DUVAR.siyah:
            ipucu = "Duvar kağıdı siyah görünüyor. Wallpaper Engine açık mı?"
        return {"ipucu": ipucu, "ses_hata": bool(AUDIO.error)}

    def isiklar(self):
        a = self._app
        favs, target = set(a.favorites), a._target_key()
        sel = [z for z in a.layout_multi if z in a.layout]
        dirs = {a._effective_dir(z) for z in sel} if sel else {a.direction}
        groups = []
        for g in sorted(a.layout_groups, key=lambda g: tr_key(g["name"])):
            mk = {a.zone_modes.get(m) for m in g["members"]}
            groups.append({"id": g["id"], "ad": g["name"], "uyeler": list(g["members"]),
                           "adlar": sorted((a._zone_title(m) for m in g["members"]), key=tr_key),
                           "yon": g.get("dir") if g.get("dir") in DIRECTIONS else f"genel ({a.direction.lower()})",
                           "mod": a._mode_name(next(iter(mk))) if len(mk) == 1 and None not in mk else "genel mod"})
        with a.lock:
            scene = a.scene_ui
        hidden = set(a.s.get("hidden_zones") or [])
        return {
            "mod": a.mode_key, "mod_adi": a._mode_name(a.mode_key), "hedef": target,
            "hedef_benim": a._custom(target) is not None, "hedef_atolye": a._mode_cls(target) is atolye.KatmanliEfekt,
            "goruntu": self._goruntu(a._mode_cls(target)),
            "bolumler": [{"ad": t, "modlar": [{"k": k, "ad": a._mode_name(k), "rozet": color_badge(a._mode_cls(k)),
                                               "fav": k in favs} for k in keys]} for t, keys in a._mode_sections()],
            "bolgeler": [{"id": t["id"], "ad": t["label"]} for t in scene if t["id"] not in hidden],   # telefondaki cihaz seçimi
            "hal": {t["id"]: [a.zone_modes.get(t["id"], a.mode_key), a._zone_pct(t["id"]), a._own_pct(t["id"]) == 0 and t["id"] not in a.zone_bright]
                    for t in scene}, "yuklu_sema": a.yuklu_sema or "",      # telefonda tuşun yanması: [mod, parlaklık, kendi modunda kapatılmış mı]
            "secili": sorted(a.layout_multi), "ozel": len(a.zone_modes), **self.isik_ipucu(),
            "palet": [{"rgb": to_hex(p["rgb"]), "on": bool(p["on"])} for p in a.palette],
            "hiz": a.speed_pct, "parlaklik": a.bright_pct, "yogunluk": int(round(a.intensity * 100)),
            "kaydirici_bilgi": SLIDER_INFO, "yuzde100": dict(SLIDER_MAX), "yuzde100_varsayilan": dict(SLIDER_MAX_DEFAULT),
            "yuzde100_sinir": {k: list(v) for k, v in SLIDER_MAX_LIMITS.items()},
            "akis": a.flow, "akislar": list(FLOWS), "yon": next(iter(dirs)) if len(dirs) == 1 else None,
            "yonler": list(DIRECTIONS), "yon_secili": len(sel),
            "yon_ozel": any((a.layout.get(z) or {}).get("dir") or (a._group_of(z) or {}).get("dir") for z in sel),
            "gruplar": groups,
            "semalar": [{"ad": p["name"], "fav": bool(p.get("fav"))} for p in a.layout_presets], "sema_acik": self._sema_acik(),
            "tepki": {"kb": a.react_kb, "ms": a.react_ms, "kb_sec": list(KB_REACTIONS), "ms_sec": list(MOUSE_REACTIONS),
                      "isik": {k: to_hex(c) if c else "" for k, c in a.react_light.items()},
                      "sure": {"kb": [react_life(a.react_kb, a.react_time["kb"]), bool(a.react_time["kb"])],
                               "ms": [react_life(a.react_ms, a.react_time["ms"]), bool(a.react_time["ms"])],
                               "sinir": [REACT_MIN, REACT_MAX]},
                      "gecis": a.color_switch, "renkler": [{"rgb": to_hex(c), "on": True} for c in a.react_colors],
                      "hata": INPUT.error or ""},
            "kisayollar": [{"tuslar": hotkey_label(h["keys"]), "eylem": dict(HOTKEY_ACTIONS).get(h.get("action"), "?"),
                            "k": h.get("action")} for h in a.hotkeys],
            "eylemler": [list(x) for x in HOTKEY_ACTIONS],
            "kilit": {"caps": bool(a.lock_keys.get("caps")), "num": bool(a.lock_keys.get("num")),
                      "scroll": bool(a.lock_keys.get("scroll")), "renk": to_hex(a.lock_color), "yanip": bool(a.lock_flash),
                      "yanip_renk": to_hex(a.lock_flash_color), "bilgi": a.lock_info},
        }

    def _goruntu(self, cls):
        """Ekran rengi / Animasyondan ışıklara modunun seçenekleri; öteki modlarda None."""
        if cls not in (EkranRengi, AnimasyonIsik):
            return None
        s = self._app.s
        return {"animasyon": cls is AnimasyonIsik, "secim": SECIM.animasyon, "hazir": sorted(OYUNLAR, key=tr_key),
                "dosya": s["animasyon"]["dosya"] if SECIM.kareler else "", "ekranlar": self.ekranlar(), "ekran": SECIM.ekran,
                "en": SUTUN, "boy": SATIR, "fps": DOSYA_FPS, "sn": EN_COK_SN}

    def isik_ekran(self, no):
        self._app.s["isik_ekran"] = int(no)
        self._app._animasyon_yukle()
        return self._isik()

    def isik_animasyon(self, secim):
        a = self._app
        if secim not in (*OYUNLAR, "duvar", "dosya"):
            return {"hata": "Bu animasyon yok."}
        a.s["animasyon"] = {**a.s["animasyon"], "secim": secim}
        a._animasyon_yukle()
        return self._isik()

    def isik_dosya(self, ad, kareler):
        """Sayfanın küçülttüğü GIF / video: base64, kare başına SATIR x SUTUN r g b."""
        try:
            veri = base64.b64decode(kareler, validate=True)
        except ValueError:
            veri = b""
        boy = SATIR * SUTUN * 3
        if not veri or len(veri) % boy or len(veri) > boy * DOSYA_FPS * EN_COK_SN:
            return {"hata": "Animasyon okunamadı."}
        yol = animasyon_dosyasi()
        try:
            os.makedirs(os.path.dirname(yol), exist_ok=True)
            with open(yol + ".tmp", "wb") as f:
                f.write(veri)
            os.replace(yol + ".tmp", yol)
        except OSError as e:
            return {"hata": f"Animasyon kaydedilemedi: {e}"}
        self._app.s["animasyon"] = {"secim": "dosya", "dosya": str(ad)[:120]}
        self._app._animasyon_yukle()
        return self._isik()

    def _isik(self):
        self._kaydet()
        return self.isiklar()

    # ---- seçim ve modlar ----
    def sec(self, idler):
        a = self._app
        a.layout_multi = {z for z in idler if z in a.layout}
        if a.deneme:
            a._sync_zone_ov()          # denenen efekt yeni seçime geçer
        return self.isiklar()

    def mod_uygula(self, k, hedef=None):
        """hedef (telefondan, `_isik_hedef`): None ise bu sayfadaki gibi seçili cihazlara, seçim yoksa genel moda."""
        if hedef is None:
            self._app._apply_mode(k)
        else:
            self._app._mod_ver(k, self._isik_hedef(hedef))
        return self._isik()

    # ---- telefondan: hedefli ışık. hedef: ["z:<bölge>", "g:<grup>", "s:<şema>"]; boşsa hepsi, ["sec"]: seçili cihazlar (seçim yoksa hepsi) ----
    def _isik_hedef(self, hedef):
        """Hedefteki bölgeler; None: bütün cihazlar. Şema hedefse ve yüklü değilse önce o yüklenir."""
        a, hedef = self._app, [str(x) for x in hedef or []]
        sema = next((x[2:] for x in hedef if x.startswith("s:")), None)
        if sema is not None:
            if not any(p["name"] == sema for p in a.layout_presets):
                raise ValueError("Bu şema silinmiş")
            if a.yuklu_sema != sema:
                self.sema_yukle(sema)
            return None
        if not hedef:
            return None
        if hedef == ["sec"]:
            return {z for z in a.layout_multi if z in a.layout} or None
        zones = {x[2:] for x in hedef if x.startswith("z:")}.union(*(g["members"] for g in a.layout_groups if "g:" + g["id"] in hedef)) & set(a.layout)
        if not zones:
            raise ValueError("Bu cihaz ya da grup artık yok")
        return zones

    def isik_tusu(self, is_, d, hedef=None):
        """Telefondaki "efekt" ya da "parlaklik" tuşu: hedefe uygular ve ışıkları açar; hedef zaten öyleyse tuştan önceki hâline döner."""
        a, zones, efekt = self._app, self._isik_hedef(hedef), is_ == "efekt"
        with a.lock:
            hepsi = [t["id"] for t in a.scene_ui]
        yerler = zones or [z for z in hepsi if efekt or a._own_pct(z) != 0 or z in a.zone_bright]
        oyle = a.power and all((a.zone_modes.get(z, a.mode_key) if efekt else a._zone_pct(z)) == d for z in yerler) and \
            (bool(yerler) or d == (a.mode_key if efekt else a.bright_pct))
        k = json.dumps([is_, d, sorted(zones or ())])
        if oyle:
            once = self._isik_geri.pop(k, None)
            if once is None:
                raise ValueError("Zaten açık; dönülecek önceki seçim yok")
            self._isik_don(once, zones, efekt)
            return self._isik()
        once = {"mod": a.mode_key, "zone_modes": dict(a.zone_modes), "zone_bright": dict(a.zone_bright), "ortak_hiz": a.ortak_hiz, "genel": a._current_settings()}
        if not efekt:
            a._parlaklik_ver(d, zones)
        elif not a._mod_ver(d, zones):
            raise ValueError("Bu efekt artık yok")
        self._isik_geri[k] = once
        if efekt or d:
            self.guc(True)
        return self._isik()

    def _isik_don(self, once, zones, efekt):
        a = self._app
        geri = lambda simdi, eski: dict(eski) if zones is None else {**{z: v for z, v in simdi.items() if z not in zones}, **{z: v for z, v in eski.items() if z in zones}}
        if efekt:
            a.zone_modes = geri(a.zone_modes, once["zone_modes"])
            if zones is None and a._mode_acik(once["mod"]):
                multi, a.layout_multi = a.layout_multi, set()
                a._apply_mode(once["mod"])
                a.layout_multi = multi
                a.palette = [{"rgb": tuple(c["rgb"]), "on": c["on"]} for c in once["genel"]["palette"]]
                a._sync_palette()
                a._set_sliders(pct_from_speed(once["genel"]["speed"]), None, once["genel"]["intensity"])
                a.ortak_hiz = once["ortak_hiz"]
            a._sync_zone_ov()
        a.zone_bright = geri(a.zone_bright, once["zone_bright"])
        if zones is None:
            a._set_sliders(bright=once["genel"]["brightness"])

    def vitrin(self, anahtarlar):
        """Görünen kartların önizleme döngüleri: {"led", "fps", "kareler": {anahtar: base64 r g b}}."""
        a = self._app
        return {"led": vitrin.ONIZ_LED, "fps": vitrin.ONIZ_FPS, "kareler": {k: a._onizleme(k) for k in anahtarlar if a._mode_acik(k)}}

    def mod_favori(self):
        self._app._toggle_favorite()
        return self._isik()

    def mod_sil(self):
        a = self._app
        m = a._custom(a._target_key())
        if m:
            a._remove_custom_mode(m["id"])
        return self._isik()

    def mod_bilgi(self, duzenle):
        """Mod düzenleyicinin açılış değerleri. duzenle False: seçili moddan yeni mod. {"hata"} dönebilir."""
        a = self._app
        key = a._target_key()
        cls, m = a._mode_cls(key), a._custom(key)
        if cls is None:
            return {"hata": "Seçili cihazların modları farklı. Önce listeden bir mod seç."}
        if duzenle and not m:
            return {"hata": "Hazır modlar değiştirilemez. Bu modu düzenlemek için önce 'Yeni mod olarak kaydet' ile "
                            "kendi modunu oluştur."}
        data = {k: m[k] for k in ("palette", "speed", "intensity", "brightness") if k in m} if m else a._current_settings()
        data.update(a._mode_audio(key))
        thr = float(data.get("thr", 1.5))
        step = min(range(len(THR_STEPS)), key=lambda i: abs(THR_STEPS[i] - thr))
        return {"id": m["id"] if duzenle else None, "temel": cls.name, "sarki": bool(getattr(cls, "needs_audio", False)),
                "ad": m["name"] if duzenle else f"{a._mode_name(key)} (benim)",
                "palet": [{"rgb": to_hex(c["rgb"]), "on": bool(c.get("on", True))} for c in data.get("palette") or []]
                         or [{"rgb": "#8b5cf6", "on": True}],
                "hiz": pct_from_speed(data.get("speed", 1.0)), "parlaklik": int(data.get("brightness", a.bright_pct)),
                "yogunluk": int(data.get("intensity", 100)), "duyarlilik": int(round(float(data.get("sens", 1.0)) * 100)),
                "hassasiyet": len(THR_STEPS) - step, "hassasiyet_ust": len(THR_STEPS),
                "odak": data.get("focus", "Tümü") if data.get("focus") in FOCUS else "Tümü", "odaklar": list(FOCUS),
                "bilgi": SLIDER_INFO}

    def mod_kaydet(self, veri):
        a = self._app
        name = str(veri.get("ad") or "").strip()
        if not name:
            return self.isiklar()
        out = {"palette": [{"rgb": list(p["rgb"]), "on": p["on"]} for p in _renkler(veri.get("palet"))],
               "speed": round(speed_from_pct(int(veri["hiz"])), 3), "brightness": int(veri["parlaklik"]),
               "intensity": int(veri["yogunluk"])}
        if veri.get("sarki"):
            n = len(THR_STEPS)
            out.update({"focus": veri.get("odak") if veri.get("odak") in FOCUS else "Tümü",
                        "sens": round(int(veri["duyarlilik"]) / 100, 2),
                        "thr": THR_STEPS[max(0, min(n - 1, n - int(veri["hassasiyet"])))]})
        if veri.get("id"):
            a._update_custom_mode(veri["id"], name, out)
        else:
            kaynak = a._custom(a._target_key())
            if kaynak and "tarif" in kaynak and veri["temel"] == kaynak["base"]:      # katmanlı modun kopyası katmanlarıyla
                out["tarif"] = json.loads(json.dumps(kaynak["tarif"]))
            a._add_custom_mode(name, veri["temel"], out)
        return self._isik()

    # ---- Efekt Atölyesi (Oluştur sekmesi) ----
    def atolye_bilgi(self):
        """Oluştur sekmesinin seçenekleri; numpy kurulu değilse {"hata"}."""
        if not atolye.yukle():
            return {"hata": "Katmanlı efektler için numpy paketi gerekli. Sistem sayfasından eksik paketleri kur."}
        ses = self._acik("sarki")
        return {"desenler": [{"k": k, "ad": ad, "not": yazi, "ayar": list(ayar), "boyut": boyut, "bas": bas}
                             for k, (ad, yazi, ayar, boyut, bas) in tarif.DESENLER.items() if ses or k != "ses"],
                "ses_acik": ses, "ses_adi": tarif.DESENLER["ses"][0],
                "karisimlar": [{"k": k, "ad": ad, "not": yazi} for k, (ad, yazi) in tarif.KARISIMLAR.items()],
                "paletler": [{"ad": ad, "renkler": r} for ad, r in tarif.PALETLER], "yonler": list(DIRECTIONS),
                "azami": tarif.AZAMI_KATMAN, "sure": list(tarif.SURE), "gecis": list(tarif.GECIS),
                "sablonlar": [{"ad": ad, "tarif": t} for ad, t in tarif.SABLONLAR if ses or all(k["desen"] != "ses" for k in t["katmanlar"])]}

    def atolye_kapsamlar(self):
        """Katmanın yanabileceği yerler: bilgisayarda bulunan cihaz türleri ve gruplar."""
        a = self._app
        var = {tarif.kapsam_turu(z["dtype"], z["fan_ok"] and z["zid"] in a.fans) for z in a.zone_info}
        return [{"k": k, "ad": ad} for k, ad in tarif.KAPSAM.items() if k in var] + \
               [{"k": "g:" + g["id"], "ad": "▣ " + g["name"]} for g in a.layout_groups]

    def atolye_ac(self):
        """Seçili (hedef) mod katmanlıysa düzenlenecek hâli: {"id", "ad", "tarif"}; değilse None."""
        a = self._app
        k = a._target_key()
        m = a._custom(k)
        return {"id": m["id"], "ad": m["name"], "tarif": tarif.temizle(m.get("tarif"))} if m and a._mode_cls(k) is atolye.KatmanliEfekt else None

    def atolye_dene(self, veri, mid=None):
        """Tarifi kaydetmeden cihazlarda gösterir; None: denemeyi bitirir."""
        self._app._dene(veri and tarif.temizle(veri), mid)

    def atolye_kaydet(self, mid, ad, veri):
        """Efekti Modlarım'a yazar ve denendiği cihazlarda çalıştırır. Dönüş: isiklar() + "kayit": {"id", "ad"}."""
        a, t = self._app, tarif.temizle(veri)
        ad = str(ad or "").strip()[:40] or "Adsız efekt"
        a._dene(None)
        m = a._custom(f"c:{mid}") if mid else None
        if m:
            a._update_custom_mode(mid, ad, {"tarif": t})
            if a._target_key() != "c:" + mid:
                a._apply_mode("c:" + mid)
        else:
            m = a._add_custom_mode(ad, atolye.KatmanliEfekt.name,
                                   {"palette": [], "speed": 1.0, "brightness": int(a.bright_pct), "intensity": 100, "tarif": t})
        return {**self._isik(), "kayit": {"id": m["id"], "ad": m["name"]}}

    def atolye_kod(self, ad, veri):
        return tarif.koda(ad, veri)

    def atolye_koddan(self, metin):
        try:
            ad, t = tarif.koddan(metin)
        except ValueError as e:
            return {"hata": str(e)}
        return {"ad": ad, "tarif": t}

    def atolye_yazidan(self, metin):
        r = tarif.yazidan(metin)
        if not r:
            return {"hata": "Yazıda bildiğim bir desen ya da renk yok. Örnek: mor ve mavi yavaş dalga, üstünde beyaz parıltı"}
        return {"ad": r[0], "tarif": r[1]}

    def genel_moda(self):
        self._app._reset_selected_modes()
        return self._isik()

    # ---- palet ve kaydırıcılar ----
    def palet(self, liste):
        a = self._app
        a.palette = _renkler(liste)
        a._sync_palette()
        self._kaydet()
        return [{"rgb": to_hex(p["rgb"]), "on": bool(p["on"])} for p in a.palette]

    def kaydirici(self, ad, deger, bitti=False, hedef=None):
        """ad: hiz / parlaklik / yogunluk. Sürüklerken kaydetmez; bırakınca (bitti) kaydeder.
        hedef (telefondan, `_isik_hedef`): parlaklık o cihazlara, hız cihaza özel modlara da uygulanır; None (bu sayfa): genel ayar."""
        a = self._app
        ad = {"hiz": "speed", "parlaklik": "bright", "yogunluk": "intensity"}.get(ad)
        if ad is None:
            return
        if ad == "bright" and hedef is not None:
            a._parlaklik_ver(deger, self._isik_hedef(hedef))
        else:
            if ad == "bright":
                a.zone_bright = {}
            elif ad == "speed":
                a.ortak_hiz = hedef is not None
            a._set_sliders(**{ad: max(0 if ad == "bright" else 1, min(100, int(deger)))})
        if bitti:
            self._kaydet()

    def yuzde100(self, degerler=None):
        self._app._set_slider_max(degerler or dict(SLIDER_MAX_DEFAULT))
        return self._isik()

    # ---- yerleşim ----
    def akis(self, f):
        if f in FLOWS:
            self._app._set_flow(f)
        return self._isik()

    def yon(self, d):
        if d in DIRECTIONS:
            self._app._set_direction(d)
        return self._isik()

    def yon_sifirla(self):
        self._app._clear_dir_override()
        return self._isik()

    def arac(self, eylem):
        if eylem in ("rotate", "reverse", "grow", "shrink", "reset"):
            self._app._layout_tool(eylem)
        return self._isik()

    def tasi(self, idler, dx, dy, esya=None):
        """esya: birlikte taşınan ekranın / kasanın sırası."""
        a, dx, dy = self._app, float(dx), float(dy)
        a._move_boxes(list(idler), dx, dy)
        if esya is not None:
            a._set_items([{**e, "kutu": [e["kutu"][0] + dx, e["kutu"][1] + dy, *e["kutu"][2:]]} if i == esya else e
                          for i, e in enumerate(a.s["sahne_esya"])])
        self._kaydet()

    def esyalar(self, liste):
        """Sahnedeki ekranlar ve kasalar (hepsi birden yazılır)."""
        self._app._set_items(liste)
        self._kaydet()
        return self.sahne()

    def sekil(self, idler, s):
        """LED'lerin sahnedeki çizimi: daire, kare, dikdörtgen ya da (tek LED'li cihazda) ampul."""
        idler = list(idler)
        if s["tur"] == "ampul":
            idler = [z for z in idler if len((self._hedef(z) or {"pos": ()})["pos"]) == 1]
        a = self._app
        a._set_shape(idler, s["tur"], s["en"], s["boy"], s["yon"])
        self._kaydet()
        return {z: box4(a.layout[z]) for z in idler if z in a.layout}        # ampul kutuyu da değiştirir

    def kutu_boyu(self, boylar):
        """Cihaz kutularının eni ve boyu: {bölge: [en, boy]}. Fan kutusu halkaları sarar, biçimi değişmez."""
        boylar = {z: b for z, b in boylar.items() if (h := self._hedef(z)) and not h["circles"]}
        self._app._resize_boxes(boylar, {z["zid"] for z in self._app.zone_info if not z["mat"]})
        self._kaydet()

    def alan(self, en, boy):
        """Sahnenin boyutu (çerçeve sürüklenince). Cihazların, eşyaların ve MERKEZ'in kapladığı yerden küçük olamaz."""
        a = self._app
        with a.lock:
            kutular = [t["box4"] for t in a.scene_ui] + [e["kutu"] for e in a.s.get("sahne_esya") or []]
            mx, my = a.layout_center
        en = max([float(en), mx] + [b[0] + b[2] for b in kutular])
        boy = max([float(boy), my] + [b[1] + b[3] for b in kutular])
        a.s["scene_size"] = set_scene_size(en, boy)
        self._kaydet()
        return self.sahne()

    def merkez(self, x, y):
        self._app._move_center(float(x), float(y))
        self._kaydet()

    # ---- gruplar ve şemalar ----
    def grupla(self):
        a = self._app
        ids = sorted(z for z in a.layout_multi if z in a.layout)
        if len(ids) < 2:
            return {"hata": "Gruplamak için sahnede en az iki cihaz seç."}
        used, k = {g["name"] for g in a.layout_groups}, 1
        while f"Grup {k}" in used:
            k += 1
        a._make_group(f"Grup {k}", ids)
        return self._isik()

    def gruptan_cikar(self):
        self._app._ungroup_selected()
        return self._isik()

    def grup_dagit(self, gid):
        self._app._delete_group(gid)
        return self._isik()

    def grup_ad(self, gid, ad):
        a = self._app
        g = next((g for g in a.layout_groups if g["id"] == gid), None)
        if g and str(ad or "").strip():
            g["name"] = str(ad).strip()
            a._save_groups()
        return self._isik()

    def sema_kaydet(self, ad):
        if str(ad or "").strip():
            self._app._store_preset(str(ad).strip())
        return self._isik()

    def sema_yukle(self, ad):
        a = self._app
        a._load_preset(ad)
        self.sec([])
        return self._isik()

    def sema_degistir(self, ad):
        """Telefondaki şema tuşu: yükler; o şema hâlâ yüklüyken yeniden basınca önceki ışıklara döner."""
        a = self._app
        if ad == self._sema_acik():
            geri, self._sema_geri = self._sema_geri, None
            a._apply_preset(geri["once"])
            self.sec([])
            return self._isik()
        if not any(p["name"] == ad for p in a.layout_presets):
            raise ValueError("Bu şema silinmiş")
        once = {**a._preset_data(), "zone_bright": dict(a.zone_bright)}
        self.sema_yukle(ad)
        self._sema_geri = {"ad": ad, "once": once, "sonra": a._preset_data()}
        return self._isik()

    def _sema_acik(self):
        """sema_degistir'in yüklediği şemanın adı; sonradan bir şey değiştiyse "" (geri dönmek o değişikliği silerdi)."""
        g = self._sema_geri
        return g["ad"] if g and g["sonra"] == self._app._preset_data() else ""

    def sema_sil(self, ad):
        a = self._app
        a.layout_presets = [p for p in a.layout_presets if p["name"] != ad]
        return self._isik()

    def sema_ad(self, eski, yeni):
        a = self._app
        yeni = str(yeni or "").strip()
        if not yeni or yeni == eski:
            return self.isiklar()
        if any(p["name"] == yeni for p in a.layout_presets):
            return {"hata": "Bu adla bir şema zaten var."}
        for p in a.layout_presets:
            if p["name"] == eski:
                p["name"] = yeni
        self._kipler.sema_ad(eski, yeni)
        deste.ad_degisti(a.s, "sema", eski, yeni)
        return self._isik()

    def sema_fav(self, ad):
        self._app._fav_preset(ad)
        return self._isik()

    # ---- tepkiler, kısayollar, kilit tuşları ----
    def tepki(self, tur, secenek):
        if secenek in (KB_REACTIONS if tur == "kb" else MOUSE_REACTIONS):
            self._app._set_reaction("kb" if tur == "kb" else "ms", secenek)
        return self._isik()

    def tepki_isik(self, tur, renk):
        """Tuş ışığı tepkisinin rengi ("kb" klavye, "ms" fare); renk boşsa program tepki renklerinden kendisi seçer."""
        a, tur = self._app, "kb" if tur == "kb" else "ms"
        c = next((tuple(x["rgb"]) for x in _renkler([{"rgb": renk, "on": True}])), None) if renk else None
        with a.lock:
            a.react_light = {**a.react_light, tur: c}
        return self._isik()

    def tepki_sure(self, tur, saniye):
        """Tuş ışığının süresi ("kb" klavye, "ms" fare; sn); 0: türün kendi süresi."""
        a, tur = self._app, "kb" if tur == "kb" else "ms"
        with a.lock:
            a.react_time = clean_react_time({**a.react_time, tur: saniye})
        return self._isik()

    def renk_gecis(self, k):
        self._app._set_color_switch("random" if k == "random" else "list")
        return self._isik()

    def tepki_renkleri(self, liste):
        a = self._app
        cols = [c["rgb"] for c in _renkler(liste)] or [(255, 0, 0)]
        with a.lock:
            a.react_colors = cols
        self._kaydet()
        return [{"rgb": to_hex(c), "on": True} for c in cols]

    def kisayol_basla(self):
        """Kısayol penceresi açıldı: tuşlar dinlenmeye başlar (kisayol_durum ile okunur)."""
        INPUT.start()
        INPUT.diag.clear()
        INPUT.diag_on = True
        INPUT.start_capture()

    def kisayol_durum(self):
        cap = INPUT.capture
        keys = sorted(cap) if cap else []
        return {"tuslar": keys, "etiket": hotkey_label(keys) if keys else "", "bitti": bool(INPUT.capture_done),
                "olaylar": [f"{src:5} {text}" for _, src, text in list(INPUT.diag)[-6:]], "hata": INPUT.error or ""}

    def kisayol_bitir(self):
        INPUT.stop_capture()
        INPUT.diag_on = False

    def kisayol_kaydet(self, tuslar, eylem, index=None):
        a = self._app
        if not tuslar and index is not None and 0 <= index < len(a.hotkeys):
            tuslar = list(a.hotkeys[index]["keys"])           # yalnızca eylem değişti
        if not tuslar or not a._add_hotkey(list(tuslar), eylem, index):
            return {"hata": "Önce tuşlara bas."}
        self.kisayol_bitir()
        return self._isik()

    def kisayol_sil(self, i):
        self._app._remove_hotkey(int(i))
        return self._isik()

    def kisayol_tani(self):
        return self._app._save_key_diag()

    def kilit(self, anahtar, acik):
        a = self._app
        if anahtar in ("caps", "num", "scroll"):
            with a.lock:
                a.lock_keys[anahtar] = bool(acik)
        elif anahtar == "yanip":
            with a.lock:
                a.lock_flash = bool(acik)
        a._update_lock_info()
        a.wake.set()
        return self._isik()

    def kilit_renk(self, renk, yanip=False):
        a = self._app
        rgb = _rgb(renk)
        with a.lock:
            if yanip:
                a.lock_flash_color = rgb
            else:
                a.lock_color = rgb
        a._update_lock_info()
        return self._isik()

    def kilit_goster(self):
        return len(self._app._show_lock_leds())

    # ---- LED yerleşimi penceresi ----
    def _hedef(self, zid):
        a = self._app
        with a.lock:
            return next((t for t in a.scene_ui if t["id"] == zid), None)

    def led_bilgi(self, zid):
        a = self._app
        tg = self._hedef(zid)
        if not zid or zid not in a.layout or tg is None:
            return {"hata": "Önce sahnede tek bir cihaz seç."}
        z = self._bolge_bul(zid) or {}
        names = {i: k for k, i in (z.get("keys") or {}).items()}
        box = a.layout[zid]
        bx, by, bw, bh = box4(box)
        f = lambda v, lo, size: max(0.0, min(1.0, (v - lo) / size if size else 0.5))
        self._led_eski = json.loads(json.dumps(box.get("custom_pos"))) if box.get("custom_pos") else None
        return {"id": zid, "baslik": a._zone_title(zid), "en": bw, "boy": bh,
                "adlar": [led_label(names[i]) if names.get(i) else f"LED {i + 1}" for i in range(len(tg["pos"]))],
                "frac": [[f(px, bx, bw), f(py, by, bh)] for px, py in tg["pos"]],
                "daire": [[(cx - bx) / bw, (cy - by) / bh, r / bw, r / bh] for cx, cy, r in tg.get("circles") or []],
                "yapistir": bool(a.s.get("led_snap", True))}

    def led_sec(self, zid, i):
        """Seçilen LED cihazda beyaz yanar (i None: söner)."""
        a = self._app
        with a.lock:
            a.led_probe = (zid, int(i)) if i is not None else None
        a.wake.set()

    def led_konum(self, zid, frac):
        self._app._set_custom_pos(zid, [(float(x), float(y)) for x, y in frac] if frac else None)

    def led_sablon(self, zid, tur):
        """Şablonu uygular, yeni konumları döndürür. tur: line (varsayılan) / mouse / ring."""
        a = self._app
        tg, box = self._hedef(zid), a.layout.get(zid)
        if tg is None or box is None:
            return []
        n = len(tg["pos"])
        if tur == "mouse":
            new = mouse_template(n)
        elif tur == "ring":
            new = ring_template(n)
        else:
            a._set_custom_pos(zid, None)
            z = self._bolge_bul(zid) or {}
            plain = dict(box, custom_pos=None)
            bx, by, bw, bh = box4(box)
            fcfg = (a.zone_cfg.get(zid) or {}).get("fan") or {}
            pos = fan_layout(n, plain, fcfg)[0] if tg.get("circles") and fcfg.get("on") else \
                led_positions(n, z.get("mat"), plain)
            return [[(px - bx) / bw, (py - by) / bh] for px, py in pos]
        a._set_custom_pos(zid, new)
        return [list(p) for p in new]

    def led_bitir(self, zid, kaydet):
        """Pencere kapandı: kaydet False ise açılıştaki konumlara döner."""
        a = self._app
        with a.lock:
            a.led_probe = None
        if kaydet:
            box = a.layout.get(zid) or {}
            self._led_eski = json.loads(json.dumps(box.get("custom_pos"))) if box.get("custom_pos") else None
            self._kaydet()
        else:
            a._set_custom_pos(zid, getattr(self, "_led_eski", None))
        a.wake.set()
