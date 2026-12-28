package com.rgbstudio.kumanda;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/** Kısa HTTP istekleri: arama, eşleşme, tünel notu, bildirim düğmeleri, güncelleme. Süreleri çağıran seçer. */
class Istek {
    static HttpURLConnection ac(String adres, int baglanMs, int okuMs) throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(adres).openConnection();
        c.setConnectTimeout(baglanMs);
        c.setReadTimeout(okuMs);
        c.setInstanceFollowRedirects(false);               // anahtar başka adrese taşınmasın
        return c;
    }

    /** Yanıtın en çok ~sinir baytı. govde null: GET, reddi IOException; değilse POST, reddi Baglanti.Hata (iletisi yanıtın ham gövdesi). */
    static String yolla(String adres, String anahtar, String govde, int baglanMs, int okuMs, int sinir) throws IOException, Baglanti.Hata {
        HttpURLConnection c = ac(adres, baglanMs, okuMs);
        if (!anahtar.isEmpty()) c.setRequestProperty("X-Anahtar", anahtar);
        try {
            if (govde != null) {
                c.setDoOutput(true);
                try (OutputStream o = c.getOutputStream()) {
                    o.write(govde.getBytes("UTF-8"));
                }
                if (c.getResponseCode() >= 400) throw new Baglanti.Hata(metin(c.getErrorStream(), sinir));
            }
            return metin(c.getInputStream(), sinir);
        } finally {
            c.disconnect();
        }
    }

    private static String metin(InputStream giris, int sinir) throws IOException {
        try (InputStream i = giris) {
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            byte[] t = new byte[1024];
            for (int n; (n = i.read(t)) > 0 && o.size() < sinir; ) o.write(t, 0, n);
            return o.toString("UTF-8");
        }
    }
}
