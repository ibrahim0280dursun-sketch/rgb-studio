# -*- coding: utf-8 -*-
"""Bütün testleri çalıştırır (dördü aynı anda, süre ölçenler sonda tek tek):  python testleri_calistir.py   (ya da: python testleri_calistir.py motor_test;
bir modülün testleri: python testleri_calistir.py tepkiler)

Testler pencere açmaz; 'sahte.py' cihazları ve tuş kancasını, 'fake_server.py' OpenRGB'yi taklit eder."""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
# Test haritası: (dosya, ne test ediyor, denediği modüller).
# Yeni test KONUSU EN YAKIN dosyaya yazılır, en son eklenene değil: aynı davranışı deneyen satır varsa ona eklenir, yoksa o konunun
# bölümüne. Yeni dosya yalnızca hiçbir satıra uymayan yeni bir konu için açılır. Yeni modül de buraya yazılır (harita_eksigi denetler).
TESTS = [
    ("motor_test", "App + motor: gecikme, yön, gruplar, modlar, tepkiler, oyun ışıkları (CS2 verisi), kilit tuşları, bildirim ışığı, kısayollar, fan halkası, kayıt, çakışan programlar", "motor oyun_isik bildirim kanal efektler oyunlar ekran_kopya ekran_rengi isi sarki_modlari modlar vitrin yerlesim duzen sahne isik_ayar tepkiler ayarlar uygulama"),
    ("kopru_test", "motorun gerçek kare hızı; sayfanın çağırdığı işler (Kopru) çalışan motorla: seçim, grup, şema, sahne, kaydırıcı uçları", "motor kopru kopru_isik kopru_tepki kopru_cihaz"),
    ("atolye_test", "Efekt Atölyesi: desenler, karışımlar, zaman adımları, kapsam, deneme ve kaydetme, paylaşım kodu, yazıyla tarif, ses, hız", "atolye tarif"),
    ("arayuz_test", "App ve Kopru'nun pencereye bakan yanı: ses sayfası, temalar, animasyonlar ve kapanışı, görev çubuğu, telefon kumandasının izinleri (fare, ekranda aç, izin ekranı), tuş ızgarasının düzeni, eksik paket, açılamayan pencere, tepsi simgesi", "tepsi anahtarlar kopru kopru_gorunum kopru_telefon pencere tema yazitipi duvar gorev_cubugu fare ekranda deste izin_ekrani"),
    ("ortak_test", "arayüz dosyalarının denetimi: ortak.css ile stil.css çakışmaz, Finans Studio ile aynı; aramadaki paneller sayfalarda var", ""),
    ("surec_test", "tek kopya, takılı ve eski kopya, çökme / donma kaydı, temiz kapanış; süreç işleri (ad, yol, kapatma)", "sistem baslat kayit surec"),
    ("ses_dinleme_test", "şarkı modlarının sesi dinlemesi: vuruş gecikmesi, yanlış vuruş, sessizlik, kopunca yeniden açma", "ses"),
    ("ses_cikis_test", "ses çıkışı önceliği: sıra, gizleme, kulaklık açık / kapalı, onunla değişen ses girişi; kulaklığın pili ve uyarısı; telefondaki ses satırları; aynı anda birden fazla çıkış", "ses_cikis ses_duzey coklu_cikis"),
    ("ekolayzir_test", "ekolayzır: ayar doğrulama ve sayfanın köprüsü", "ekolayzir kopru_ses"),
    ("ses_eklenti_test", "ses eklentisi: kurma, takma, geri alma (sahte kayıt defteri), ayar dosyası, bekçi", "ses_eklenti"),
    ("openrgb_test", "OpenRGB: cihazları okuyan istemci, programı bulma ve bekçisi; doğrudan sürülen Rival 3; WLED'i ağda bulma, ekleme, kopup geri gelme", "baglanti kanal wled"),
    ("fan_test", "fan süreci: hız hedefi, yeniden yazma, ölünce geri gelme, disk okuma aralığı, boştayken kapanma, kapanınca BIOS'a verme", "fan"),
    ("telefon_test", "telefon kumandası sunucusu: anahtar, beyaz liste, yol, eşleşme kodu, ev dışı bağlantı; telefon kamerası: kare çevirme, tek yayın; ek ekran: kareler, geride kalma, dokunma; pano ve dosya aktarımı: dosya adı, sınır, indirme adresi", "telefon aktarim qr uzak kamera ek_ekran ekran_yayin"),
    ("kip_test", "Modlar sayfası: ışık, duvar kağıdı, açılacaklar, geri alma, kendiliğinden açılma, telefon izni; monitörlerin parlaklığı: yazmaların seyrelmesi, desteklemeyen monitör", "kipler monitor"),
    ("ozellik_test", "Özellikler: kapatılan gerçekten durur, ayarları korunur, Wallpaper Engine yoksa gizlenir; bilgisayar başında yokken ışığın sönmesi; telefondaki müzik widget'ı (parçanın yeri, sözler)", "ozellikler yokluk sozler medya"),
    ("pawnio_test", "PawnIO: RAM modeli, kurma, ne zaman sorulacağı, yanıtlar", "pawnio"),
    ("renk_test", "Renk uyumu: duvar kağıdından okunur renk, görev çubuğunu boyama ve geri alma, kaynak seçimi", "renk_uyumu gorev_cubugu"),
    ("tuslar_test", "tuş atamaları ve makrolar: atama, tekrar, makro modları, kayıt, profiller, DPI, klavye düzeni ve basılan tuşun ışığı, klavye / fare kancası", "tuslar dpi ham_girdi kanca tepkiler"),
    ("yedek_test", "ayar yedeği: yedekle - geri yükle turu, gizli kayıtlar, bozuk / kötü niyetli / yeni sürümden dosya, başka bilgisayarın cihazları", "yedek"),
    ("klasor_duzeni_test", "klasör düzeni: eski düzenden taşıma, temizlik, güncelleme yedeği ve geri dönüş, sürüm zip'i", "guncelleme eski_duzen rgb_studio"),
    ("kurulum_test", "kurulum / kaldırma: silinecek klasör, sorular, açık programı kapatma, Uygulamalar kaydı, kısayol, exe'nin izinleri, tek dosyalık kurucu", "kurulum kaldirma ikon"),
    ("duvar_test", "Duvar kağıdı sayfası: kütüphane, scene.pkg, kaydet / aç, önizleme, ekran takılınca düzen değişmesi, dosya sunucusu, çizim ve video (Node ile)", "duvar_studio ekran kutuphane proje"),
    ("gercek_pencere", "GERÇEK pencere: bütün sayfalar açılır, JavaScript hatası yok, tepsiden sayfa açma ve çıkış", "pencere"),
]
TESTSIZ = "damlalik reklam zemin temel"      # ekran / Windows ister ya da örnek veridir, testlerde sahtesi kullanılır; temel her testte dolaylı çalışır

