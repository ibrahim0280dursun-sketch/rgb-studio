package com.rgbstudio.kumanda;

import android.app.Activity;
import android.graphics.Color;
import android.graphics.Point;
import android.graphics.SurfaceTexture;
import android.media.MediaCodec;
import android.media.MediaFormat;
import android.net.wifi.WifiManager;
import android.os.Build;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.Process;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.Surface;
import android.view.SurfaceHolder;
import android.view.SurfaceView;
import android.view.TextureView;
import android.view.ViewConfiguration;
import android.widget.FrameLayout;
import android.widget.TextView;
import android.widget.Toast;
import java.io.DataInputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.nio.ByteBuffer;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Telefonu bilgisayarın ek ekranı yapar (2.9; studio/telefon.py _ekran_kanali): görüntüyü oynatır, dokunmayı bilgisayara yollar.
 * Gelen: 4 bayt boy, 1 bayt tür (0 H.264 karesi, 1 yazı), veri. Giden: 2 bayt boy ve fare olayları (JSON); boy 0: bir kare alındı.
 * Görüntüyü "oku" iş parçacığı okur, yazılanların hepsi "yaz" iş parçacığından gider.
 */
class EkEkran extends FrameLayout implements SurfaceHolder.Callback, TextureView.SurfaceTextureListener {
    interface Bitti { void bitti(String yazi); }           // yazi "": kullanıcı kapattı

    private static final int EN_BUYUK = 4 << 20;
    private final Activity a;
    private final Bitti bitti;
    private final String ip, anahtar;
    private final int port;
    private final TextView yazi;
    private final HandlerThread yazan = new HandlerThread("ek-ekran-yaz");
    private final Handler yaz, el = new Handler();
    private volatile Socket soket;
    private volatile OutputStream cikis;
    private volatile boolean kapandi;
    private Thread oku;

    EkEkran(Activity a, String ip, int port, String anahtar, Bitti bitti) {
        super(a);
        this.a = a;
        this.ip = ip;
        this.port = port;
        this.anahtar = anahtar;
        this.bitti = bitti;
        yazan.start();
        yaz = new Handler(yazan.getLooper());
        setBackgroundColor(Color.BLACK);
        if (Build.VERSION.SDK_INT < 29) {                  // eski tabletin görüntü donanımı (Unisoc SC9863A) dönük videoyu bozuyor: ekran kartı çizsin
            TextureView g = new TextureView(a);
            g.setSurfaceTextureListener(this);
            addView(g);
        } else {                                           // gecikmesi daha az
            SurfaceView g = new SurfaceView(a);
            g.getHolder().addCallback(this);
            addView(g);
        }
        yazi = new TextView(a);
        yazi.setText("Bilgisayarda ekran açılıyor…");
        yazi.setTextColor(Color.WHITE);
        yazi.setTextSize(18);
        addView(yazi, new LayoutParams(LayoutParams.WRAP_CONTENT, LayoutParams.WRAP_CONTENT, Gravity.CENTER));
        kayma = ViewConfiguration.get(a).getScaledTouchSlop();
        yogunluk = getResources().getDisplayMetrics().density;
    }

    @Override
    public void surfaceCreated(SurfaceHolder h) {
        basla(h.getSurface());
    }

    @Override
    public void onSurfaceTextureAvailable(SurfaceTexture t, int en, int boy) {
        basla(new Surface(t));
    }

    @Override
    public void onSurfaceTextureSizeChanged(SurfaceTexture t, int en, int boy) {
    }

    @Override
    public void onSurfaceTextureUpdated(SurfaceTexture t) {
    }

    @Override
    public boolean onSurfaceTextureDestroyed(SurfaceTexture t) {
        surfaceDestroyed(null);
        return true;
    }

    private void basla(Surface yuzey) {
        if (oku != null || kapandi) return;
        Point p = new Point();
        a.getWindowManager().getDefaultDisplay().getRealSize(p);
        oku = new Thread(() -> {
            String son = "";
            try {
                calis(yuzey, p);
            } catch (Hata e) {
                son = e.getMessage();
            } catch (IOException e) {
                son = cikis == null ? "Bilgisayara ulaşılamıyor" : "Bilgisayarla bağlantı koptu";
            } catch (Exception e) {
                son = "Görüntü bu telefonda oynatılamadı";
            }
            String s = son;
            a.runOnUiThread(() -> kapat(s));
        }, "ek-ekran-oku");
        oku.start();
    }

