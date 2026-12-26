"""Ses eklentisinin kurulması, takılması, geri alınması (gerçek betik, sahte kayıt defteri), ayar / durum dosyası ve bekçi.
Gerçek ses ayarına, ses hizmetine ve HKLM'ye dokunulmaz: betik -Kok ile HKCU'daki geçici anahtarda çalışır."""
import os, struct, sys, tempfile, uuid
if sys.platform != "win32":
    print("ATLANDI (yalnızca Windows)"); sys.exit(0)
import winreg
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "program", "dosyalar"))
from studio import ses_eklenti as se
from studio.ekolayzir import eq_temizle, filtre

se.KOK, se.VERI = rf"Software\RGBStudioDeneme{os.getpid()}", tempfile.mkdtemp(prefix="rgb_ses_")
se.DLL = os.path.join(se.VERI, "yok.dll")        # bu bilgisayarda kurulu eklenti (başka sürüm olabilir) sonucu değiştirmesin
se.gunluk = se.write_log = lambda *a: None
SES = r"\Microsoft\Windows\CurrentVersion"
C1, C2, C3 = ("{%s-1111-1111-1111-111111111111}" % (str(i) * 8) for i in (1, 2, 3))      # eski yuvalı, birleşik yuvalı (Realtek), eklentisiz
D1, D2, D3 = ("{0.0.0.00000000}." + c for c in (C1, C2, C3))
KIP, BIZ = "{d3993a3f-99c2-4402-b5ec-a92a0367664b}", se.CLSID.upper()
SZ, COK, SAYI = winreg.REG_SZ, winreg.REG_MULTI_SZ, winreg.REG_DWORD
KORUMA = (r"\Audio", "DisableProtectedAudioDG")
fx = lambda c: rf"\MMDevices\Audio\Render\{c}\FxProperties"


def yaz(yol, ad=None, tur=None, v=None):
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, se.KOK + yol) as k:
        if ad is not None:
            winreg.SetValueEx(k, ad, 0, tur, v)


def oku(yol, ad):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, se.KOK + yol) as k:
            return winreg.QueryValueEx(k, ad)[0]
    except OSError:
        return None


def dokum(yol=""):
    """Anahtarın bütün içeriği (değerler türleriyle)."""
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, se.KOK + yol) as k:
        alt, adet, _ = winreg.QueryInfoKey(k)
        d = {yol: sorted(map(repr, (winreg.EnumValue(k, i) for i in range(adet))))}
        for ad in [winreg.EnumKey(k, i) for i in range(alt)]:
            d.update(dokum(yol + "\\" + ad))
    return d


def sil(yol=""):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, se.KOK + yol) as k:
            altlar = [winreg.EnumKey(k, i) for i in range(winreg.QueryInfoKey(k)[0])]
    except FileNotFoundError:
        return
    for a in altlar:
        sil(yol + "\\" + a)
    winreg.DeleteKey(winreg.HKEY_CURRENT_USER, se.KOK + yol)


def bastan():
    sil()
    yaz(SES + KORUMA[0])
    for c in (C1, C2):
        yaz(SES + fx(c))
    yaz(SES + rf"\MMDevices\Audio\Render\{C3}")
    yaz(SES + fx(C1), se.FX + ",5", SZ, "{AAAA}"); yaz(SES + fx(C1), se.FX + ",6", SZ, "{BBBB}")
    yaz(SES + fx(C1), KIP + ",6", COK, ["{K1}", "{K2}"])
    yaz(SES + fx(C2), se.FX + ",13", COK, ["{RTK1}"]); yaz(SES + fx(C2), se.FX + ",15", COK, ["{RTK}"]); yaz(SES + fx(C2), KIP + ",7", COK, ["{K}"])
    yaz(r"\Classes\CLSID"); yaz(r"\Classes\AudioEngine\AudioProcessingObjects")
    return dokum()


