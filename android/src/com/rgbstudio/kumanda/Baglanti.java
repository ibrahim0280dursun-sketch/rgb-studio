package com.rgbstudio.kumanda;

import android.net.Uri;
import java.io.BufferedInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.security.SecureRandom;
import java.util.Locale;
import javax.net.ssl.SSLParameters;
import javax.net.ssl.SSLSocket;
import javax.net.ssl.SSLSocketFactory;
import org.json.JSONObject;

/**
 * Kamera ve ek ekranın bilgisayara açtığı iki yönlü bağlantı (studio/telefon.py _kanal_ac). Evde düz POST; ev dışında tünel yalnızca
 * WebSocket geçirir: aynı baytlar TLS içinde, ikili iletilerle akar. giris ve cikis ikisinde de düz bayt akışıdır.
 */
class Baglanti {
    static class Hata extends Exception {                  // bilgisayarın yazılı reddi
        Hata(String yazi) { super(yazi); }
    }

    final boolean uzak;
    InputStream giris;
    OutputStream cikis;
    private final Uri adres;
    private final String anahtar;
    private final Socket duz = new Socket();
    private Socket soket = duz;                            // evde duz, ev dışında onun üstündeki TLS
    private String bas = "";

    /** adres: "http://ip:port" ya da "https://<tünel>". */
    Baglanti(String adres, String anahtar) {
        this.adres = Uri.parse(adres);
        this.anahtar = anahtar;
        uzak = "https".equals(this.adres.getScheme());
    }

    void ac(String yol, int bekle) throws IOException, Hata {
        String ad = adres.getHost();
        int port = uzak ? 443 : adres.getPort();
        duz.connect(new InetSocketAddress(ad, port), uzak ? 10000 : 4000);
        duz.setTcpNoDelay(true);
        if (uzak) {
            SSLSocket t = (SSLSocket) ((SSLSocketFactory) SSLSocketFactory.getDefault()).createSocket(duz, ad, port, true);
            SSLParameters p = t.getSSLParameters();
            p.setEndpointIdentificationAlgorithm("HTTPS"); // sertifikadaki ad da denetlensin: SSLSocket kendiliğinden bakmaz
            t.setSSLParameters(p);
            soket = t;
        }
        sure(bekle);
        OutputStream o = soket.getOutputStream();
        DataInputStream g = new DataInputStream(new BufferedInputStream(soket.getInputStream(), 1 << 16));
        o.write(((uzak ? "GET " : "POST ") + yol + " HTTP/1.1\r\nHost: " + ad + "\r\nX-Anahtar: " + anahtar + "\r\n"
            + (uzak ? "Upgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: "
                + android.util.Base64.encodeToString(rastgele(16), android.util.Base64.NO_WRAP) + "\r\n" : "") + "\r\n").getBytes("UTF-8"));
        StringBuilder s = new StringBuilder();
        for (int b; s.indexOf("\r\n\r\n") < 0; s.append((char) b))
            if ((b = g.read()) < 0 || s.length() > 8192) throw new IOException();
        bas = s.toString();
        if (bas.indexOf(uzak ? " 101 " : " 200 ") != 8) throw new Hata(neden(g));      // "HTTP/1.1 200 OK"
        giris = uzak ? new Giris(g) : g;
        cikis = uzak ? new Cikis(o) : o;
    }

    /** Ret yanıtındaki {"hata": "…"}; tünel bağlantıyı açık tutabildiği için kapanış beklenmez. */
    private static String neden(InputStream g) {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        try {
            for (int b; o.size() < 4096 && (b = g.read()) >= 0; ) {
                if (b == '{') o.reset();                   // tünel gövdenin önüne parça boyu koyabilir
                o.write(b);
                if (b == '}') break;
            }
            return new JSONObject(o.toString("UTF-8")).getString("hata");
        } catch (Exception e) {
            return "Bilgisayardaki RGB Studio'yu güncelle";
        }
    }

    /** Yanıttaki başlık ya da null; tünel adların harflerini küçültebilir. */
    String baslik(String ad) {
        int i = bas.toLowerCase(Locale.ROOT).indexOf("\r\n" + ad.toLowerCase(Locale.ROOT) + ": ");
        return i < 0 ? null : bas.substring(i + ad.length() + 4, bas.indexOf("\r\n", i + 2));
    }

    void sure(int ms) throws IOException {
        soket.setSoTimeout(ms);
    }

    /** Ağ işi: arayüz iş parçacığında çağrılmaz. Süren bağlanmayı ve okumayı da keser. */
    void kapat() {
        try {
            duz.close();                                   // TLS'in vedası beklenmez
        } catch (IOException e) {
            // zaten kapalı
        }
    }

    private static final SecureRandom RASTGELE = new SecureRandom();

    private static byte[] rastgele(int n) {
        byte[] b = new byte[n];
        RASTGELE.nextBytes(b);
        return b;
    }

    /** Her yazış maskeli bir ikili ileti olur. */
    private static class Cikis extends OutputStream {
        private final OutputStream o;

        Cikis(OutputStream o) { this.o = o; }

        @Override
        public void write(int b) throws IOException {
            write(new byte[] {(byte) b}, 0, 1);
        }

        @Override
        public void write(byte[] v, int yer, int n) throws IOException {
            int bas = n < 126 ? 2 : n < 65536 ? 4 : 10;
            byte[] c = new byte[bas + 4 + n], maske = rastgele(4);
            c[0] = (byte) 0x82;
            c[1] = (byte) (0x80 | (bas == 2 ? n : bas == 4 ? 126 : 127));
            for (int i = bas - 1, k = n; i > 1; i--, k >>>= 8) c[i] = (byte) k;
            System.arraycopy(maske, 0, c, bas, 4);
            for (int i = 0; i < n; i++) c[bas + 4 + i] = (byte) (v[yer + i] ^ maske[i & 3]);
            o.write(c);
        }
    }

    /** Gelen iletilerin içeriği art arda. */
    private static class Giris extends InputStream {
        private final DataInputStream g;
        private long kalan;

        Giris(DataInputStream g) { this.g = g; }

        @Override
        public int read() throws IOException {
            byte[] b = new byte[1];
            return read(b, 0, 1) < 0 ? -1 : b[0] & 0xFF;
        }

        @Override
        public int read(byte[] v, int yer, int n) throws IOException {
            if (n == 0) return 0;
            while (kalan == 0) {
                int tur = g.read(), boy = g.read();        // sunucu maskelemez
                if (boy < 0 || (tur & 15) == 8) return -1; // koptu ya da kapanış
                long l = boy == 126 ? g.readUnsignedShort() : boy == 127 ? g.readLong() : boy;
                if ((tur & 15) < 3) kalan = l;
                else g.readFully(new byte[(int) l]);       // ping / pong: en çok 125 bayt
            }
            int k = g.read(v, yer, (int) Math.min(n, kalan));
            if (k > 0) kalan -= k;
            return k;
        }
    }
}
