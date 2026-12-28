"""13.3 klasör düzeni: eski düzenden taşıma, eski dosyaların temizliği, güncelleme yedeği ve yedeğe geri dönüş."""
import os, pathlib, shutil, subprocess, sys, tempfile, time, zipfile
_TEST = os.path.dirname(os.path.abspath(__file__))
_PROG = os.path.join(os.path.dirname(_TEST), "program", "dosyalar")
sys.path.insert(0, _PROG)
import rgb_studio as r

td = tempfile.mkdtemp(prefix="rgb_klasor_test_")
r.LOG_DIR = os.path.join(td, "log")


def yaz(*yol, metin=""):
    p = os.path.join(*yol)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(metin)
    return p


oku = lambda *yol: open(os.path.join(*yol), encoding="utf-8").read()
var = lambda *yol: os.path.exists(os.path.join(*yol))
try:
    # --- 1) eski düzen: her şey exe'nin yanında; güncelleme dosyalar/ klasörünü ve yönlendirmeleri getirdi
    kok = os.path.join(td, "RGB Studio"); yeni = os.path.join(kok, "dosyalar")
    yaz(yeni, "rgb_studio.py"); yaz(yeni, "studio", "ayarlar.py")
    yaz(kok, "rgb_studio_ayarlar.json", metin="eski ayar"); yaz(kok, "loglar", "a.txt", metin="log")
    yaz(kok, "runtime", "base_python.txt"); yaz(kok, "runtime", "x._pth", metin=os.path.join(kok, "runtime") + "\nimport site\n")
    yaz(kok, "studio", "ayarlar.py"); yaz(kok, "arayuz", "index.html"); yaz(kok, "kurulum.py"); yaz(kok, "rgb_studio.ico")
    yaz(kok, "rgb_studio.py", metin="# eski_duzen yönlendirmesi"); yaz(kok, "Kurulum.bat", metin='@"%~dp0dosyalar\\Kurulum.bat"')
    yaz(kok, "notlarım.txt", metin="benim"); yaz(kok, "RGB Studio.exe")
    r.migrate_old_layout(kok, yeni)
    assert oku(yeni, "rgb_studio_ayarlar.json") == "eski ayar" and not var(kok, "rgb_studio_ayarlar.json")
    assert oku(yeni, "loglar", "a.txt") == "log" and not var(kok, "loglar") and var(kok, "runtime")
    assert oku(yeni, "runtime", "x._pth").startswith(os.path.join(yeni, "runtime") + "\n"), oku(yeni, "runtime", "x._pth")
    yaz(yeni, "runtime", "x._pth", metin=os.path.join(kok, "runtime"))     # kopya yarım kaldıysa yol sonra düzelir
    r.migrate_old_layout(kok, yeni)
    assert oku(yeni, "runtime", "x._pth") == os.path.join(yeni, "runtime")
    # eski kopya kapanırken ayarı eski yere yazdıysa (daha yeni) o alınır; daha eskiyse yenisi kalır
    p = yaz(kok, "rgb_studio_ayarlar.json", metin="daha yeni"); os.utime(p, (time.time() + 5, time.time() + 5))
    r.migrate_old_layout(kok, yeni)
    assert oku(yeni, "rgb_studio_ayarlar.json") == "daha yeni"
    p = yaz(kok, "rgb_studio_ayarlar.json", metin="bayat"); os.utime(p, (1, 1))
    r.migrate_old_layout(kok, yeni)
    assert oku(yeni, "rgb_studio_ayarlar.json") == "daha yeni" and not var(kok, "rgb_studio_ayarlar.json")
    # temizlik: exe / görev henüz eski yeri açıyorsa yönlendirmeler kalır
    assert r.clean_old_layout(False, kok, yeni) is True
    assert not var(kok, "studio") and not var(kok, "arayuz") and not var(kok, "kurulum.py") and not var(kok, "rgb_studio.ico")
    assert var(kok, "rgb_studio.py") and var(kok, "Kurulum.bat") and var(kok, "runtime")
    assert r.clean_old_layout(True, kok, yeni) is False
    assert sorted(os.listdir(kok)) == ["RGB Studio.exe", "dosyalar", "notlarım.txt"], os.listdir(kok)


    # --- 2) dosyalar/ başka bir klasöre (ör. Belgeler) konduysa oradaki aynı adlı şeylere dokunulmaz
    kok3 = os.path.join(td, "Belgeler"); yeni3 = os.path.join(kok3, "dosyalar")
    yaz(yeni3, "rgb_studio.py"); yaz(kok3, "studio", "sarki.mp3"); yaz(kok3, "loglar", "b.txt"); yaz(kok3, "runtime", "c.txt")
    yaz(kok3, "Kurulum.bat", metin="başka program"); yaz(kok3, "arayuz", "x")
    once = sorted(os.listdir(kok3))
    r.migrate_old_layout(kok3, yeni3)
    assert r.clean_old_layout(True, kok3, yeni3) is False
    assert sorted(os.listdir(kok3)) == once and var(kok3, "studio", "sarki.mp3") and var(kok3, "loglar", "b.txt")

    # --- 3) güncelleme: o anki sürüm yedek/ klasörüne alınır, ayarlar yedeğe girmez, açılınca yedek silinir
    app = os.path.join(td, "kurulu", "dosyalar")
    yaz(app, "rgb_studio.py", metin="eski"); yaz(app, "studio", "a.py", metin="eski a"); yaz(app, "rgb_studio_ayarlar.json", metin="ayar")
    yaz(app, "yedek", "cop.py")
    z = os.path.join(td, "g.zip")
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("RGB Studio/dosyalar/rgb_studio.py", "yeni"); f.writestr("RGB Studio/dosyalar/studio/a.py", "yeni a")
        f.writestr("RGB Studio/dosyalar/rgb_studio_ayarlar.json", "zipteki ayar"); f.writestr("RGB Studio/rgb_studio.py", "# eski_duzen")
    yaz(td, "g.zip.imza", metin="sahte")
    try: r.install(pathlib.Path(z).as_uri(), "9.9", app); raise SystemExit("imzasız zip kuruldu")
    except RuntimeError as e: assert "imza" in str(e)
    assert oku(app, "rgb_studio.py") == "eski" and var(app, "yedek", "cop.py")      # hiçbir şeye dokunulmadı
    # gerçek anahtarın "deneme" için attığı imza: programdaki açık anahtar onun eşi
    IMZA = "jPxNSAGjADGds7lEK133FDPnzojOEsWO/zuJcw0iVhUNAsqUc+Xs692BZnpnYkMzasIJp9DHz1ZF2NcpcYR2EJi15SS6HN2Fv5TPrPh/yvdxvPBIUcqCJMbr9giVo45O/rz/Mk+/pPZ6tIpt3ik5ie3z8wk2ScSMMCSD+syVQPO35+f+DceEGMfQZB1tUIgCFwDPfep6MuhThcUlU+sTEhlLL3bp6FxZ2Y/TrqD9/n51XOvFB6A4PyrkOP3tDaXXVhsTtkbLAce7H9rJDp4WqyGgcLAtu9Yy7airakntOez8DpopHpamsqsS7BVBzBTAyyWJ3e/5wsJpAs+ACrQ5tx+dlJhdUmrSHFHOWsFVf1djMw/Pr7RfUs5wyQ0dkKFOYAvcb+zfKwFR2PqA6s4ng4b7NGrAdIHAei8Lrk78ZwT7bUpkyVbp3T42OpzMVqOX4gG+EkFDYt129app7AzlinCd/iypXMs5rzaWuaRv7W1U1fcjnYaqaP/HF2QMnoJ4"
    assert r.imza_dogru(b"deneme", IMZA) and not r.imza_dogru(b"Deneme", IMZA) and not r.imza_dogru(b"deneme", "") and not r.imza_dogru(b"deneme", "A" + IMZA[1:])
    import hashlib
    r.imza_dogru = lambda veri, imza: veri == f"rgb-studio 9.9 {hashlib.sha256(open(z, 'rb').read()).hexdigest()}".encode()
    r.install(pathlib.Path(z).as_uri(), "9.9", app)
    assert oku(app, "rgb_studio.py") == "yeni" and oku(app, "studio", "a.py") == "yeni a"
    assert oku(app, "yedek", "rgb_studio.py") == "eski" and oku(app, "yedek", "studio", "a.py") == "eski a"
    assert not var(app, "yedek", "cop.py") and not var(app, "yedek", "rgb_studio_ayarlar.json") and not var(app, "dosyalar")
    assert oku(app, "rgb_studio_ayarlar.json") == "ayar"
    eski_app = r.APP_DIR; r.APP_DIR = app
    try: r.drop_backup()
    finally: r.APP_DIR = eski_app
    assert not var(app, "yedek")
    # bozuk zip: hiçbir şeye dokunulmaz
    with zipfile.ZipFile(z, "w") as f: f.writestr("RGB Studio/baska.txt", "x")
    try: r.install(pathlib.Path(z).as_uri(), "9.9", app); raise SystemExit("bozuk zip kuruldu")
    except RuntimeError: pass
    assert oku(app, "rgb_studio.py") == "yeni" and not var(app, "yedek")

    # --- 4) yeni sürüm yüklenemiyorsa rgb_studio.py yedeği geri koyar ve onu açar
    bozuk = os.path.join(td, "bozuk")
    shutil.copy2(os.path.join(_PROG, "rgb_studio.py"), yaz(bozuk, "rgb_studio.py"))
    yaz(bozuk, "studio", "__init__.py", metin="raise RuntimeError('bozuk güncelleme')")
    iz = os.path.join(td, "geri.txt")
    yaz(bozuk, "yedek", "rgb_studio.py", metin=f"open({iz!r}, 'w').write('geri')")
    subprocess.run([sys.executable, os.path.join(bozuk, "rgb_studio.py")], timeout=30, capture_output=True)
    for _ in range(50):
        if os.path.exists(iz): break
        time.sleep(0.2)
    assert os.path.exists(iz), "yedekteki sürüm açılmadı"
    assert not var(bozuk, "yedek") and "geri" in oku(bozuk, "rgb_studio.py")

    # --- 5) dağıtım: zip dosyalar/ klasörünü ve eski sürümler için yönlendirmeleri taşır
    yml = oku(os.path.dirname(_TEST), ".github", "workflows", "surum.yml")
    assert "program/dosyalar" in yml and "eski_duzen.py" in yml and "Kurulum.bat" in yml
    import re
    for yol in set(re.findall(r"program/[\w./]+", yml)):          # iş akışının andığı her dosya yerinde (13.3: sürüm dosyası eski yolda kalmıştı)
        assert var(os.path.dirname(_TEST), yol), yol
    # sürüm notları: dalların notlar/*.md dosyaları tek bölümde toplanır, CHANGELOG.md'nin gerisi değişmez
    betik = os.path.join(os.path.dirname(_TEST), ".github", "notlari_topla.py")
    assert ".github/notlari_topla.py" in yml
    dp = os.path.join(td, "depo")
    topla = lambda v: subprocess.run([sys.executable, betik, v], cwd=dp, capture_output=True, encoding="utf-8", check=True).stdout.strip()
    yaz(dp, "CHANGELOG.md", metin="# Sürüm geçmişi\n\n## 1.0\n- eski\n")
    assert topla("1.1") == "- eski" and oku(dp, "CHANGELOG.md") == "# Sürüm geçmişi\n\n## 1.0\n- eski\n"       # not yoksa dokunulmaz
    yaz(dp, "notlar", "b.md", metin="- ikinci ş\n"); yaz(dp, "notlar", "a.md", metin="- birinci\n\n")
    assert topla("1.1") == "- birinci\n- ikinci ş" and not os.listdir(os.path.join(dp, "notlar"))
    assert oku(dp, "CHANGELOG.md") == "# Sürüm geçmişi\n\n## 1.1\n- birinci\n- ikinci ş\n\n## 1.0\n- eski\n"
    yaz(dp, "notlar", "c.md", metin="- sonradan")                 # bölüm elle yazılmışsa ona eklenir
    assert topla("1.1") == "- sonradan\n- birinci\n- ikinci ş" and oku(dp, "CHANGELOG.md").count("## 1.1") == 1
    # Sürüm notları sayfası: zip'e giren dosya, depoda kökteki; ikisi de varsa yenisi. Kurulu programın üst klasöründeki başka dosya okunmaz
    assert re.search(r"cp .*CHANGELOG\.md.* \"\$D/dosyalar/\"", yml)
    _yer = r.APP_DIR, r.ROOT_DIR
    r.ROOT_DIR = os.path.join(dp, "program"); r.APP_DIR = os.path.join(r.ROOT_DIR, "dosyalar")
    yaz(dp, "CHANGELOG.md", metin="# Sürüm geçmişi\n\n## 1.1\n- **bir** `iki`\n  üç\n- dört\n\n## 1.0 ve öncesi\n- eski\n")
    assert r.tum_notlar() == [{"surum": "1.1", "notlar": ["bir iki üç", "dört"]}, {"surum": "1.0 ve öncesi", "notlar": ["eski"]}]
    yaz(r.APP_DIR, "CHANGELOG.md", metin="## 1.2\n- yeni\n"); os.utime(os.path.join(dp, "CHANGELOG.md"), (1, 1)); assert r.tum_notlar()[0]["surum"] == "1.2"
    os.remove(os.path.join(r.APP_DIR, "CHANGELOG.md")); r.ROOT_DIR = os.path.join(dp, "RGB Studio"); assert r.tum_notlar() == []
    # sürüm denetimi GitHub API'sine gitmez (anahtarsız istek IP başına saatte 60: 403 rate limit exceeded); güncelleme sonrası notlar bilgisayardan okunur
    import io, urllib.response
    istek = []; ag = {"surum": "99.1", "notlar": "# Sürüm geçmişi\n\n## 99.1\n- yeni ş\n- iki\n\n## 99.0\n- eski\n"}
    def sahte_get(url, timeout=6):
        istek.append(url)
        if url.startswith("https://raw."):
            if ag["notlar"] is None: raise OSError("HTTP Error 429")
            return io.BytesIO(ag["notlar"].encode())
        return urllib.response.addinfourl(io.BytesIO(), {}, f"https://github.com/{r.REPO}/releases" + (f"/tag/v{ag['surum']}" if ag["surum"] else ""))
    _get, r._get = r._get, sahte_get
    zip_adresi = f"https://github.com/{r.REPO}/releases/download/v99.1/RGB-Studio-v99.1.zip"
    assert r.check_latest() == ("99.1", zip_adresi, "- yeni ş\n- iki")
    assert '"RGB-Studio-v${{ steps.ver.outputs.v }}.zip"' in yml                  # zip'in adı akışla aynı
    ag["notlar"] = None; assert r.check_latest() == ("99.1", zip_adresi, "")      # notlar okunamasa da güncelleme sunulur
    for ag["surum"] in (r.APP_VERSION, "1.0", ""): assert r.check_latest() is None, ag["surum"]
    assert istek and not [u for u in istek if "api.github.com" in u], istek
    istek.clear(); gelen = []
    yaz(r.APP_DIR, "CHANGELOG.md", metin=f"## {r.APP_VERSION}\n- **bu** sürüm\n\n## 1.0\n- eski\n"); r.whats_new(lambda *n: gelen.append(n))
    yaz(r.APP_DIR, "CHANGELOG.md", metin="## 1.0\n- eski\n"); r.whats_new(lambda *n: gelen.append(n))      # bu sürümün notu yok: pencere açılmaz
    assert gelen == [(r.APP_VERSION, "- **bu** sürüm")] and not istek, (gelen, istek)
    r._get = _get
    r.APP_DIR, r.ROOT_DIR = _yer
    assert "eski_duzen" in oku(_PROG, "eski_duzen.py") and r.STUBS["rgb_studio.py"] == "eski_duzen"
finally:
    shutil.rmtree(td, ignore_errors=True)
print("KLASÖR DÜZENİ TESTİ OK")
