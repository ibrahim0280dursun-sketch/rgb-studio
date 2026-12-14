package com.rgbstudio.kumanda;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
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
import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * RGB Studio kumandasının ince kabuğu: arayüz bilgisayardan gelir (arayuz/telefon). Kabuk yalnızca tarayıcının
 * yapamadığını yapar: bilgisayarı ağda bulur (UDP) ve kapalıyken uyandırır (Wake on LAN). Açılış ekranı: assets/index.html.
 */
public class MainActivity extends Activity {
    private static final int PORT = 46771;                 // studio/telefon.py PORT
    private static final String BAS = "file:///android_asset/index.html";
    private WebView web;
    private SharedPreferences kayit;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        kayit = getSharedPreferences("kumanda", MODE_PRIVATE);
        web = new WebView(this);
        web.setBackgroundColor(0xFF0D0817);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.addJavascriptInterface(new Kabuk(), "Kabuk");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView w, WebResourceRequest istek) {
                Uri u = istek.getUrl();                    // Kabuk yalnızca bilgisayarın sayfasına açık: başka her adres tarayıcıda
                if (BAS.equals(u.toString()) || bilgisayarMi(u)) return false;
                tarayicidaAc(u);
                return true;
            }

            @Override
            public void onReceivedError(WebView w, WebResourceRequest istek, WebResourceError hata) {
                if (istek.isForMainFrame()) w.loadUrl(BAS);
            }
        });
        web.setDownloadListener((adres, ua, yer, tur, boy) -> tarayicidaAc(Uri.parse(adres)));    // yeni APK
        setContentView(web);
        web.loadUrl(BAS);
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

    private void tarayicidaAc(Uri u) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, u));
        } catch (ActivityNotFoundException e) {
            // tarayıcı yok: yapacak bir şey yok
        }
    }

    private static boolean ozelIp(String ip) {
        return ip != null && ip.matches("(10|127|192\\.168|172\\.(1[6-9]|2\\d|3[01]))(\\.\\d{1,3}){2,3}");
    }

    private static boolean bilgisayarMi(Uri u) {
        return "http".equals(u.getScheme()) && u.getPort() == PORT && ozelIp(u.getHost());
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

    /** RGB Studio'nun GET /adres yanıtı: {"ad", "mac", "ip"}; yanıt yoksa null. */
    private static JSONObject sor(String ip) {
        try {
            HttpURLConnection c = (HttpURLConnection) new URL("http://" + ip + ":" + PORT + "/adres").openConnection();
            c.setConnectTimeout(1500);
            c.setReadTimeout(3000);
            try (InputStream i = c.getInputStream()) {
                ByteArrayOutputStream o = new ByteArrayOutputStream();
                byte[] t = new byte[1024];
                for (int n; (n = i.read(t)) > 0 && o.size() < 4096; ) o.write(t, 0, n);
                return new JSONObject(o.toString("UTF-8")).put("ip", ip);
            } finally {
                c.disconnect();
            }
        } catch (Exception e) {
            return null;
        }
    }

    private static Set<String> ara() {
        Set<String> ipler = new LinkedHashSet<>();
        try (DatagramSocket s = new DatagramSocket()) {
            s.setBroadcast(true);
            s.setSoTimeout(500);
            byte[] t = new byte[256];
            for (int i = 0; i < 3; i++) {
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
            return kayit.getString(ad, "");
        }

        @JavascriptInterface
        public void yaz(String ad, String deger) {
            kayit.edit().putString(ad, deger).apply();
        }

        @JavascriptInterface
        public void basaDon() {
            runOnUiThread(() -> web.loadUrl(BAS));
        }

        @JavascriptInterface
        public void git(String ip) {
            if (ozelIp(ip)) runOnUiThread(() -> web.loadUrl("http://" + ip + ":" + PORT + "/"));
        }

        /** Ağdaki RGB Studio'ları arar (sonIp ayrıca doğrudan denenir); sonuç sayfadaki bulundu(liste)'ye gider. */
        @JavascriptInterface
        public void bul(String sonIp) {
            new Thread(() -> {
                Set<String> ipler = ara();
                if (ozelIp(sonIp)) ipler.add(sonIp);
                JSONArray l = new JSONArray();
                for (String ip : ipler) {
                    JSONObject o = sor(ip);
                    if (o != null) l.put(o);
                }
                runOnUiThread(() -> web.evaluateJavascript("window.bulundu&&bulundu(" + l + ")", null));
            }).start();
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
