# -*- coding: utf-8 -*-
"""Bütün testleri çalıştırır (dördü aynı anda, süre ölçenler sonda tek tek):  python testleri_calistir.py   (ya da: python testleri_calistir.py motor_test)

Testler pencere açmaz; 'sahte.py' cihazları ve tuş kancasını, 'fake_server.py' OpenRGB'yi taklit eder."""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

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
    ("ses_eklenti_test", "ses eklentisi: kurma, takma, geri alma (sahte kayıt defteri), ayar dosyası, bekçi"),
    ("gercek_pencere", "GERÇEK pencere: bütün sayfalar açılır, JavaScript hatası yok, tepsiden sayfa açma ve çıkış"),
]


TEK = ("motor_test", "atolye_test", "beat_test", "fan_test2", "fps_test", "gercek_pencere")      # süre / hız ölçer ya da yükte takılır (pencere): yanında başka test çalışmaz
AYNI_PORT = ("sys_test", "stuck_test", "instance_old_test")                    # 46770 portunu paylaşır: kendi aralarında sırayla


def calistir(name, what):
    t0 = time.time()
    try:
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, name + ".py")], cwd=HERE,
                           capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        r = subprocess.CompletedProcess([], 1, "", "3 dakikada bitmedi (takıldı)")
    good = r.returncode == 0
    yazi = f"{'✓' if good else '✗'}  {name:<20} {time.time() - t0:5.1f} sn  {what}\n"
    if not good:
        yazi += "   " + "\n   ".join(((r.stderr or r.stdout).strip().splitlines() or ["?"])[-8:]) + "\n"
    print(yazi, end="", flush=True)      # tek seferde: aynı anda biten testlerin satırları karışmasın
    return good


def main():
    only = set(sys.argv[1:])
    secilen = [t for t in TESTS if not only or t[0] in only]
    t0 = time.time()
    gruplar = [[t for t in secilen if t[0] in AYNI_PORT]] + [[t] for t in reversed(secilen) if t[0] not in TEK + AYNI_PORT]
    with ThreadPoolExecutor(4) as havuz:      # uzun sürenler (port grubu, ses_eklenti_test) önce başlar
        sonuc = [g for grup in havuz.map(lambda grup: [calistir(*t) for t in grup], gruplar) for g in grup]
    sonuc += [calistir(*t) for t in secilen if t[0] in TEK]
    print(f"\n{sum(sonuc)} geçti, {len(sonuc) - sum(sonuc)} kaldı ({time.time() - t0:.0f} sn)")
    return 0 if all(sonuc) else 1


if __name__ == "__main__":
    sys.exit(main())
