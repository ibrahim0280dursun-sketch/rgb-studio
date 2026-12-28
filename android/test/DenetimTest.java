package com.rgbstudio.kumanda;

import java.nio.ByteBuffer;
import java.util.Arrays;
import java.util.Random;

/** Android'e bağlı olmayan işlevlerin denetimi; derle.sh her derlemeden önce çalıştırır (java -ea). */
class DenetimTest {
    // uzak.imzala(adres, 1700000000, "deneme-anahtari"): telefon_test aynı yazıyı Python'da da üretir
    private static final String NOT = "https://ornek-deneme.trycloudflare.com|1700000000|00813fec1c4353dc74ae0af5e460fdeaafcd34038efd2fdd2fa194cb4d8857b7";
    private static final String ANAHTAR = "deneme-anahtari", ADRES = "https://ornek-deneme.trycloudflare.com";
    private static final long AN = 1700000000;

    public static void main(String[] x) throws Exception {
        not();
        adresler();
        kareler();
        System.out.println("DenetimTest tamam");
    }

    private static void not() throws Exception {
        assert ADRES.equals(Denetim.notuCoz(NOT, ANAHTAR, AN + 60));
        assert Denetim.notuCoz(NOT, "baska-anahtar", AN) == null;
        assert Denetim.notuCoz(NOT.replace("ornek", "kotu"), ANAHTAR, AN) == null;      // imza bu adresin değil
        assert Denetim.notuCoz(NOT.replace("|17", "|18"), ANAHTAR, AN + 100000000) == null;      // zaman oynanmış
        assert Denetim.notuCoz(NOT.substring(0, NOT.length() - 1), ANAHTAR, AN) == null;
        assert Denetim.notuCoz(NOT.replace("trycloudflare.com", "ornek.com"), ANAHTAR, AN) == null;
        assert Denetim.notuCoz("", ANAHTAR, AN) == null;
        assert ADRES.equals(Denetim.notuCoz(NOT, ANAHTAR, AN + 13 * 3600 - 1));
        for (int fark : new int[] {13 * 3600, -13 * 3600}) assert Denetim.notuCoz(NOT, ANAHTAR, AN + fark) == null;      // eski ya da gelecekten
    }

    /** Yan yana (V önce, U önce) ve ayrı renk düzlemleri, dolgulu satır, tek sayılı kenar: hepsinde yavaş ama açık yöntemle aynı baytlar. */
    private static void kareler() {
        Random r = new Random(1);
        for (int[] b : new int[][] {{8, 4}, {1280, 720}, {960, 540}, {9, 5}, {7, 7}, {2, 2}}) for (int adim = 1; adim < 4; adim++)
            for (int dolgu : new int[] {0, 1, 48}) for (int once = 0; once < 3; once++) for (boolean dogrudan : new boolean[] {false, true}) {
                int w = b[0], h = b[1], n = (w / 2 - 1) * adim + 1, satir = w / 2 * adim + dolgu, son = (h / 2 - 1) * satir + n;
                ByteBuffer y = rastgele(r, (h - 1) * (w + dolgu) + w, dogrudan), u, v;
                if (once == 2 || adim == 1) {              // ayrı düzlemler; son satırda dolgu yok
                    u = rastgele(r, son, dogrudan);
                    v = rastgele(r, son, dogrudan);
                } else {                                   // aynı belleğe bir bayt arayla bakan iki düzlem: 0 NV21, 1 NV12
                    ByteBuffer ortak = rastgele(r, son + 1, dogrudan);
                    v = parca(ortak, once, son);
                    u = parca(ortak, 1 - once, son);
                }
                byte[] beklenen = new byte[w * h * 3 / 2], kare = new byte[beklenen.length];
                for (int i = 0; i < h; i++) for (int x = 0; x < w; x++) beklenen[i * w + x] = y.get(i * (w + dolgu) + x);
                for (int i = 0, o = w * h; i < h / 2; i++) for (int x = 0; x < n; x += adim) {
                    beklenen[o++] = v.get(i * satir + x);
                    beklenen[o++] = u.get(i * satir + x);
                }
                for (int tur = 0; tur < 2; tur++) {        // dizi yeniden kullanılır
                    Nv21.cevir(y, w + dolgu, u, v, satir, adim, w, h, kare);
                    assert Arrays.equals(beklenen, kare) : w + "x" + h + " adim " + adim + " dolgu " + dolgu + " duzen " + once;
                }
            }
    }

    private static ByteBuffer rastgele(Random r, int n, boolean dogrudan) {
        byte[] d = new byte[n];
        r.nextBytes(d);
        ByteBuffer b = dogrudan ? ByteBuffer.allocateDirect(n) : ByteBuffer.allocate(n);
        b.put(d).clear();
        return b;
    }

    private static ByteBuffer parca(ByteBuffer b, int yer, int n) {
        ByteBuffer p = b.duplicate();
        p.position(yer).limit(yer + n);
        return p.slice();
    }

    private static void adresler() {
        for (String ip : new String[] {"10.0.0.5", "127.0.0.1", "192.168.1.20", "172.16.0.1", "172.31.255.254"}) assert Denetim.ozelIp(ip) : ip;
        for (String ip : new String[] {null, "", "8.8.8.8", "172.15.0.1", "172.32.0.1", "192.169.1.1", "10.1.2", "192.168.1", "192.168.1.2.3", "10.1.2.3.4",
            "10.0.0.5.ornek.com", "10.0.0.5:80", "bilgisayar"}) assert !Denetim.ozelIp(ip) : ip;
        String anim = "{\"acilis\":[\"isik\",\"yok\",1000,\"ease\"],\"kapanis\":[\"%s\",\"yok\",%s,\"steps(4)\"]}";
        assert Denetim.kapanisMs(String.format(anim, "tv", "450")) == 450 && Denetim.kapanisMs(String.format(anim, "tv", "90000")) == 1500;
        assert Denetim.kapanisMs(String.format(anim, "yok", "450")) == 0 && Denetim.kapanisMs("") == 0 && Denetim.kapanisMs("{\"kapanis\":[]}") == 0;
        String[] d = Denetim.davet("rgbstudio://ornek-deneme.trycloudflare.com/ABCDefgh_123-456");
        assert ADRES.equals(d[0]) && "ABCDefgh_123-456".equals(d[1]);
        for (String b : new String[] {"null", "", "https://ornek-deneme.trycloudflare.com/ABCDefgh_123-456", "rgbstudio://ornek.com/ABCDefgh_123-456",
            "rgbstudio://trycloudflare.com.ornek.com/ABCDefgh_123-456", "rgbstudio://a@b.trycloudflare.com/ABCDefgh_123-456",
            "rgbstudio://ornek-deneme.trycloudflare.com/kisa", "rgbstudio://ornek-deneme.trycloudflare.com/ABCDefgh_123-456/ek"}) assert Denetim.davet(b) == null : b;
    }
}
