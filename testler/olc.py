"""Yavaşlık ölçer: bir hızlandırmadan önce ve sonra çalıştırılır (geliştirme aracı; test takımında değildir, süre GitHub'da güvenilmez).

    python testler/olc.py motor     efektlerin ve kare hızlarının işlemci yükü
    python testler/olc.py satir     motorun bir karesi: toplam süre ve en pahalı 20 satır
    python testler/olc.py kopru     sayfanın ve telefonun çağırdığı yöntemlerin süresi, ayar dosyasını yazma

Başka bir klasörün kodu için RGB_DIR=<...>/program/dosyalar. Sahte cihaz ve ayarla çalışır. Yük değişkendir: önce ve sonrayı
dönüşümlü, üçer kez ölçüp ortancaya bak. Sayfaların boştaki yükü: arayuz_dene.py açıkken
node testler/sayfa_yuku.mjs telefon|masaustu <tarayıcı portu> <sayfa portu>"""
import json, os, sys, time
from collections import defaultdict
import sahte
from sahte import Zone, ZoneType


def kur():
    """Gerçekçi boyda cihazlar: 104 tuşlu klavye, 60 ve 24 LED'lik iki şerit."""
    tuslar = [f"Key: {c}" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"] + ["Key: Caps Lock", "Key: Num Lock", "Key: Scroll Lock"]
    tuslar += [f"Key: F{i}" for i in range(1, 13)] + [f"Key: X{i}" for i in range(53)]
    izgara = [[s * 22 + i if s * 22 + i < 104 else None for i in range(22)] for s in range(5)]
    sahte.DEVS[1].zones[:] = [Zone("Keyboard", 104, ZoneType.MATRIX, izgara, tuslar)]
    sahte.DEVS[0].zones[1].resize(60)
    sahte.DEVS[0].zones[2].resize(24)
    return sahte.kur("olc")


def motor(r, app):
    def yuk(ad):
        time.sleep(.6)
        a, t = time.process_time(), time.perf_counter()
        time.sleep(2.5)
        print(f"{ad:24} işlemci %{100 * (time.process_time() - a) / (time.perf_counter() - t):5.1f}  ölçülen kare/sn {app.engine_fps}")
    for ad in ("Sabit renk", "Nefes", "Gökkuşağı dalgası", "Ateş", "Kuyruklu yıldız"):
        app._apply_mode("b:" + ad)
        yuk(ad)
    app._apply_mode("b:Gökkuşağı dalgası")
    for fps in (30, 60, 144, 244):
        with app.lock:
            app.fps = fps
        yuk(f"{fps} kare/sn")


def satir(r, app):
    from studio import motor as m
    app._apply_mode("b:Gökkuşağı dalgası")
    time.sleep(.6)
    asil, hal = app.wake, {"cik": None, "sure": 0.0, "kare": 0}

    class Bekleme:                      # bir karenin süresi: beklemeden çıkışla yeniden bekleyişin arası
        def __getattr__(self, ad): return getattr(asil, ad)

        def wait(self, sn=None):
            if hal["cik"]:
                hal["sure"] += time.perf_counter() - hal["cik"]
                hal["kare"] += 1
            sonuc = asil.wait(sn)
            hal["cik"] = time.perf_counter()
            return sonuc
    app.wake = Bekleme()
    time.sleep(6)
    print(f"bir kare {hal['sure'] / hal['kare'] * 1e6:.0f} µs ({hal['kare']} kare)")
    kod, izle, sureler, son = m.Motor._engine.__code__, sys.monitoring, defaultdict(float), [None, 0.0]

    def gecti(_, no):
        if son[0]:
            sureler[son[0]] += time.perf_counter() - son[1]
        son[:] = no, time.perf_counter()
    izle.use_tool_id(3, "olc")
    izle.register_callback(3, izle.events.LINE, gecti)
    ilk = hal["kare"]
    izle.set_local_events(3, kod, izle.events.LINE)
    time.sleep(8)
    izle.set_local_events(3, kod, 0)
    kare = hal["kare"] - ilk
    with open(m.__file__, encoding="utf-8") as f:
        satirlar = f.read().split("\n")
    for no, t in sorted(sureler.items(), key=lambda x: -x[1])[:20]:
        print(f"{t / kare * 1e6:7.1f} µs  {no}: {satirlar[no - 1].strip()[:105]}")


def kopru(r, app):
    from studio import ayarlar
    k = r.Kopru(app)
    tus = {"is": "tus", "d": "sc:1D+sc:32", "ad": "Mikrofonu aç / kapat", "simge": "🎤", "renk": "#22c55e"}
    app.s["phone_mouse"] = app.s["phone_power"] = True
    app.s["deste"] = k._deste_temiz({"boylar": ["6x4"] * 6, "tuslar": [tus] * 144})
    app.user_themes = [{"name": f"Tema {i}", "colors": {f"renk{j}": "#112233" for j in range(150)}} for i in range(15)]      # çok kullanılmış ayar dosyası boyunda

    def olc(ad, f, n=30):
        try:
            yanit = f()
            sure = []
            for _ in range(n):
                t = time.perf_counter()
                f()
                sure.append((time.perf_counter() - t) * 1000)
        except Exception as e:
            return print(f"{ad:34} HATA {e!r}"[:150])
        sure.sort()
        print(f"{ad:34} ortanca {sure[n // 2]:7.2f} ms  en kötü {sure[-1]:7.2f} ms  yanıt {len(json.dumps(yanit, ensure_ascii=False, default=str).encode()):7} bayt")

    sayac = iter(range(10 ** 6))

    def degistir():
        app.s["_olcum"] = next(sayac)
        app._autosave()
    for ad, f, n in (("durum(True): telefon, saniyede bir", lambda: k.durum(True), 30), ("durum(): bilgisayar", k.durum, 30), ("isiklar()", k.isiklar, 30),
                     ("deste()", k.deste, 30), ("deste_semalar()", k.deste_semalar, 30), ("fan()", k.fan, 30), ("ses_durum()", k.ses_durum, 10), ("calan()", k.calan, 10),
                     ("tel_tuslar()", k.tel_tuslar, 30), ("tel_anahtarlar()", k.tel_anahtarlar, 8), ("kipler()", k.kipler, 30), ("sistem()", k.sistem, 5), ("ses()", k.ses, 5),
                     ("_kare(): saniyede 60", k._kare, 30), ("_autosave(): ayar değişti", degistir, 20), ("_autosave(): değişen yok", app._autosave, 20),
                     ("save_settings()", lambda: ayarlar.save_settings(app.s), 20)):
        olc(ad, f, n)
    print(f"ayar dosyası {os.path.getsize(ayarlar.SETTINGS_FILE)} bayt")


if __name__ == "__main__":
    isler = {"motor": motor, "satir": satir, "kopru": kopru}
    if len(sys.argv) != 2 or sys.argv[1] not in isler:
        sys.exit(__doc__)
    r, app, _ = kur()
    isler[sys.argv[1]](r, app)
    sys.stdout.flush()
    os._exit(0)                         # motor ve sahte sunucu iş parçacıkları süreci açık tutmasın