    @Override
    public void surfaceChanged(SurfaceHolder h, int bicim, int en, int boy) {
    }

    @Override
    public void surfaceDestroyed(SurfaceHolder h) {
        kapat("");
        try {
            if (oku != null) oku.join(1500);               // oynatıcı yok olan yüzeye çizmesin
        } catch (InterruptedException e) {
            // beklemeden sürer
        }
    }

    /** Yalnızca arayüz iş parçacığında; ikinci çağrı bir şey yapmaz. */
    void kapat(String neden) {
        if (kapandi) return;
        kapandi = true;
        el.removeCallbacksAndMessages(null);
        Socket s = soket;
        new Thread(() -> {                                 // soket kapatmak da ağ işi: arayüzde yapılmaz
            try {
                if (s != null) s.close();
            } catch (IOException e) {
                // zaten kapalı
            }
        }).start();
        yazan.quitSafely();
        bitti.bitti(neden);
    }

    private static class Hata extends Exception {
        Hata(String yazi) { super(yazi); }
    }

    private void calis(Surface yuzey, Point p) throws Exception {
        Socket s = soket = new Socket();
        MediaCodec c = null;
        WifiManager.WifiLock wifi = MainActivity.wifiTut(a);
        Process.setThreadPriority(Process.THREAD_PRIORITY_DISPLAY);
        try {
            if (kapandi) return;
            s.connect(new InetSocketAddress(ip, port), 4000);
            s.setSoTimeout(30000);                         // monitörün açılması birkaç saniye sürer
            s.setTcpNoDelay(true);
            OutputStream o = s.getOutputStream();
            DataInputStream g = new DataInputStream(new java.io.BufferedInputStream(s.getInputStream(), 1 << 16));
            o.write(("POST /ekran?en=" + p.x + "&boy=" + p.y + " HTTP/1.1\r\nHost: " + ip + "\r\nX-Anahtar: " + anahtar + "\r\n\r\n").getBytes("UTF-8"));
            StringBuilder bas = new StringBuilder();
            for (int b; bas.indexOf("\r\n\r\n") < 0; bas.append((char) b))
                if ((b = g.read()) < 0 || bas.length() > 8192) throw new IOException();
            if (bas.indexOf(" 200 ") != 8) {               // "HTTP/1.1 200 OK"
                String hata = "";
                try {
                    hata = new JSONObject(MainActivity.metin(g, 4096)).optString("hata");
                } catch (Exception e) {
                    // açıklamasız ret
                }
                throw new Hata(hata.isEmpty() ? "Bilgisayardaki RGB Studio'yu güncelle" : hata);
            }
            cikis = o;
            int t = bas.indexOf("\r\nX-Tuslar: ");         // eski bilgisayar yollamaz: klavye düğmesi çıkmaz
            if (t > 0) {
                JSONObject yazilar = new JSONObject(bas.substring(t + 12, bas.indexOf("\r\n", t + 2)));
                a.runOnUiThread(() -> klavyeKur(yazilar));
            }
            s.setSoTimeout(15000);
            MediaFormat f = MediaFormat.createVideoFormat("video/avc", Math.max(p.x, p.y), Math.min(p.x, p.y));      // gerçek boy akışın içinde
            f.setInteger(MediaFormat.KEY_MAX_INPUT_SIZE, EN_BUYUK);
            f.setInteger(MediaFormat.KEY_PRIORITY, 0);
            if (Build.VERSION.SDK_INT >= 30) f.setInteger(MediaFormat.KEY_LOW_LATENCY, 1);
            c = MediaCodec.createDecoderByType("video/avc");
            c.configure(f, yuzey, null, 0);
            c.start();
            MediaCodec oynat = c;
            boolean[] dur = {false};
            Thread ciz = new Thread(() -> ciz(oynat, dur), "ek-ekran-ciz");
            ciz.start();
            try {
                byte[] kare = new byte[1 << 18];
                while (!kapandi) {
                    int boy = g.readInt(), tur = g.readUnsignedByte();
                    if (boy < 0 || boy > EN_BUYUK) throw new IOException();
                    if (boy > kare.length) kare = new byte[boy];
                    g.readFully(kare, 0, boy);
                    if (tur != 0) {
                        String not = new String(kare, 0, boy, "UTF-8");
                        a.runOnUiThread(() -> Toast.makeText(a, not, Toast.LENGTH_LONG).show());
                        continue;
                    }
                    int i;
                    while ((i = c.dequeueInputBuffer(100000)) < 0) if (kapandi) return;
                    ByteBuffer yer = c.getInputBuffer(i);
                    yer.clear();
                    yer.put(kare, 0, boy);
                    c.queueInputBuffer(i, 0, boy, System.nanoTime() / 1000, 0);
                    yolla(new byte[2]);                    // onay
                }
            } finally {
                dur[0] = true;
                ciz.join(1000);
            }
        } finally {
            wifi.release();
            if (c != null) c.release();
            s.close();
        }
    }

