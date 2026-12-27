package com.rgbstudio.kumanda;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.Color;
import android.net.Uri;
import android.net.wifi.WifiManager;
import android.os.Build;
import android.os.Bundle;
import android.view.KeyEvent;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebView;
import android.webkit.WebViewClient;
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
import java.security.SecureRandom;
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.Set;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * RGB Studio kumandasının ince kabuğu: arayüz bilgisayardan gelir (arayuz/telefon). Kabuk yalnızca tarayıcının
 * yapamadığını yapar: bilgisayarı ağda (UDP) ya da ev dışındayken tünel adresinden bulur, kapalıyken uyandırır (Wake on LAN). Açılış ekranı: assets/index.html.
 */
public class MainActivity extends Activity {
    static volatile MainActivity acik;             // Guncelleme sonucu buradaki sayfaya yazar
    static final int PORT = 46771;                 // studio/telefon.py PORT
    private static final String BAS = "file:///android_asset/index.html";
    // Açılış ekranının adresine eklenir: öteki bilgisayarların anahtarlarını (pcler) yalnızca o okur, bağlanılan bilgisayarın sayfası okuyamaz
    private final String basEk = "#" + new java.math.BigInteger(128, new SecureRandom()).toString(16);
    private WebView web;
    private volatile String davetAdres = "", davetKod = "";      // okutulan QR (ev dışından ilk eşleşme); kullanıcı onaylayınca kullanılır
    private volatile String yeniAdres = "";                // davetle az önce eşleşilen tünel adresi: git() açabilsin
    private SharedPreferences kayit;
    private Kamera kamera;                                 // yayın sürüyor (Kabuk.kamera); yalnızca arayüz iş parçacığı dokunur
    private String kameraIstek = "";                       // izin sorulurken seçilen kamera
    private EkEkran ekEkran;                               // telefon ek ekran (Kabuk.ekEkran); yalnızca arayüz iş parçacığı dokunur
    private boolean ekranAcik, ekranKisik;                 // sayfanın son isteği (ekranAyarla)
    private boolean tamEkran;                              // tuş ızgarası açık (Kabuk.ekran)
    private static volatile String uzakAdres = "";                // imzası doğrulanmış tünel adresi (studio/uzak.py)
    private static final long NOT_ARA = 15000;
    private static volatile long notAni = -NOT_ARA;               // notun son okunduğu an
    private Thread uzakIs;                                 // süren uzak arama: ev ağındaki arama onu beklemez
    private volatile JSONObject uzakSonuc;                 // bitmiş ama henüz sayfaya verilmemiş uzak yanıt

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        acik = this;
        kayit = getSharedPreferences("kumanda", MODE_PRIVATE);
        web = new WebView(this);
        renkle();
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.addJavascriptInterface(new Kabuk(), "Kabuk");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public void onPageStarted(WebView w, String adres, Bitmap simge) {
                kameraDur();
                ekEkranDur();
                ekranAyarla(false, false, false);          // bağlantı koptu / yenilendi: karanlık ya da tam ekran kalmasın
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView w, WebResourceRequest istek) {
                Uri u = istek.getUrl();                    // Kabuk yalnızca bilgisayarın sayfasına açık: başka her adres tarayıcıda
                if (BAS.equals(u.toString()) || bilgisayarMi(u)) return false;
                tarayicidaAc(u);
                return true;
            }

            @Override
            public void onReceivedError(WebView w, WebResourceRequest istek, WebResourceError hata) {
                if (istek.isForMainFrame()) w.loadUrl(BAS + basEk);
            }

