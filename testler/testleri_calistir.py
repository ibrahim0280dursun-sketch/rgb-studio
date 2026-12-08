# -*- coding: utf-8 -*-
"""Bütün testleri sırayla çalıştırır:  python testleri_calistir.py   (ya da: python testleri_calistir.py v15_fan)

Testler gerçek ekran açmaz: 'stricttk' klasöründeki sahte (ama kuralları sıkı) Tk ile arayüzü,
'fake_server.py' ile de OpenRGB'yi taklit eder. Linux'ta yazıldı; Windows'ta da çalışması
beklenir ama bazıları (zamanlama / sinyal kullananlar) yalnızca Linux'ta anlamlıdır."""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = [  # (dosya, ne test ediyor)
    ("v10_strict", "arayüz + motor uçtan uca, gecikme"),
    ("v10_features", "v10 özellikleri"),
    ("v11_features", "temalar, mod düzenleyici, şarkı modları, tepkiler, fan eğrisi"),
    ("v12_fixes", "LED noktaları, renk seçici, çakışan programlar, öncelik"),
    ("v13_design", "aralıklar, tepki renkleri sürükle-bırak"),
    ("v14_layout", "çoklu seçim, yön, gruplar, LED yerleşimi"),
    ("v15_fan", "fan halkası sıralı/ardışık, fan kutusunda LED yerleşimi"),
    ("v16_onizleme", "cihaza özel mod, önizleme grupları / şemaları, palet kareleri, renk testi"),
    ("v17_v12", "12.0: kendi mod cihaza özel, Ctrl+A / alan seçimi, %100 değerleri, kilit tuşu, otomatik kayıt, eski sürümler, sıfırlama"),
    ("strict_extra", "açılış, kayıtlar, tepsi"),
    ("group_freeze_test", "grup + boyut olayı fırtınası (v11.7 çökmesi)"),
    ("group_fuzz_test", "400 rastgele yerleşim işlemi (sadece Linux)"),
    ("wrap_leak_test", "yazı kaydırma bağlantı sızıntısı"),
    ("idle_loop_test", "arayüz donması (v11.2/11.3 sonsuz döngü)"),
    ("diag_test", "çökme / donma kaydı"),
    ("stuck_test", "takılı eski kopyayı kapatma"),
    ("beat_test", "şarkı modu vuruş gecikmesi"),
    ("sys_test", "otomasyon yardımcıları"),
    ("watchdog_test", "OpenRGB bekçisi"),
    ("fan_test2", "fan kontrolü"),
    ("instance_old_test", "tek kopya devri"),
    ("ses_cikis_test", "ses çıkışı önceliği: sıra, gizleme, kulaklık açık / kapalı"),
    ("yeni_arayuz_test", "yeni (HTML) arayüz: Tk'siz App, Kopru, açılış seçimi, eski arayüze geri dönüş"),
    ("yeni_arayuz_motor_test", "yeni arayüz: Tk'siz App'te motor ve arka plan iş parçacıkları çalışır"),
    ("telefon_test", "telefon kumandası sunucusu: anahtar, beyaz liste, yol, eşleşme kodu"),
    ("fps_test", "motor 144 kare/sn, cihaz başına gerçek kare hızı"),
    ("exe_izin_test", "RGB Studio.exe yönetici olmadan da açılabilir (izinler program klasöründen)"),
    ("tuslar_test", "13.5 tuş atamaları ve makrolar: atama, tekrar, makro modları, kayıt, profiller, köprü"),
    ("klasor_duzeni_test", "13.3 klasör düzeni: eski düzenden taşıma, temizlik, güncelleme yedeği ve geri dönüş"),
    ("gercek_renk_secici", "GERÇEK pencere: renk seçici açılışta büyümez, köşeler seçilir (ekran yoksa atlanır)"),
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
