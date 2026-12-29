"""GERÇEK pencere: sahte cihazlarla açılır, bütün sayfalar gezilir; JavaScript hatası ve boş sayfa olmamalı, tepsideki
"Sayfa aç" sayfayı değiştirmeli, "Çıkış" pencereyi kapatmalı. Ekran ya da pywebview yoksa atlanır."""
import importlib.util, os, sys, threading, time
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
if sys.platform!="win32" or importlib.util.find_spec("webview") is None:
    print("ATLANDI (pencere açılamıyor)"); sys.exit(0)
from sahte import hatalar, kur
r, app, srv=kur("pencere")
r.OUTPUTS.step=lambda forced=False: None       # ses izleyicisi testte açılmaz: Ses özelliği gerçek cihazlara dokunmasın
import webview
from studio.duvar_studio import ekran, kutuphane
kutuphane.we_klasoru=lambda: "C:\\we"      # Wallpaper Engine'siz bilgisayarda da editör denensin
from studio import pawnio, pencere
pencere.animasyon_acik=lambda: True       # GitHub'ın Windows'unda animasyon efektleri kapalı: kapanış orada da denensin
pawnio_var=[False]; kurulan=[]
pawnio.kurulu=lambda: pawnio_var[0]            # sürücü yok: açılışta sorulur
def _kur(): kurulan.append(1); return {"kuruldu":False,"yeniden":False,"hata":"deneme hatası"}
pawnio.kur=_kur
sonuc=[]
def gez():
    try:
        while not webview.windows: time.sleep(0.05)
        w=webview.windows[0]; js=w.evaluate_js
        def bekle(kosul, ne):
            son=time.time()+20
            while time.time()<son:
                if js(kosul): return
                time.sleep(0.05)
            raise AssertionError(ne+" | JS hataları: "+str(js("window._h")))
        w.events.loaded.wait(30)
        js("window._h=[];addEventListener('error',e=>_h.push(e.message));addEventListener('unhandledrejection',e=>_h.push(String(e.reason)));0")
        bekle("typeof sayfaAc=='function'&&document.querySelectorAll('.menu-oge').length==%d" % len(r.PAGES), "menü kurulmadı")
        bekle("document.getElementById('durum').innerText.includes('Bağlı ')", "sayfa yüklenmeden gelen durum kayboldu")
        assert app._status_now[0].startswith("Bağlı "), app._status_now      # sayfa durum() ile bunu okur; eski kalırsa yazı takılır
        # PawnIO sorusu: yalnızca kullanılan (sahte RAM) seçili gelir; Devam deyince seçilmeyen özellik kapanır, kurulum denenmez
        bekle("document.querySelectorAll('dialog[open] .onay input').length==3", "PawnIO sorulmadı")
        assert js("[...document.querySelectorAll('dialog input')].map(i=>+i.checked).join('')")=="100"
        js("document.querySelector('dialog input').click()")
        assert "ram" not in app.s["kapali"]
        js("document.querySelector('dialog .dugme.onay').click()")
        bekle("!document.querySelector('dialog')&&durumu.kapali.includes('ram')&&durumu.kapali.includes('fan')", "yanıt işlenmedi")
        assert not kurulan
        js("sayfaAc('sistem').then(()=>0)")             # ikisi de kapalıyken (yalnızca anakart ışığı) kurma yolu kalır
        bekle("document.querySelectorAll('#ozellikler [data-pawnio]').length==1", "kur düğmesi yok")
        for k in ("ram", "fan"): app.s["kapali"].remove(k)
        js("ozellikYenile().then(()=>0)")
        bekle("document.querySelectorAll('.menu-oge').length==%d" % len(r.PAGES), "menü dönmedi")
        for k, ad in r.PAGES:
            app.uiq.put(("tray", "page:"+k))
            if k=="duvar":                         # editör kendi çerçevesinde
                C="document.querySelector('#duvar-cerceve.acik')?.contentWindow"
                bekle(C+"?.document.getElementById('ekran-bilgi').textContent.startsWith('Ekran 1')&&document.getElementById('duvar-cerceve').offsetWidth>500", "duvar kağıdı editörü açılmadı")
                assert js(C+".document.getElementById('mesaj').textContent")=="", js(C+".document.getElementById('mesaj').textContent")
                # Windows'ta ekran düzeni değişince açık editör kendiliğinden uyar
                asil=ekran.ekranlar; ekran.ekranlar=lambda: [dict(x=x, y=y, w=b, h=h, yogunluk=3.6, birincil=not x) for x, y, b, h in ((0,0,1920,1080), (-1080,-840,1080,1920), (1653,-1080,1921,1080))]
                bekle(C+".document.getElementById('ekran-bilgi').textContent.endsWith('Ekran 3: 1921×1080')", "yeni ekran düzeni görülmedi")
                ekran.ekranlar=asil
                # renk karesi ışıklardaki pencereyi açar: seçerken nesne değişir; Vazgeç eskiye döner, Tamam yazar
                js("window._rk={v:'#112233'};"+C+".document.body.append(window._re="+C+".renkSec('Renk',_rk,'v',()=>0));0")
                for dugme, beklenen in (("tehlike", "#112233"), ("onay", "#00ff0080")):
                    js("_re.querySelector('button').click()")
                    bekle("!!document.querySelector('dialog.pencere .rs-kare')", "duvar kağıdında renk penceresi açılmadı")
                    js("{const h=document.querySelector('dialog input[title=\"Hex kodu\"]');h.value='#00ff0080';h.dispatchEvent(new Event('input'))}")
                    assert js("_rk.v")=="#00ff0080", js("_rk.v")
                    js("document.querySelector('dialog .dugme.%s').click()" % dugme)
                    bekle("!document.querySelector('dialog')&&_rk.v==%r&&%s.kaydedilmemis()==%s" % (beklenen, C, "true" if dugme=="onay" else "false"), "renk "+dugme+" işlenmedi")
                js("_re.remove();"+C+".kirlet(false)")
                # sağ tık: öğenin hızlı menüsü kabukta açılır, Esc ve çerçevede tıklama kapatır, Sil öğeyi siler
                js(C+""".eval(`dosyadanTest = document.createElement('canvas'); dosyadanTest.width = 64; dosyadanTest.height = 36;
                  arkaKoy({ tur: 'resim', adres: dosyadanTest.toDataURL(), kimlik: null }, { ...bosTasarim([{ x: 0, y: 0, w: 1920, h: 1080, yogunluk: 4 }]), arka: bosArka('resim'),
                    ogeler: ['saat', 'hava'].map(tur => ({ ...OGE_ILK[tur], ekran: 0 })) })`);0""")
                bekle(C+".document.querySelectorAll('.ds-oge').length==2", "duvar kağıdı öğeleri kurulmadı")
                M="[...document.querySelectorAll('.acilir')].filter(m=>m.style.pointerEvents!='none')"
                sagtik=C+".document.querySelectorAll('.ds-oge')[%d].dispatchEvent(new ("+C+".MouseEvent)('contextmenu',{bubbles:true,cancelable:true,button:2,clientX:400,clientY:300}));0"
                for kapat in ("KeyboardEvent('keydown',{key:'Escape',bubbles:true})", "PointerEvent('pointerdown',{bubbles:true,button:1})"):
                    js(sagtik % 0)
                    assert js(M+"[0].innerText").split()[0]=="Saat" and js(M+"[0].querySelector('.pasif').textContent")=="Arkaya al"
                    js(C+".document.getElementById('alan').dispatchEvent(new ("+C+")."+kapat+");0")
                    assert js(M+".length")==0, "sağ tık menüsü kapanmadı"
                for ad, beklenen in (("Öne al", "hava,saat"), ("Arkaya al", "saat,hava"), ("Çoğalt", "saat,hava,saat"), ("Sil", "hava,saat")):
                    js(sagtik % 0 if ad!="Arkaya al" else sagtik % 1)
                    js("[...%s[0].querySelectorAll('button')].find(b=>b.textContent==%r).click()" % (M, ad))
                    assert js(C+".eval(\"t.ogeler.map(o=>o.tur).join()\")")==beklenen, ad+": "+js(C+".eval(\"t.ogeler.map(o=>o.tur).join()\")")
                js(C+".kirlet(false)")
                continue
            bekle("gorunenSayfa==%r&&!!sayfalar[%r]&&document.getElementById('sayfa').innerText.trim().length>40" % (k, k), k+" sayfası açılmadı")
            time.sleep(0.4)                        # sayfanın Python'dan istediği veriler gelsin
            assert js("!document.querySelector('.dugme .soru')"), k+": soru işareti düğmenin içinde"
            assert js("[...document.querySelectorAll('#sayfa :is(.renk-kare, .damali)')].every(e=>Math.abs(e.offsetWidth-e.offsetHeight)<=1)"), k+": renk kutusu kare değil"
            assert js("[...document.querySelectorAll('#sayfa > h1')].map(h=>h.textContent).join('|')")==ad, k+": sayfa başlığı"
        # kapatılan özelliğin sayfası istenirse (pawnioSor açık sayfayı yeniden açar) Sistem açılır
        app.s["kapali"].append("fan")
        js("ozellikYenile().then(()=>sayfaAc('fan')).then(()=>0)")
        bekle("gorunenSayfa=='sistem'&&document.querySelector('#sayfa > h1')?.textContent=='Sistem'", "kapalı sayfa istenince Sistem açılmadı")
        app.s["kapali"].remove("fan")
        js("ozellikYenile().then(()=>0)")
        bekle("document.querySelectorAll('.menu-oge').length==%d" % len(r.PAGES), "menü dönmedi")
        # Özellikler: kapatılan sayfa menüden kalkar, Sistem'de kalınır
        bekle("gorunenSayfa=='sistem'&&document.querySelectorAll('#ozellikler .onay').length==21", "Özellikler kartı yok")
        for n in (1, 0):
            bekle("(d=>!!d&&(d.click(),true))(document.querySelector('#ozellikler [data-k=ses] input:enabled'))", "ses kutucuğu yok")       # kart o an yeniden çiziliyor olabilir: bakış ve tıklama tek adımda
            bekle("document.querySelectorAll('.menu-oge').length==%d&&gorunenSayfa=='sistem'&&!!document.querySelector('.menu-oge.secili[data-id=sistem]')" % (len(r.PAGES)-n), "menü yenilenmedi")
            # kart yeniden çizilene kadar kutucuklar kilitlidir: yavaş bilgisayarda sıradaki adım eskisine denk gelmesin
            bekle("document.querySelectorAll('#ozellikler .onay input:enabled').length==21", "kart yenilenmedi")
        # sayfası olmayan özellikler: kartı / sekmesi kalkar, açılınca döner
        for k, sayfa, secici, kac in (("parlaklik", "cihazlar", "#ch-ekran-kart:not([hidden])", 1), ("wled", "cihazlar", "#ch-wled-kart:not([hidden])", 1), ("atolye", "isiklar", "#is-sekmeler .dugme", 5)):
            for acik in (False, True):
                (app.s["kapali"].remove if acik else app.s["kapali"].append)(k)
                js("ozellikYenile().then(()=>sayfaAc(%r)).then(()=>0)" % sayfa)
                bekle("gorunenSayfa==%r&&document.querySelectorAll(%r).length==%d" % (sayfa, secici, kac-(not acik)), k+(" dönmedi" if acik else " gizlenmedi"))
        # Işıklar > Mod: yalnızca Sistem'de açılanlar durur, hepsi kapalıyken sekme de yoktur
        for k in ("isi_uyari", "bildirim"):
            app.s[k] = True
        js("ozellikYenile().then(()=>sayfaAc('isiklar')).then(()=>0)")
        bekle("document.querySelectorAll('#is-sekmeler .dugme').length==6", "Mod sekmesi çıkmadı")
        js("[...document.querySelectorAll('#is-sekmeler .dugme')].at(-1).click()")
        bekle("[...document.querySelectorAll('#is-govde > .bolme > details > summary b')].map(b=>b.textContent).join()=='Isı uyarısı,Bildirim ışığı'", "Mod sekmesinde yalnızca açık özellikler durmalı")
        for k in ("isi_uyari", "bildirim"):
            app.s[k] = False
        js("ozellikYenile().then(()=>sayfaAc('sistem')).then(()=>sayfaAc('isiklar')).then(()=>0)")
        bekle("document.querySelectorAll('#is-sekmeler .dugme').length==5&&document.querySelector('#is-sekmeler .secili').textContent=='Efektler'", "Mod sekmesi kalkmadı")
        js("sayfaAc('sistem').then(()=>0)")
        bekle("gorunenSayfa=='sistem'&&document.querySelectorAll('#ozellikler .onay input:enabled').length==21", "Sistem açılmadı")
        # sürücü yokken "PawnIO'yu kur"; kurulamazsa nedeni ve indirme sayfası
        assert js("document.querySelectorAll('#ozellikler [data-pawnio]').length")==1
        js("document.querySelector('#ozellikler [data-pawnio]').click()")
        bekle("document.querySelector('dialog[open]')?.textContent.includes('deneme hatası')", "kurulum sonucu gösterilmedi")
        assert len(kurulan)==1
        js("document.querySelector('dialog .dugme').click()")
        pawnio_var[0]=True
        js("sayfaAc('sistem').then(()=>0)")
        bekle("document.querySelectorAll('#ozellikler .onay input:enabled').length==21&&!document.querySelector('[data-pawnio]')&&!document.querySelector('dialog')", "sürücü varken de kur düğmesi var")
        # açıklamalar: gizli / soru işareti (üzerine gelince açılır, Esc kapatır) / yazı
        GOR="[...document.querySelectorAll('#ss-govde %s')].filter(e=>e.getClientRects().length).length"
        bekle("document.body.dataset.ipucu=='soru'&&"+GOR%".soru"+">3", "soru işaretleri yok")
        assert js(GOR%".not")==0
        bekle("(document.getElementById('soru-kutu').matches(':popover-open')||!document.querySelector('#ss-govde .soru').dispatchEvent(new PointerEvent('pointerenter')))&&document.getElementById('soru-kutu').textContent.length>20", "soru işareti açılmadı")
        assert js("(()=>{const k=document.getElementById('soru-kutu').getBoundingClientRect();return k.left>=0&&k.top>=0&&k.right<=innerWidth&&k.bottom<=innerHeight})()"), "açıklama pencereden taşıyor"
        js("document.querySelector('#ss-govde .soru').dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))")
        bekle("!document.getElementById('soru-kutu').matches(':popover-open')", "Esc kapatmadı")
        for bicim, soru, yazi in (("gizli", False, False), ("yazi", False, True), ("soru", True, False)):
            bekle("!!document.querySelector('#ozellikler [data-ipucu=%s]')" % bicim, "açıklama seçimi yok")       # kart o an yeniden çiziliyor olabilir
            js("document.querySelector('#ozellikler [data-ipucu=%s]').click()" % bicim)
            bekle("document.body.dataset.ipucu==%r" % bicim, bicim)
            assert (js(GOR%".soru")>0, js(GOR%".not")>0)==(soru, yazi), bicim
        # kapanan paneller: başlığa tıklayınca içi gizlenir, "?" kapatmaz, sayfa yeniden açılınca öyle kalır
        P="[...document.querySelectorAll('#ss-govde .kart')].find(k=>k.querySelector('h2')?.textContent.includes('Kare hızı'))"
        js(P+".querySelector('.soru').click()")
        assert js("!"+P+".classList.contains('katli')"), "'?' paneli kapattı"
        js(P+".querySelector('h2').click()")
        bekle(P+".classList.contains('katli')&&"+P+".querySelector('.kat').getAttribute('aria-expanded')=='false'", "panel kapanmadı")
        assert js("[...%s.children].filter(e=>e.getClientRects().length).length" % P)==1, "kapalı panelde başlıktan başka şey görünüyor"
        time.sleep(0.3)                            # kayıt ayrı iş parçacığında yazılır
        assert app.s["katli_paneller"]==["sistem:Kare hızı"]
        js("sayfaAc('sistem').then(()=>0)")
        bekle(P+"?.classList.contains('katli')", "kapalı panel unutuldu")
        # arama: Türkçe harf farkı önemsiz; seçilince sayfaya gider, kapalı paneli açar
        js("sayfaAc('ses').then(()=>0)")
        bekle("gorunenSayfa=='ses'", "Ses açılmadı")
        js("dispatchEvent(new KeyboardEvent('keydown',{key:'k',ctrlKey:true,bubbles:true}))")
        bekle("!!document.querySelector('dialog.arama[open]')", "arama açılmadı")
        js("(()=>{const g=document.querySelector('.arama input');g.value='KARE HIZI';g.dispatchEvent(new Event('input'));g.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))})()")
        bekle("gorunenSayfa=='sistem'&&!document.querySelector('dialog')&&!!"+P+"&&!"+P+".classList.contains('katli')", "arama paneli açmadı")
        js(P+".querySelector('.kat').click()"); js(P+".querySelector('.kat').click()")
        bekle("!"+P+".classList.contains('katli')", "ok paneli açmadı")
        time.sleep(0.3)
        assert app.s["katli_paneller"]==[]
        # renk uyumu: eşit düğmeler, seçim, taslak ezilmez, kapalı özellikte kart yok
        js("sayfaAc('tema').then(()=>0)")
        bekle("document.querySelectorAll('#renk-uyumu .dugme').length==3", "renk uyumu kartı yok")
        assert js("document.querySelectorAll('#sayfa .kat').length")==0, "Tema panelleri kapanmaz"
        assert js("new Set([...document.querySelectorAll('#renk-uyumu .dugme')].map(b=>Math.round(b.getBoundingClientRect().width)+'x'+Math.round(b.getBoundingClientRect().height))).size")==1
        js("document.querySelectorAll('#renk-uyumu .dugme')[2].click()")
        bekle("document.querySelectorAll('#renk-uyumu .dugme')[2].classList.contains('secili')", "kaynak seçilmedi")
        assert app.s["renk_kaynak"]=="tema"
        V="getComputedStyle(document.documentElement).getPropertyValue('--vurgu').trim()"
        from studio import kopru_gorunum, renk_uyumu
        kopru_gorunum.we_ayari=lambda we: {}
        renk_uyumu.duvar_rengi=lambda k: ("#ff0000", None)
        eski=js(V); js("document.querySelectorAll('#renk-uyumu .dugme')[1].click()")
        bekle(V+"!='"+eski+"'&&[...document.querySelectorAll('.tema-sayfa .aciklama')].some(e=>!e.hidden&&e.textContent.includes('duvar kağıdından geliyor'))", "vurgu duvar kağıdına uymadı")
        kirmizi=js(V)
        js("document.querySelector('.tema-sayfa input[type=range]').value=50;document.querySelector('.tema-sayfa input[type=range]').dispatchEvent(new Event('input',{bubbles:true}))")
        bekle("sayfalar.tema.taslak()&&"+V+"=='"+eski+"'", "taslak kendi renginde değil")
        renk_uyumu.duvar_rengi=lambda k: ("#0000ff", None); app.s["renk_son"]=["#0000ff", None]
        js("olay('gorunum',null).then(()=>{window._bitti=1})"); bekle("window._bitti", "olay işlenmedi")
        assert js(V)==eski, "taslak ezildi"
        js("[...document.querySelectorAll('.tema-dugmeler .dugme')].find(b=>b.textContent=='Vazgeç').click()")
        bekle("!sayfalar.tema.taslak()&&"+V+"!='"+eski+"'&&"+V+"!='"+kirmizi+"'", "vazgeçince uyum geri gelmedi")
        # sayfa geçişi sürerken menüye basılınca beklenmez, hemen o sayfa açılır (tıklama, fareninki gibi o noktada ne varsa ona gider)
        js("window._anim=anim.sayfa; anim.sayfa=['yerinde','ikisi',60000,'ease']; sayfaAc('ses').then(()=>0)")
        bekle("gorunenSayfa=='ses'", "Ses açılmadı")
        js("(()=>{const r=document.querySelector('.menu-oge[data-id=tema]').getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;document.elementFromPoint(x,y).dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:x,clientY:y}))})()")
        bekle("gorunenSayfa=='tema'", "geçiş sürerken menü tıklanmıyor")
        js("sonGecis?.skipTransition(); anim.sayfa=_anim; 0")
        bekle("!sonGecis&&document.querySelectorAll('#renk-uyumu .dugme').length==3", "geçiş bitmedi")
        # "PC + mobil": kutucuk kapanınca telefonun ayarı açılır, değişikliği PC'yi değiştirmez; açılınca kalkar
        I="[...document.querySelectorAll('.ikili')].find(k=>k.textContent.startsWith('%s'))"
        K=I%"Kartlar"; U="[...document.querySelectorAll('.ikili')].find(k=>k.closest('.kart').querySelector('h2').textContent.startsWith('Üzerine gelince'))"
        bekle("document.querySelectorAll('.ikili > .onay input:checked').length==29", "PC + mobil kutucukları yok")
        # yazı tipi: boy piksel olarak yazılır (sınıra çekilir), kalınlık yazı tipine göre açılır, italik kutucuk; sonunda taslak atılır
        Y="[...document.querySelectorAll('.tema-sekme .kart')].find(k=>k.querySelector('h2').textContent.startsWith('Yazılar'))"
        SAYI=Y+".querySelector('.deger input')"; KALIN="[..."+Y+".querySelectorAll('.ikili')].find(k=>k.textContent.startsWith('Kalınlık'))"
        ORAN="+getComputedStyle(document.documentElement).getPropertyValue('--yazi-oran')"
        for yazilan, px, oran in (("10", "10", .71), ("999", "18", 1.29), ("", "18", 1.29)):
            js("(()=>{const g="+SAYI+";g.value='"+yazilan+"';g.dispatchEvent(new Event('change'))})()")
            assert js(SAYI+".value")==px
            bekle("Math.abs("+ORAN+f"-{oran})<.001", "yazılan boy uygulanmadı: "+yazilan)
        assert not js(KALIN+".hidden"), "Segoe UI'nin kalınlığı gizli"
        SEC="(ad=>{const s="+Y+".querySelector('select');s.add(new Option(ad,ad));s.value=ad;s.dispatchEvent(new Event('change'))})"
        js(SEC+"('Webdings')"); bekle(KALIN+".hidden&&getComputedStyle("+KALIN+").display=='none'", "tek kalınlıklı yazı tipinde kalınlık görünüyor")
        js(SEC+"('Segoe UI')"); assert not js(KALIN+".hidden")
        js(Y+".querySelector('.italik input').click()")
        bekle("getComputedStyle(document.body).fontStyle=='italic'", "italik açılmadı")
        js(Y+".querySelector('.italik input').click()")
        bekle("getComputedStyle(document.body).fontStyle=='normal'", "italik kapanmadı")
        js("[...document.querySelectorAll('.tema-dugmeler .dugme')].find(b=>b.textContent=='Vazgeç').click()")
        bekle("!sayfalar.tema.taslak()&&document.querySelectorAll('.ikili > .onay input:checked').length==29", "yazı tipi taslağı atılmadı")
        js(K+".querySelector('.onay input').click()"); js(U+".querySelector('.onay input').click()")
        assert js(K+".querySelectorAll('input[type=range]').length")==2 and js(U+".querySelectorAll('.dizi.esit').length")==2
        assert js("[...document.querySelectorAll('.ikili > .onay > span')].every(e=>getComputedStyle(e).display!='none')"), "PC + mobil yazısı gizli"
        kose=js("document.documentElement.style.getPropertyValue('--kose')")
        # değer tıklanıp klavyeyle yazılır: Esc ve boş bırakmak değiştirmez, sınır dışı sınıra çekilir
        for yazilan, tus, beklenen in (("40", "Enter", "%40"), ("70", "Escape", "%40"), ("", "Enter", "%40"), ("999", "Enter", "Yassı")):
            js("(()=>{const d="+K+".querySelectorAll('.deger')[1];d.click();const g=d.querySelector('input');g.value='"+yazilan+"';g.dispatchEvent(new KeyboardEvent('keydown',{key:'"+tus+"',bubbles:true}))})()")
            bekle(K+".querySelectorAll('.deger')[1].textContent=='"+beklenen+"'", "değer yazılamadı: "+yazilan+" "+tus)
        js(U+".querySelectorAll('.dizi.esit')[1].children[7].click()")
        js("[...document.querySelectorAll('.tema-dugmeler .dugme')].find(b=>b.textContent=='Kaydet').click()")
        bekle("!sayfalar.tema.taslak()&&document.querySelectorAll('.ikili > .onay input:checked').length==27", "ayrı telefon ayarı kaydedilmedi")
        assert app.user_themes[-1]["colors"]["mobil"]=={"kart_kose": 100, "ustune": "salla"}, app.user_themes[-1]["colors"]["mobil"]
        assert js("document.documentElement.style.getPropertyValue('--kose')")==kose and js("document.body.dataset.ustune")=="yuksel"
        js(K+".querySelector('.onay input').click()")
        assert js(K+".querySelectorAll('input[type=range]').length")==1
        js("[...document.querySelectorAll('.tema-dugmeler .dugme')].find(b=>b.textContent=='Vazgeç').click()")
        bekle("!sayfalar.tema.taslak()", "vazgeçilmedi")
        js("sayfaAc('sistem').then(()=>0)")            # Özellikler'den kapatınca programın rengi de hemen döner
        bekle("document.querySelector('#ozellikler [data-k=renk] input')", "renk uyumu kutucuğu yok")
        js("document.querySelector('#ozellikler [data-k=renk] input').click()")
        bekle(V+"=='"+eski+"'", "özellik kapanınca vurgu dönmedi")
        js("sayfaAc('tema').then(()=>0)")
        bekle(V+"=='"+eski+"'&&document.getElementById('renk-uyumu')&&!document.querySelector('#renk-uyumu .dugme')", "kapalı özellikte kart duruyor")
        w.resize(980, 660)                         # en küçük pencerede de menü sığar: taşarsa Işıklar açılınca bütün sayfa yukarı kayıyordu
        bekle("innerHeight<670", "pencere küçülmedi")
        js("sayfaAc('isiklar').then(()=>0)")
        bekle("gorunenSayfa=='isiklar'&&!!document.querySelector('.modlar .etkin')", "Işıklar açılmadı")
        kok="document.documentElement"
        assert js(kok+".scrollTop")==0 and js(kok+".scrollHeight<="+kok+".clientHeight"), "küçük pencerede sayfa kayıyor"
        assert js("document.getElementById('guc').getBoundingClientRect().bottom<=innerHeight"), "ışık düğmesi ekranın dışında"
        # efekt vitrini: kaydırmadan bütün önizlemeler hazır olur; ışık açılıp kısılınca (telefon, tepsi) yeniden çizilen liste bir an bile boş kalmaz
        T="[...document.querySelectorAll('.modlar canvas')]"
        js("document.querySelector('.modlar').scrollTop=0")
        bekle(T+".length>90&&sayfalar.isiklar.hazir()=="+T+".length", "önizlemeler kaydırmadan yüklenmedi")
        js("window._bos=null; new MutationObserver((_,g)=>{const t="+T+"; if(t[0]===window._ilk) return; g.disconnect(); window._bos=t.filter(c=>c.width<2).length}).observe(document.getElementById('is-govde'),{childList:true}); window._ilk="+T+"[0]; olay('yenile',null)")
        bekle("window._bos!==null", "liste yeniden çizilmedi")
        assert js("window._bos")==0, ("yeniden çizilen kart boş", js("window._bos"))
        assert js("_h.length")==0, js("_h")
        # 14.44: tepsiye gizlenen sayfa uyur; o sırada gelen olay kaybolmaz, pencere açılınca işlenir
        from System import Action, Func, Object
        from studio import pencere
        pencere.UYKU=0.2; app.tray=NS(notify=lambda *a: None)
        uyuyor=lambda: w.native.Invoke(Func[Object](lambda: w.native.browser.webview.CoreWebView2.IsSuspended))
        bekle("!document.documentElement.className.includes('perdeli')&&!document.getAnimations().some(a=>a.effect.pseudoElement?.includes('view-tr'))", "animasyon bitmedi")
        w.native.Invoke(Action(w.native.Close))
        time.sleep(0.15); assert w.native.Visible, "kapanış animasyonu oynamadan gizlendi"
        son=time.time()+10
        while not uyuyor() and time.time()<son: time.sleep(0.05)
        assert uyuyor(), "gizli sayfa uyumadı"
        app.uiq.put(("status", ("Uykuda gelen", "ok"))); time.sleep(0.3)
        assert uyuyor() and time.time()-app.ui_beat<2, "olay sayfayı uyandırdı ya da döngüyü durdurdu"
        app.uiq.put(("tray", "page:ses"))
        son=time.time()+10
        while uyuyor() and time.time()<son: time.sleep(0.05)
        bekle("gorunenSayfa=='ses'&&document.visibilityState=='visible'&&document.getElementById('durum').innerText.includes('Uykuda gelen')", "uyanan sayfa olayı işlemedi")
        bekle("!document.documentElement.className.includes('perdeli')&&!document.body.style.animation", "açılış animasyonu bitmedi")
        son=time.time()+3                          # çerçevenin belirmesini Python sayar: animasyonsuz sayfa ondan önce biter
        while (w.native.Opacity<1 or w.native.AllowTransparency) and time.time()<son: time.sleep(0.05)
        assert w.native.Opacity==1 and not w.native.AllowTransparency, "pencere saydam kaldı"
        import ctypes                              # 14.0: Windows "kapanabilir miyim" diye sorunca (WM_QUERYENDSESSION) evet denir
        assert ctypes.windll.user32.SendMessageW(ctypes.c_void_p(w.native.Handle.ToInt64()), 0x0011, 0, 0)==1, "Windows'un kapanması durduruluyor"
        from System.Drawing import Icon            # 14.18: başlık simgesi rgb_studio.ico'dan gelir, eski kalabilen exe'den değil
        piksel=lambda i: [i.ToBitmap().GetPixel(x, y).ToArgb() for x in range(0, 32, 5) for y in range(0, 32, 5)]
        assert piksel(w.native.Icon)==piksel(Icon(r.ICON_ICO)), "pencere simgesi rgb_studio.ico değil"
        sonuc.append("tamam")
    except BaseException as e:
        sonuc.append(repr(e))
    app.uiq.put(("tray", "quit"))
threading.Thread(target=gez, daemon=True).start()
app.uiq.put(("status", ("Bağlı  ·  5 cihaz", "ok")))       # motor sayfadan önce bağlanır: yazı "Bağlanıyor…" kalmamalı
r.run(app)
assert sonuc==["tamam"], sonuc
assert not app.running and not hatalar, hatalar
print("GERÇEK PENCERE TESTİ OK"); sys.stdout.flush(); os._exit(0)