            @Override
            public void onReceivedHttpError(WebView w, WebResourceRequest istek, WebResourceResponse yanit) {
                if (istek.isForMainFrame()) w.loadUrl(BAS + basEk);       // tünel ayakta, bilgisayar değil (Cloudflare hata sayfası)
            }
        });
        web.setDownloadListener((adres, ua, yer, tur, boy) -> tarayicidaAc(Uri.parse(adres)));    // yeni APK
        setContentView(web);
        // tam ekranda sistem sayfayı klavyenin üstüne sığdırmaz: yer burada açılır (ince pay gizli çubuğundur, sayılmaz)
        web.setOnApplyWindowInsetsListener((v, pay) -> {
            int alt = tamEkran && pay.getSystemWindowInsetBottom() > getResources().getDisplayMetrics().heightPixels / 5 ? pay.getSystemWindowInsetBottom() : 0;
            ViewGroup.MarginLayoutParams yer = (ViewGroup.MarginLayoutParams) v.getLayoutParams();
            if (yer.bottomMargin != alt) {
                yer.bottomMargin = alt;
                v.setLayoutParams(yer);
            }
            return v.onApplyWindowInsets(pay);
        });
        if (b == null && (getIntent().getFlags() & Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY) == 0) davetAl(getIntent());
        web.loadUrl(BAS + basEk);
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        if (davetAl(i)) web.loadUrl(BAS + basEk);
    }

    /** rgbstudio://<tünel>/<kod>: tarayıcıda açılan QR sayfasından (telefon.js davetEkrani). Bağlantıyı herkes yazabilir: açılış ekranı sormadan hiçbir yere bağlanılmaz. */
    private boolean davetAl(Intent i) {
        String[] p = String.valueOf(i.getDataString()).split("/");
        if (p.length != 4 || !"rgbstudio:".equals(p[0]) || !p[2].matches("[a-z0-9-]+\\.trycloudflare\\.com") || !p[3].matches("[\\w-]{16}")) return false;
        davetAdres = "https://" + p[2];
        davetKod = p[3];
        return true;
    }

    /** Sayfanın dışında kalan yerler (durum / gezinme çubuğu, sayfa yüklenirkenki zemin) bilgisayardaki temanın zemin renginde. */
    private void renkle() {
        int zemin = 0xFF0D0817;
        try {
            zemin = Color.parseColor(new JSONObject(kayit.getString("tema", "")).getString("--zemin").substring(0, 7));
        } catch (Exception e) {
            // henüz bağlanılmadı: varsayılan renk
        }
        web.setBackgroundColor(zemin);
        Window w = getWindow();
        w.setStatusBarColor(zemin);
        w.setNavigationBarColor(zemin);
        w.getDecorView().setSystemUiVisibility((Color.luminance(zemin) > 0.4f      // açık temada koyu simgeler
            ? View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR : 0)
            | (tamEkran ? View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION : 0));
    }

    /** tam: çubuklar gizli; acik: ekran kendiliğinden kapanmaz; kisik: en düşük parlaklık. Kamera yayınında ekran hep açık ve kısıktır. */
    private void ekranAyarla(boolean tam, boolean acik, boolean kisik) {
        ekranAcik = acik;
        ekranKisik = kisik;
        Window w = getWindow();
        if (acik || kamera != null) w.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        else w.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        WindowManager.LayoutParams p = w.getAttributes();
        p.screenBrightness = kisik ? 0.01f : kamera != null ? 0.1f : WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE;
        if (android.os.Build.VERSION.SDK_INT >= 28)        // çentiğin yanı da kullanılsın: sayfa safe-area ile boşluk bırakır
            p.layoutInDisplayCutoutMode = tam ? WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES
                : WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_DEFAULT;
        w.setAttributes(p);
        tamEkran = tam;
        renkle();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }

    @Override
    protected void onPause() {
        web.onPause();
        super.onPause();
    }

    @Override
    protected void onStop() {
        kameraDur();                                       // Android arka plandaki uygulamaya kamerayı vermez
        ekEkranDur();
        super.onStop();
    }

    @Override
    public void onRequestPermissionsResult(int no, String[] izinler, int[] yanit) {
        if (yanit.length > 0 && yanit[0] == PackageManager.PERMISSION_GRANTED) kameraBasla(kameraIstek);
        else kameraYaz("", "Kamera izni verilmedi. Telefonun ayarlarından RGB Studio'ya kamera izni ver.");
    }

    /** Telefonu bilgisayarın ek ekranı yapar: sayfanın üstünü kaplar, geri tuşu kapatır. */
    private void ekEkranBasla() {
        Uri u = Uri.parse(String.valueOf(web.getUrl()));
        if (ekEkran != null || !bilgisayarMi(u)) return;
        boolean tam = tamEkran, acik = ekranAcik, kisik = ekranKisik;
        ekEkran = new EkEkran(this, u.getScheme() + "://" + u.getAuthority(), kayit.getString("anahtar", ""), yazi -> {
            EkEkran e = ekEkran;
            ekEkran = null;
            web.post(() -> ((ViewGroup) e.getParent()).removeView(e));      // yüzey yok olurken çağrılmış olabilir: görünüm sonra kalkar
            setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED);
            ekranAyarla(tam, acik, kisik);
            web.evaluateJavascript("window.ekEkranBitti&&ekEkranBitti(" + JSONObject.quote(yazi) + ")", null);
        });
        setRequestedOrientation(ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE);
        ekranAyarla(true, true, false);
        addContentView(ekEkran, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
    }

    private void ekEkranDur() {
        if (ekEkran != null) ekEkran.kapat("");
    }

    @Override
    public void onBackPressed() {
        if (ekEkran != null) {
            if (!ekEkran.klavyeKapat()) ekEkranDur();       // önce klavye, sonra ek ekran kapanır
        } else super.onBackPressed();
    }

    /** Yayın sürerken (kamera, ek ekran) Wi-Fi'nin güç tasarrufunu kapatır: açıkken kareler öbek öbek, geç gelir. Bırakan: release(). */
    static WifiManager.WifiLock wifiTut(Context c) {
        WifiManager.WifiLock k = ((WifiManager) c.getApplicationContext().getSystemService(Context.WIFI_SERVICE)).createWifiLock(
            Build.VERSION.SDK_INT >= 29 ? WifiManager.WIFI_MODE_FULL_LOW_LATENCY : WifiManager.WIFI_MODE_FULL_HIGH_PERF, "rgb-studio");
        k.setReferenceCounted(false);
        k.acquire();
        return k;
    }

    /** yon: "on" / "arka". */
    private void kameraBasla(String yon) {
        Uri u = Uri.parse(String.valueOf(web.getUrl()));
        if (!bilgisayarMi(u)) return;
        if (checkSelfPermission(android.Manifest.permission.CAMERA) != PackageManager.PERMISSION_GRANTED) {
            kameraIstek = yon;
            requestPermissions(new String[] {android.Manifest.permission.CAMERA}, 1);
            return;
        }
        kameraDur();
        Kamera[] yeni = new Kamera[1];
        yeni[0] = kamera = new Kamera(this, u.getScheme() + "://" + u.getAuthority(), kayit.getString("anahtar", ""), yazi -> runOnUiThread(() -> {
            if (kamera != yeni[0]) return;                 // bu arada öteki kameraya geçildi
            kamera = null;
            ekranAyarla(tamEkran, ekranAcik, ekranKisik);
            kameraYaz("", yazi);
        }));
        ekranAyarla(tamEkran, ekranAcik, ekranKisik);
        kamera.basla("on".equals(yon));
        kameraYaz(yon, "");
    }

    private void kameraDur() {
        Kamera k = kamera;
        kamera = null;
        if (k == null) return;
        k.dur();
        ekranAyarla(tamEkran, ekranAcik, ekranKisik);
        kameraYaz("", "");
    }

    private void kameraYaz(String yon, String yazi) {
        web.evaluateJavascript("window.kameraDurum&&kameraDurum(" + JSONObject.quote(yon) + "," + JSONObject.quote(yazi) + ")", null);
    }

    @Override
    protected void onDestroy() {
        if (acik == this) acik = null;
        super.onDestroy();
    }

    void guncelleHata(String yazi) {
        runOnUiThread(() -> web.evaluateJavascript("window.guncelleHata&&guncelleHata(" + JSONObject.quote(yazi) + ")", null));
    }

    /** İstenirse (PC > Ses) ses tuşları bilgisayarın sesini değiştirir: yalnızca kumanda açıkken. */
    @Override
    public boolean dispatchKeyEvent(KeyEvent e) {
        int k = e.getKeyCode();
        String adres = web.getUrl();
        if ((k != KeyEvent.KEYCODE_VOLUME_UP && k != KeyEvent.KEYCODE_VOLUME_DOWN) || !"1".equals(kayit.getString("ses_tusu", ""))
            || adres == null || !bilgisayarMi(Uri.parse(adres))) return super.dispatchKeyEvent(e);
        if (e.getAction() == KeyEvent.ACTION_DOWN)
            web.evaluateJavascript("window.sesTusu&&sesTusu(" + (k == KeyEvent.KEYCODE_VOLUME_UP) + ")", null);
        return true;
    }

    private void tarayicidaAc(Uri u) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, u));
        } catch (ActivityNotFoundException e) {
            // tarayıcı yok: yapacak bir şey yok
        }
    }

    static boolean ozelIp(String ip) {
        return ip != null && ip.matches("(10|127|192\\.168|172\\.(1[6-9]|2\\d|3[01]))(\\.\\d{1,3}){2,3}");
    }

    private static boolean bilgisayarMi(Uri u) {
        if (!uzakAdres.isEmpty() && u.toString().startsWith(uzakAdres + "/")) return true;
        return "http".equals(u.getScheme()) && u.getPort() == PORT && ozelIp(u.getHost());
    }

    /** Telefon bu adresle aynı ağda mı? (Adres bilinmiyorsa evde sayılır.) */
    private static boolean ayniAg(String ip) {
        if (!ozelIp(ip)) return true;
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

    private static void yolla(DatagramSocket s, byte[] veri, int port) throws Exception {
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
    private static JSONObject davetEsles(String adres, String kod) {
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
                        if (new String(t, 0, p.getLength(), "UTF-8").startsWith("rgbstudio!") && ozelIp(ip)) ipler.add(ip);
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

    /** Sayfadaki JavaScript'in çağırdığı yöntemler (window.Kabuk). */
    private class Kabuk {
        @JavascriptInterface
        public int surum() {
            try {
                return getPackageManager().getPackageInfo(getPackageName(), 0).versionCode;
            } catch (Exception e) {
                return 0;
            }
        }

        // shortcut: anahtar, bulunan bilgisayarın sayfasına kimliği doğrulanmadan açıktır (bağlantı zaten şifresiz HTTP); TLS gelirse sertifikaya bağla
        @JavascriptInterface
        public String oku(String ad) {
            ad = kayitAdi(ad);
            return ad == null ? "" : kayit.getString(ad, "");
        }

        private String kayitAdi(String ad) {
            return !ad.startsWith("pcler") ? ad : ad.equals("pcler" + basEk) ? "pcler" : null;
        }

        @JavascriptInterface
        public void yaz(String ad, String deger) {
            ad = kayitAdi(ad);
            if (ad == null) return;
            if ("uzak".equals(ad) && !deger.equals(kayit.getString(ad, ""))) notAni = -NOT_ARA;      // başka bilgisayara geçildi: onun notu hemen okunsun
            kayit.edit().putString(ad, deger).apply();
            if ("tema".equals(ad)) runOnUiThread(MainActivity.this::renkle);
        }

        /** Tuş ızgarası (deste.js): bkz. ekranAyarla. */
        @JavascriptInterface
        public void ekran(boolean tam, boolean acik, boolean kisik) {
            runOnUiThread(() -> ekranAyarla(tam, acik, kisik));
        }

        /** Telefonu bilgisayarın kamerası yapar: "on" / "arka"; "" durdurur. Durum sayfadaki kameraDurum(yon, yazi)'ye gider. */
        @JavascriptInterface
        public void kamera(String yon) {
            runOnUiThread(() -> {
                if (yon.isEmpty()) kameraDur();
                else kameraBasla(yon);
            });
        }

        /** Telefonu bilgisayarın ek ekranı yapar (EkEkran.java); bitince sayfadaki ekEkranBitti(yazi) çağrılır. */
        @JavascriptInterface
        public void ekEkran() {
            runOnUiThread(MainActivity.this::ekEkranBasla);
        }

        /** Bağlı bilgisayarın sunduğu APK'yı indirir ve kurar (onayı Android sorar). */
        @JavascriptInterface
        public void guncelle() {
            runOnUiThread(() -> {
                Uri u = Uri.parse(String.valueOf(web.getUrl()));
                if (bilgisayarMi(u))
                    new Thread(() -> Guncelleme.kur(MainActivity.this, u.getScheme() + "://" + u.getAuthority() + "/rgb-studio.apk")).start();
            });
        }

        @JavascriptInterface
        public void basaDon() {
            runOnUiThread(() -> web.loadUrl(BAS + basEk));
        }

        /** Onay bekleyen davetin adresi; yoksa "". */
        @JavascriptInterface
        public String davet() {
            return davetAdres;
        }

        /** Daveti kabul eder (eşleşir, sonuç sayfadaki eslesti(yanit)'a gider) ya da siler. */
        @JavascriptInterface
        public void davetYanit(boolean evet) {
            String adres = davetAdres, kod = davetKod;
            davetAdres = davetKod = "";
            if (!evet || adres.isEmpty()) return;
            new Thread(() -> {
                JSONObject y = davetEsles(adres, kod);
                if (y.has("anahtar")) yeniAdres = adres;
                runOnUiThread(() -> web.evaluateJavascript("window.eslesti&&eslesti(" + y + ")", null));
            }).start();
        }

        @JavascriptInterface
        public void git(String ip) {
            if (!yeniAdres.isEmpty() && ip.equals(yeniAdres)) uzakAdres = yeniAdres;
            if (ozelIp(ip)) runOnUiThread(() -> web.loadUrl("http://" + ip + ":" + PORT + "/"));
            else if (!uzakAdres.isEmpty() && ip.equals(uzakAdres)) runOnUiThread(() -> web.loadUrl(uzakAdres + "/"));
        }

        /** RGB Studio'ları arar: son adres (sonIp), ağ, ikisinde de yoksa tünel. Sonuç sayfadaki bulundu(liste)'ye gider.
         *  Son adresteki bilgisayar aranan (ad) ise gerisi beklenmez; ad "" ise sonIp'de ne varsa o. */
        @JavascriptInterface
        public void bul(String sonIp, String ad) {
            new Thread(() -> {
                JSONArray l = new JSONArray();
                Thread u = uzakBaslat();
                JSONObject son = ozelIp(sonIp) ? sor(sonIp) : null;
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
                runOnUiThread(() -> web.evaluateJavascript("window.bulundu&&bulundu(" + l + ")", null));
            }).start();
        }

        @JavascriptInterface
        public boolean evde(String ip) {
            return ayniAg(ip);
        }

        /** Sihirli paket (Wake on LAN): 6 x FF + 16 x MAC, UDP 9. */
        @JavascriptInterface
        public void uyandir(String mac) {
            String[] p = mac.split(":");
            if (p.length != 6) return;
            byte[] veri = new byte[102];
            for (int i = 0; i < 6; i++) veri[i] = (byte) 0xFF;
            for (int i = 6; i < 102; i++) veri[i] = (byte) Integer.parseInt(p[i % 6], 16);
            new Thread(() -> {
                try (DatagramSocket s = new DatagramSocket()) {
                    s.setBroadcast(true);
                    for (int i = 0; i < 3; i++) {
                        yolla(s, veri, 9);
                        Thread.sleep(200);
                    }
                } catch (Exception e) {
                    // ağ yok: sayfa bilgisayarı bulamayınca söyler
                }
            }).start();
        }
    }
}
