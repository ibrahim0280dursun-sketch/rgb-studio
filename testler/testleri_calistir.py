# -*- coding: utf-8 -*-
"""Bütün testleri sırayla çalıştırır:  python testleri_calistir.py   (ya da: python testleri_calistir.py motor_test)

Testler pencere açmaz; 'sahte.py' cihazları ve tuş kancasını, 'fake_server.py' OpenRGB'yi taklit eder."""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = [  # (dosya, ne test ediyor)
    ("motor_test", "App + motor: gecikme, yön, gruplar, modlar, tepkiler, kilit tuşları, kısayollar, fan halkası, kayıt"),
    ("atolye_test", "Efekt Atölyesi: desenler, karışımlar, zaman adımları, kapsam, deneme ve kaydetme, paylaşım kodu, yazıyla tarif, ses, hız"),
    ("kopru_test", "sayfanın çağırdığı işler (Kopru) çalışan motorla"),
    ("arayuz_test", "App, Kopru, olaylar, temalar, eksik paket ve açılamayan pencere"),
    ("ortak_test", "ortak.css ile stil.css çakışmaz; Finans Studio yanındaysa ortak.css ve ortak.js ikisinde aynı; aramadaki paneller sayfalarda var"),
    ("diag_test", "çökme / donma kaydı"),
    ("stuck_test", "takılı eski kopyayı kapatma"),
    ("beat_test", "şarkı modu vuruş gecikmesi"),
    ("sys_test", "otomasyon yardımcıları"),
    ("watchdog_test", "OpenRGB bekçisi"),
    ("fan_test2", "fan kontrolü"),
    ("instance_old_test", "tek kopya devri"),
    ("ses_cikis_test", "ses çıkışı önceliği: sıra, gizleme, kulaklık açık / kapalı; telefondaki ses satırları"),
    ("ekolayzir_test", "ekolayzır: ayar doğrulama ve sayfanın köprüsü"),
    ("ses_eklenti_test", "ses eklentisi: kurma, takma, geri alma (sahte kayıt defteri), ayar dosyası, bekçi"),
    ("telefon_test", "telefon kumandası sunucusu: anahtar, beyaz liste, yol, eşleşme kodu"),
    ("kip_test", "Modlar sayfası: ışık, duvar kağıdı, açılacaklar, geri alma, telefon izni"),
    ("ozellik_test", "Özellikler: kapatılan gerçekten durur, ayarları korunur, Wallpaper Engine yoksa gizlenir"),
    ("pawnio_test", "PawnIO: RAM modeli, kurma, ne zaman sorulacağı, yanıtlar"),
    ("renk_test", "Renk uyumu: duvar kağıdından okunur renk, görev çubuğunu boyama ve geri alma, kaynak seçimi"),
    ("fps_test", "motor 144 kare/sn, cihaz başına gerçek kare hızı"),
    ("exe_izin_test", "RGB Studio.exe yönetici olmadan da açılabilir (izinler program klasöründen)"),
    ("tuslar_test", "13.5 tuş atamaları ve makrolar: atama, tekrar, makro modları, kayıt, profiller, köprü"),
    ("klasor_duzeni_test", "13.3 klasör düzeni: eski düzenden taşıma, temizlik, güncelleme yedeği ve geri dönüş"),
    ("kurulum_test", "kurulum / kaldırma: silinecek klasör, sorular, açık programı kapatma, Uygulamalar kaydı"),
    ("duvar_test", "Duvar kağıdı sayfası: kütüphane, scene.pkg, kaydet / aç, dosya sunucusu, çizim ve video (Node ile)"),
    ("gercek_pencere", "GERÇEK pencere: bütün sayfalar açılır, JavaScript hatası yok, tepsiden sayfa açma ve çıkış"),
]


def main():
    only = set(sys.argv[1:])
    ok = bad = 0
    for name, what in TESTS:
        if only and name not in only:
            continue
        t0 = time.time()
        try:
            r = subprocess.run([sys.executable, "-I", os.path.join(HERE, name + ".py")], cwd=HERE,
                               capture_output=True, text=True, timeout=180)
        except subprocess.TimeoutExpired:
            r = subprocess.CompletedProcess([], 1, "", "3 dakikada bitmedi (takıldı)")
        last = (r.stdout.strip().splitlines() or ["(çıktı yok)"])[-1]
        good = r.returncode == 0
        ok += good
        bad += not good
        print(f"{'✓' if good else '✗'}  {name:<20} {time.time() - t0:5.1f} sn  {what}", flush=True)
        if not good:
            print("   " + "\n   ".join(((r.stderr or r.stdout).strip().splitlines() or ["?"])[-8:]))
    print(f"\n{ok} geçti, {bad} kaldı")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