    /** Çözülen kareleri beklemeden ekrana verir; birikmişse yalnızca en yenisini: hepsi sırayla gösterilirse gecikme kalıcı olur. */
    private void ciz(MediaCodec c, boolean[] dur) {
        MediaCodec.BufferInfo b = new MediaCodec.BufferInfo();
        boolean ilk = true;
        Process.setThreadPriority(Process.THREAD_PRIORITY_DISPLAY);
        try {
            while (!dur[0] && !kapandi) {
                int i = c.dequeueOutputBuffer(b, 20000);
                if (i < 0) continue;
                for (int yeni; (yeni = c.dequeueOutputBuffer(b, 0)) >= 0; i = yeni) c.releaseOutputBuffer(i, false);
                c.releaseOutputBuffer(i, true);
                if (ilk) {
                    ilk = false;
                    a.runOnUiThread(() -> yazi.setVisibility(GONE));
                }
            }
        } catch (IllegalStateException e) {
            if (!dur[0]) a.runOnUiThread(() -> kapat("Görüntü bu telefonda oynatılamadı"));
        }
    }

    private void yolla(byte[] ham) {
        if (kapandi) return;
        yaz.post(() -> {
            try {
                if (cikis != null) cikis.write(ham);
            } catch (IOException e) {
                // koptu: okuyan iş parçacığı bildirir
            }
        });
    }

    // ---- klavye (Klavye.java) ----
    private Klavye klavye;

    private void klavyeKur(JSONObject yazilar) {
        if (kapandi) return;
        TextView dugme = new TextView(a);
        klavye = new Klavye(a, yazilar, kodlar -> olay(new JSONArray().put("c").put(kodlar)), () -> dugme.setVisibility(VISIBLE));
        dugme.setText("⌨");
        dugme.setTextSize(22);
        dugme.setGravity(Gravity.CENTER);
        dugme.setContentDescription("Klavyeyi aç");
        klavye.boya(dugme);
        dugme.setAlpha(.7f);
        int boy = (int) (48 * yogunluk);
        addView(dugme, new LayoutParams(boy, boy, Gravity.TOP | Gravity.LEFT));
        addView(klavye, new LayoutParams(0, 0, Gravity.TOP | Gravity.LEFT));
        Klavye.yerlestir(dugme, getWidth(), (getHeight() - boy) / 2f);
        dugme.setOnClickListener(v -> {
            dugme.setVisibility(GONE);
            klavye.ac();
        });
        dugme.setOnTouchListener(Klavye.gezdir(dugme, () -> { }, () -> { }));      // altındakini örtüyorsa kenara çekilir
    }

    /** Klavye açıksa kapatır; açık değilse false. */
    boolean klavyeKapat() {
        if (klavye == null || klavye.getVisibility() != VISIBLE) return false;
        klavye.kapat();
        return true;
    }

    // ---- dokunma: dokun = tıkla, sürükle = sol tuş basılı sürükle, uzun bas = sağ tık, iki parmak = kaydır ----
    private final int kayma;                               // bu kadar oynamadan sürükleme sayılmaz
    private final float yogunluk;
    private float ilkX, ilkY, sonX, sonY, kayanY, tikX, tikY, artan;
    private long tikAni;
    private boolean basili, kaydiriyor, bittiDokunma;