yuva = lambda c, no: oku(SES + fx(c), f"{se.FX},{no}")
kur, onar = (lambda *c: se.calistir("kur", c)), (lambda: se.calistir("onar"))
yeniden_basladi = lambda: sil(r"\RGB Studio Ses\Bekliyor")          # volatile anahtar bilgisayar kapanınca silinir
try:
    # --- kur: iki yuva türü, sürücününkiler yerinde; onar: birebir ilk hâl
    ilk = bastan()
    assert se.durum(D1) == "yok" and not se.kurulu()
    assert kur(D1, D2, D3) == "", "eklentisiz üçüncü çıkış atlanmalı"
    assert se.durum(D1) == se.durum(D3) == "bekliyor"
    yeniden_basladi(); assert se.durum(D1) == se.durum(D2) == "takili" and se.durum(D3) == se.durum(None) == "takisiz"
    assert yuva(C1, 7) == BIZ and yuva(C1, 5) == "{AAAA}" and yuva(C1, 6) == "{BBBB}" and yuva(C1, 15) is None
    assert yuva(C2, 15) == ["{RTK}", BIZ] and yuva(C2, 13) == ["{RTK1}"] and yuva(C2, 7) is None and oku(SES + fx(C2), KIP + ",7") == ["{K}"]
    assert len(oku(SES + fx(C1), KIP + ",7")) == 1 and oku(SES + KORUMA[0], KORUMA[1]) == 1
    assert oku(rf"\Classes\CLSID\{BIZ}\InprocServer32", "ThreadingModel") == "Both"
    kurulu = dokum(); assert kur(D1, D2) == "" and dokum() == kurulu, "ikinci kurulum bir şey değiştirmemeli"
    assert onar() == "" and dokum() == ilk and se.durum(D1) == "yok"
    assert onar() == "" and dokum() == ilk, "boşken onar zararsız"

    # --- ilk çıkışa takılamazsa hiçbir iz kalmaz, nedeni döner; kimlik kayıt yolunun dışına çıkamaz
    assert "desteklemiyor" in kur(D3, D1) and dokum() == ilk
    assert "geçersiz" in kur(r"{0.0.0.00000000}.{x}\..\y") and dokum() == ilk
    yaz(SES + fx(C1), se.FX + ",7", SZ, "{SURUCU}"); once = dokum()
    assert "kullanıyor" in kur(D1) and dokum() == once, "sürücünün dolu yuvasına dokunulmaz"
    # geri yazılamayacak tür
    bastan(); yaz(SES + fx(C2), se.FX + ",15", winreg.REG_BINARY, b"\1\2"); once = dokum()
    assert "dokunulmadı" in kur(D2) and dokum() == once

    # --- arada başkası değiştirirse onunki kalır
    bastan(); yaz(SES + KORUMA[0], KORUMA[1], SAYI, 1); assert kur(D1, D2) == ""
    yaz(SES + fx(C1), se.FX + ",7", SZ, "{YENI}"); yaz(SES + fx(C2), se.FX + ",15", COK, ["{RTK}", BIZ, "{YENI}"])
    yeniden_basladi(); assert se.durum(D1) == "takisiz"
    assert onar() == "" and yuva(C1, 7) == "{YENI}" and yuva(C2, 15) == ["{RTK}", "{YENI}"]
    assert oku(SES + KORUMA[0], KORUMA[1]) == 1, "korumayı bizden önce kapatan programın ayarı kalır"
    # sürücü güncellemesi yuvaları sıfırladı: yeniden takılır, onar sürücünün son hâline döner
    bastan(); assert kur(D2) == ""; yeniden_basladi(); yaz(SES + fx(C2), se.FX + ",15", COK, ["{RTK9}"])
    assert se.durum(D2) == "takisiz" and kur(D2) == "" and se.durum(D2) == "takili" and yuva(C2, 15) == ["{RTK9}", BIZ]
    assert onar() == "" and yuva(C2, 15) == ["{RTK9}"]
    # çıkış arada kayboldu: kalanı yine geri alınır
    bastan(); assert kur(D1, D2) == ""; sil(SES + rf"\MMDevices\Audio\Render\{C1}")
    assert onar() == "" and yuva(C2, 15) == ["{RTK}"] and oku(SES + KORUMA[0], KORUMA[1]) is None and not se.kurulu()

    # --- çıkar (bekçi): yuvalar geri, kurulum duruyor; yeniden kurulup kaldırılabilir
    ilk = bastan(); assert kur(D1, D2) == ""; yeniden_basladi()
    assert se.calistir("cikar") == "" and yuva(C1, 7) is None and yuva(C2, 15) == ["{RTK}"] and se.kurulu() and se.durum(D1) == "takisiz"
    assert kur(D1) == "" and se.durum(D1) == "takili" and onar() == "" and dokum() == ilk

    # --- sonuç dosyasını biz açarız (yöneticinin açtığını okuyamayız); betik hiç çalışmazsa (izin verilmedi) başarı sayılmaz
    def calismadi(komut, **k): assert os.path.getsize(komut[komut.index("-Sonuc") + 1]) == 0
    with mock.patch.object(se.subprocess, "run", calismadi): assert kur(D1) == "İşlem başlatılamadı"

    # --- ayar dosyası (eklenti.h'nin düzeni)
    ayar, durum = (os.path.join(se.VERI, a) for a in ("ayar.bin", "durum.bin"))
    s = {"eq": eq_temizle({"acik": True, "guc": {D2: -4}, "cihaz": {D1: [1] * 10, D2: [-3] * 10, "bozuk": [2] * 10}})}
    assert se.yaz(s) == "", "kurulu değilken sessizce geçer"
    with open(ayar, "wb") as f: f.write(bytes(4096))
    araBant, guc, suz = [], [], []
    def ayar_oku():
        with open(ayar, "rb") as f: b = f.read()
        assert len(b) == 4096, "dosya boyu değişmez"
        imza, sira, adet, ara = struct.unpack_from("<4I", b)
        assert ara == 1 or not adet
        araBant.clear(); araBant.extend(struct.unpack_from("<9f", b, 1040 + 36 * i) for i in range(adet))
        assert struct.unpack_from("<i", b, 1616) == (1,) and not any(b[2900:])
        guc[:] = struct.unpack_from(f"<{adet}f", b, 1620); suz[:] = [struct.unpack_from("<19f", b, 1684 + 76 * i) for i in range(adet)]
        return imza, sira, [(str(uuid.UUID(bytes_le=b[y:y + 16])), *struct.unpack_from("<10f2i", b, y + 16)) for y in range(16, 16 + 64 * adet, 64)]
    assert se.yaz(s) == "" and ayar_oku() == (0x31455352, 2, [(C1[1:-1], *[1.0] * 10, 1, 1), (C2[1:-1], *[-3.0] * 10, 0, 1)])
    assert araBant == [(0.0,) * 9] * 2 and guc == [0, -4]
    assert all(abs(x - y) < 1e-5 for d, z in ((D1, suz[0]), (D2, suz[1])) for x, y in zip(z, filtre(tuple(s["eq"]["cihaz"][d]))))
    s["eq"]["guc"]["{0.0.0.00000000}.{%08d-0000-0000-0000-000000000000}" % 7] = 6; se.yaz(s); ayar_oku()      # yalnızca Ses gücü ayarlanmış çıkış da yazılır
    assert guc[-1] == 6 and not any(suz[-1]); s["eq"]["guc"] = {D2: -4}
    with open(ayar, "r+b") as f: f.seek(4); f.write(struct.pack("<I", 2))
    s["eq"]["cihaz"][D2] = list(range(-9, 10)); se.yaz(s); assert ayar_oku()[2][1][1:11] == tuple(range(-9, 10, 2)) and araBant[1] == tuple(range(-8, 9, 2))
    with open(ayar, "r+b") as f: f.seek(4); f.write(struct.pack("<I", 2))
    s["kapali"] = ["ses"]; assert se.yaz(s) == "" and ayar_oku()[1] == 4 and all(c[-1] == 0 for c in ayar_oku()[2]), "Ses özelliği kapalı: işlenmez"
    s["kapali"] = []
    with open(ayar, "r+b") as f: f.write(struct.pack("<2I", 0x31455352, 0xFFFFFFFF))          # yarım kalmış yazım + sayaç sonu
    assert se.yaz(s) == "" and ayar_oku()[1] == 0
    s["eq"]["cihaz"] = {"{0.0.0.00000000}.{%08d-0000-0000-0000-000000000000}" % i: [0] * 19 for i in range(20)}
    son = list(s["eq"]["cihaz"])[-1]; se.yaz(s, son); c = ayar_oku()[2]
    assert len(c) == 16 and c[0][0] == son[-37:-1], "sığmayınca o anki çıkış kalır"

    # --- durum ve bekçi
    def sayac(surec, kapali=0, tik=0):
        v = [0] * 14; v[0], v[9], v[11] = surec, tik, kapali
        with open(durum, "wb") as f: f.write(struct.pack("<14i", *v))
    bastan(); assert kur(D1) == ""; b = se.Bekci()
    sayac(1, 1); assert not b.bak(0) and se.durum(D1) == "bekliyor", "yeniden başlamadan karışmaz"
    yeniden_basladi(); assert se.durum(D1) == "kapandi"
    with mock.patch.object(se, "is_admin", lambda: False): assert not b.bak(1) and se.takili(D1)
    with mock.patch.object(se, "is_admin", lambda: True):
        assert b.bak(2) and not se.takili(D1) and not b.bak(3), "bir kez çıkarır"
        assert kur(D1) == ""; sayac(1); b = se.Bekci()
        assert not any(b.bak(i * 30) or sayac(i + 2) for i in range(20)), "seyrek yeniden başlayan ses motoru çökme sayılmaz"
        assert [b.bak(1000 + i) or sayac(100 + i) for i in range(7)].count(True) == 1 and not se.takili(D1), "art arda çöküş"
    import ctypes
    simdi = ctypes.c_int(ctypes.windll.kernel32.GetTickCount()).value
    sayac(5, tik=simdi); assert se.isliyor(); sayac(5, tik=ctypes.c_int(simdi - 9000).value); assert not se.isliyor(); sayac(0, tik=simdi); assert not se.isliyor()
    # eklentinin yenisi gelirse "eski"
    bastan(); assert kur(D1) == ""; yeniden_basladi(); sayac(1)
    with mock.patch.object(se, "DLL", ayar): assert se.durum(D1) == "eski"
    with mock.patch.object(se, "DLL", os.path.join(se.KAYNAK, "eklenti.dll")): assert se.durum(D1) == "takili"
finally:
    sil()
print("SES EKLENTİSİ TESTİ OK")