# süre / hız ölçer ya da yükte takılır (pencere): yanında başka test çalışmaz
TEK = ("motor_test", "atolye_test", "kopru_test", "ses_dinleme_test", "fan_test", "gercek_pencere")


# Testlerin geçici dosyaları burada toplanır ve silinir. mkdtemp değil: onun izinleri kısıtlıdır, kurulum_test'in aradığı hatayı gizler
GECICI = os.path.join(tempfile.gettempdir(), f"rgb_testler_{os.getpid()}")


def harita_eksigi():
    """Haritada olmayan test dosyası ya da modül, dosyası olmayan satır."""
    prog = os.path.join(os.path.dirname(HERE), "program", "dosyalar")
    dosyalar = {f[:-3] for f in os.listdir(HERE) if f.endswith("_test.py")} | {"gercek_pencere"}
    moduller = {os.path.splitext(f)[0] for d in (prog, os.path.join(prog, "studio"), os.path.join(prog, "studio", "duvar_studio"))
                for f in os.listdir(d) if f.endswith(".py")} - {"__init__"} | {"duvar_studio"}
    return sorted(dosyalar ^ {t[0] for t in TESTS}) + sorted(moduller ^ set(" ".join([TESTSIZ] + [t[2] for t in TESTS]).split()))


def calistir(name, what, _):
    t0 = time.time()
    gecici = os.path.join(GECICI, name)
    os.makedirs(gecici)
    try:
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, name + ".py")], cwd=HERE,
                           env={**os.environ, "TEMP": gecici, "TMP": gecici, "TMPDIR": gecici}, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        r = subprocess.CompletedProcess([], 1, "", "3 dakikada bitmedi (takıldı)")
    shutil.rmtree(gecici, ignore_errors=True)
    good = r.returncode == 0
    yazi = f"{'✓' if good else '✗'}  {name:<20} {time.time() - t0:5.1f} sn  {what}\n"
    if not good:
        yazi += "   " + "\n   ".join(((r.stderr or r.stdout).strip().splitlines() or ["?"])[-8:]) + "\n"
    print(yazi, end="", flush=True)      # tek seferde: aynı anda biten testlerin satırları karışmasın
    return good


def main():
    only = set(sys.argv[1:])
    secilen = [t for t in TESTS if not only or only & {t[0], *t[2].split()}]
    t0 = time.time()
    eksik = harita_eksigi()
    if eksik:
        print("✗  test haritası (TESTS) ile dosyalar tutmuyor:", ", ".join(eksik))
    with ThreadPoolExecutor(4) as havuz:      # uzun sürenler (surec_test, ses_eklenti_test) önce başlar
        sonuc = list(havuz.map(lambda t: calistir(*t), sorted((t for t in secilen if t[0] not in TEK), key=lambda t: t[0] not in ("surec_test", "ses_eklenti_test"))))
    sonuc += [calistir(*t) for t in secilen if t[0] in TEK]
    shutil.rmtree(GECICI, ignore_errors=True)      # kapanmakta olan tarayıcının ilk seferde tuttuğu dosyalar
    print(f"\n{sum(sonuc)} geçti, {len(sonuc) - sum(sonuc)} kaldı ({time.time() - t0:.0f} sn)")
    return 0 if sonuc and all(sonuc) and not eksik else 1


if __name__ == "__main__":
    sys.exit(main())
