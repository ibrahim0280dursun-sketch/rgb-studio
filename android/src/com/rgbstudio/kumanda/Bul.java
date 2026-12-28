package com.rgbstudio.kumanda;

import android.content.SharedPreferences;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.InterfaceAddress;
import java.net.NetworkInterface;
import java.net.SocketTimeoutException;
import java.net.URL;
import java.security.MessageDigest;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.Set;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import org.json.JSONArray;
import org.json.JSONObject;

/** Bilgisayarı bulur: son adres, ev ağı (UDP), ev dışında tünel (ntfy.sh'taki imzalı not); davetle ilk eşleşme de burada. */
class Bul {
    interface Sonuc { void bulundu(JSONArray liste); }     // arama iş parçacığında çağrılır

    static final int PORT = 46771;                 // studio/telefon.py PORT
    static volatile String uzakAdres = "";                // imzası doğrulanmış tünel adresi (studio/uzak.py)
    static final long NOT_ARA = 15000;
    static volatile long notAni = -NOT_ARA;               // notun son okunduğu an
    private Thread uzakIs;                                 // süren uzak arama: ev ağındaki arama onu beklemez
    private volatile JSONObject uzakSonuc;                 // bitmiş ama henüz sayfaya verilmemiş uzak yanıt
    private final SharedPreferences kayit;

    Bul(SharedPreferences kayit) {
        this.kayit = kayit;
    }