    private void olay(Object... olaylar) {
        try {
            JSONArray l = new JSONArray();
            for (Object o : olaylar) l.put(o);
            byte[] j = l.toString().getBytes("UTF-8"), h = new byte[j.length + 2];
            h[0] = (byte) (j.length >> 8);
            h[1] = (byte) j.length;
            System.arraycopy(j, 0, h, 2, j.length);
            yolla(h);
        } catch (java.io.UnsupportedEncodingException e) {
            // UTF-8 her zaman var
        }
    }

    private JSONArray nokta(float x, float y) {
        return new JSONArray().put("p").put((int) (Math.max(0, Math.min(1, x / getWidth())) * 65535)).put((int) (Math.max(0, Math.min(1, y / getHeight())) * 65535));
    }

    private static JSONArray dugme(String ad, boolean bas) {
        return new JSONArray().put("b").put("mouse:" + ad).put(bas);
    }

    private final Runnable uzunBas = () -> {
        bittiDokunma = true;
        performHapticFeedback(android.view.HapticFeedbackConstants.LONG_PRESS);
        olay(nokta(ilkX, ilkY), dugme("right", true), dugme("right", false));
    };

    /** Parmak kıpırdamadan beklerken de basılı tuş bırakılmasın: bilgisayar 3 sn ses gelmezse bırakır (fare.py BIRAK_SN). */
    private final Runnable canli = new Runnable() {
        @Override
        public void run() {
            olay(nokta(sonX, sonY));
            el.postDelayed(this, 1000);
        }
    };

    @Override
    public boolean onTouchEvent(MotionEvent e) {
        if (kapandi || getWidth() == 0) return true;
        float x = e.getX(), y = e.getY();
        switch (e.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                ilkX = sonX = x;
                ilkY = sonY = y;
                basili = kaydiriyor = bittiDokunma = false;
                el.postDelayed(uzunBas, ViewConfiguration.getLongPressTimeout());
                break;
            case MotionEvent.ACTION_POINTER_DOWN:
                if (basili || bittiDokunma || e.getPointerCount() != 2) break;
                el.removeCallbacks(uzunBas);
                kaydiriyor = true;
                artan = 0;
                kayanY = (e.getY(0) + e.getY(1)) / 2;
                olay(nokta(ilkX, ilkY));                   // tekerlek imlecin altındaki pencereye gider
                break;
            case MotionEvent.ACTION_MOVE:
                sonX = x;
                sonY = y;
                if (kaydiriyor) {
                    if (e.getPointerCount() < 2) break;
                    float yeni = (e.getY(0) + e.getY(1)) / 2;
                    artan += (yeni - kayanY) / yogunluk * 3;       // 40 dp = tekerleğin bir dişi (120)
                    kayanY = yeni;
                    int t = (int) artan;
                    artan -= t;
                    if (t != 0) olay(new JSONArray().put("t").put(t));
                } else if (basili) {
                    olay(nokta(x, y));
                } else if (!bittiDokunma && Math.hypot(x - ilkX, y - ilkY) > kayma) {
                    el.removeCallbacks(uzunBas);
                    basili = true;
                    olay(nokta(ilkX, ilkY), dugme("left", true), nokta(x, y));
                    el.postDelayed(canli, 1000);
                }
                break;
            case MotionEvent.ACTION_UP:
                el.removeCallbacks(uzunBas);
                if (basili) birak();
                else if (!kaydiriyor && !bittiDokunma) {
                    // çift tıklama: ikinci dokunuş birkaç piksel kaysa da aynı noktaya sayılsın
                    boolean ikinci = e.getEventTime() - tikAni < ViewConfiguration.getDoubleTapTimeout() + 100 && Math.hypot(x - tikX, y - tikY) < 40 * yogunluk;
                    tikX = ikinci ? tikX : x;
                    tikY = ikinci ? tikY : y;
                    tikAni = e.getEventTime();
                    olay(nokta(tikX, tikY), dugme("left", true), dugme("left", false));
                }
                break;
            case MotionEvent.ACTION_CANCEL:
                el.removeCallbacks(uzunBas);
                if (basili) birak();
                break;
        }
        return true;
    }

    private void birak() {
        basili = false;
        el.removeCallbacks(canli);
        olay(nokta(sonX, sonY), dugme("left", false));
    }
}