    /** Telefon bu adresle aynı ağda mı? (Adres bilinmiyorsa evde sayılır.) */
    static boolean ayniAg(String ip) {
        if (!MainActivity.ozelIp(ip)) return true;
        try {
            byte[] hedef = InetAddress.getByName(ip).getAddress();
            for (NetworkInterface k : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!k.isUp() || k.isLoopback()) continue;
                for (InterfaceAddress a : k.getInterfaceAddresses()) {
                    byte[] b = a.getAddress().getAddress();
                    int uzunluk = a.getNetworkPrefixLength();
                    if (b.length != 4 || uzunluk < 1) continue;
                    int fark = 0;
                    for (int i = 0; i < 4; i++) fark = fark << 8 | (b[i] ^ hedef[i]) & 0xFF;
                    if (fark >>> 32 - uzunluk == 0) return true;
                }
            }
        } catch (Exception e) {
            // ağ yok
        }
        return false;
    }

    /** Bütün ağ kartlarının yayın adresleri. */
    private static Set<InetAddress> yayin() throws Exception {
        Set<InetAddress> l = new LinkedHashSet<>();
        for (NetworkInterface k : Collections.list(NetworkInterface.getNetworkInterfaces())) {
            if (!k.isUp() || k.isLoopback()) continue;
            for (InterfaceAddress a : k.getInterfaceAddresses()) if (a.getBroadcast() != null) l.add(a.getBroadcast());
        }
        l.add(InetAddress.getByName("255.255.255.255"));
        return l;
    }

    static void yolla(DatagramSocket s, byte[] veri, int port) throws Exception {
        for (InetAddress a : yayin()) {
            try {
                s.send(new DatagramPacket(veri, veri.length, a, port));
            } catch (java.io.IOException e) {
                // bu ağ kartından çıkamadı: ötekiler denenir
            }
        }
    }

    private static String oku(String adres, String anahtar, int baglanMs, int okuMs, int sinir) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(adres).openConnection();
        c.setConnectTimeout(baglanMs);
        c.setReadTimeout(okuMs);
        c.setInstanceFollowRedirects(false);               // anahtar başka adrese taşınmasın
        if (!anahtar.isEmpty()) c.setRequestProperty("X-Anahtar", anahtar);
        try {
            return metin(c.getInputStream(), sinir);
        } finally {
            c.disconnect();
        }
    }

    /** Davetteki tek kullanımlık kodla eşleşir: {"ip", "uzak", "ad", "mac", "anahtar"} ya da {"hata"}. */
    static JSONObject davetEsles(String adres, String kod) {
        String hata = "Bilgisayara ulaşılamadı";
        try {
            HttpURLConnection c = (HttpURLConnection) new URL(adres + "/esles").openConnection();
            c.setConnectTimeout(10000);
            c.setReadTimeout(15000);
            c.setInstanceFollowRedirects(false);
            c.setDoOutput(true);
            try {
                c.getOutputStream().write(new JSONObject().put("kod", kod).put("ad", "Telefon").toString().getBytes("UTF-8"));
                boolean oldu = c.getResponseCode() == 200;
                JSONObject y = new JSONObject(metin(oldu ? c.getInputStream() : c.getErrorStream(), 4096));
                if (oldu) return new JSONObject().put("anahtar", y.getString("anahtar")).put("ad", y.getString("ad"))
                    .put("mac", y.optString("mac")).put("ip", adres).put("uzak", true);
                hata = y.optString("hata", hata);
            } finally {
                c.disconnect();
            }
        } catch (Exception e) {
            // ulaşılamadı ya da yanıt RGB Studio'nun değil
        }
        try {
            return new JSONObject().put("hata", hata);
        } catch (org.json.JSONException e) {
            return new JSONObject();
        }
    }

    static String metin(InputStream giris, int sinir) throws Exception {
        try (InputStream i = giris) {
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            byte[] t = new byte[1024];
            for (int n; (n = i.read(t)) > 0 && o.size() < sinir; ) o.write(t, 0, n);
            return o.toString("UTF-8");
        }
    }

    /** RGB Studio'nun GET /adres yanıtı: {"ad", "mac", "ip"}; yanıt yoksa null. */
    static JSONObject sor(String ip) {
        try {
            return new JSONObject(oku("http://" + ip + ":" + PORT + "/adres", "", 800, 2000, 4096)).put("ip", ip);
        } catch (Exception e) {
            return null;
        }
    }

    /** Nottaki tünel adresi ("adres|zaman|HMAC", studio/uzak.py imzala); imza tutmuyorsa ya da not eskiyse null. */
    private static String notuCoz(String not, String gizli) throws Exception {
        String[] p = not.split("\\|");
        if (p.length != 3 || !p[0].matches("https://[a-z0-9-]+\\.trycloudflare\\.com")) return null;
        Mac m = Mac.getInstance("HmacSHA256");
        m.init(new SecretKeySpec(gizli.getBytes("UTF-8"), "HmacSHA256"));
        StringBuilder imza = new StringBuilder();
        for (byte b : m.doFinal((p[0] + "|" + p[1]).getBytes("UTF-8"))) imza.append(String.format("%02x", b));
        if (!MessageDigest.isEqual(imza.toString().getBytes("UTF-8"), p[2].getBytes("UTF-8"))) return null;
        return Math.abs(System.currentTimeMillis() / 1000 - Long.parseLong(p[1])) < 13 * 3600 ? p[0] : null;
    }

    /** Ev dışı: bilgisayarın bıraktığı nottan tünel adresini öğrenir, bilgisayara sorar; yanıt yoksa null. */
    static JSONObject uzakSor(SharedPreferences kayit) {
        try {
            String ayar = kayit.getString("uzak", ""), anahtar = kayit.getString("anahtar", "");
            if (ayar.isEmpty() || "null".equals(ayar) || anahtar.isEmpty()) return null;
            JSONObject u = new JSONObject(ayar);
            if (android.os.SystemClock.elapsedRealtime() - notAni > NOT_ARA) {
                notAni = android.os.SystemClock.elapsedRealtime();
                String son = "";
                for (String satir : oku("https://ntfy.sh/" + u.getString("konu") + "/json?poll=1&since=12h", "", 5000, 5000, 65536).split("\n")) {
                    if (satir.trim().isEmpty()) continue;
                    String a = notuCoz(new JSONObject(satir).optString("message"), u.getString("anahtar"));
                    if (a != null) son = a;
                }
                uzakAdres = son;
            }
            String a = uzakAdres;
            return a.isEmpty() ? null : new JSONObject(oku(a + "/adres", anahtar, 5000, 8000, 4096)).put("ip", a).put("uzak", true);
        } catch (Exception e) {
            return null;
        }
    }

    /** Uzak aramayı (sürmüyorsa ve bekleyen yanıtı yoksa) başlatır. */
    private synchronized Thread uzakBaslat() {
        if (uzakIs == null || !uzakIs.isAlive() && uzakSonuc == null) {
            uzakIs = new Thread(() -> uzakSonuc = uzakSor(kayit));
            uzakIs.start();
        }
        return uzakIs;
    }

    static Set<String> ara() {
        Set<String> ipler = new LinkedHashSet<>();
        try (DatagramSocket s = new DatagramSocket()) {
            s.setBroadcast(true);
            s.setSoTimeout(300);
            byte[] t = new byte[256];
            for (int i = 0; i < 2; i++) {
                yolla(s, "rgbstudio?".getBytes("UTF-8"), PORT);
                try {
                    while (true) {
                        DatagramPacket p = new DatagramPacket(t, t.length);
                        s.receive(p);
                        String ip = p.getAddress().getHostAddress();
                        if (new String(t, 0, p.getLength(), "UTF-8").startsWith("rgbstudio!") && MainActivity.ozelIp(ip)) ipler.add(ip);
                    }
                } catch (SocketTimeoutException e) {
                    // bu turun yanıtları bitti
                }
            }
        } catch (Exception e) {
            // ağ yok: boş liste
        }
        return ipler;
    }

    /** RGB Studio'ları arar: son adres (sonIp), ağ, ikisinde de yoksa tünel.
     *  Son adresteki bilgisayar aranan (ad) ise gerisi beklenmez; ad "" ise sonIp'de ne varsa o. */
    void bul(String sonIp, String ad, Sonuc s) {
        new Thread(() -> {
            JSONArray l = new JSONArray();
            Thread u = uzakBaslat();
            JSONObject son = MainActivity.ozelIp(sonIp) ? sor(sonIp) : null;
            if (son != null) l.put(son);
            if (son == null || !(ad.isEmpty() || ad.equals(son.optString("ad")))) {
                for (String ip : ara()) {
                    JSONObject o = ip.equals(sonIp) ? null : sor(ip);
                    if (o != null) l.put(o);
                }
            }
            if (l.length() == 0) {
                try {
                    u.join(ayniAg(sonIp) ? 1500 : 20000);      // evdeyken kapalı bilgisayar hemen bildirilir; geç gelen uzak yanıt sonraki turda
                } catch (InterruptedException e) {
                    // yanıt beklenmeden devam
                }
                if (uzakSonuc != null) l.put(uzakSonuc);
            }
            uzakSonuc = null;
            s.bulundu(l);
        }).start();
    }
}
