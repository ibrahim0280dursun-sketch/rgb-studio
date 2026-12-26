package com.rgbstudio.kumanda;

import android.annotation.SuppressLint;
import android.content.Context;
import android.graphics.ImageFormat;
import android.graphics.Rect;
import android.graphics.YuvImage;
import android.hardware.camera2.CameraCaptureSession;
import android.hardware.camera2.CameraCharacteristics;
import android.hardware.camera2.CameraDevice;
import android.hardware.camera2.CameraManager;
import android.hardware.camera2.CaptureRequest;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.media.Image;
import android.media.ImageReader;
import android.net.wifi.WifiManager;
import android.os.Handler;
import android.os.HandlerThread;
import android.util.Range;
import android.util.Size;
import android.view.OrientationEventListener;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.nio.ByteBuffer;
import java.util.Collections;
import java.util.concurrent.ArrayBlockingQueue;
import org.json.JSONObject;

/**
 * Telefonun kamerasını bilgisayara yollar (2.8; studio/telefon.py _kamera_kanali). Kare: 4 bayt boy, 1 bayt dönüş, JPEG; bilgisayar her
 * kareyi 1 baytla onaylar, onay gelmeden yenisi yollanmaz. Bağlantı, kamera ve JPEG'e çevirme "el"de; kareler "yollayan"dan gider:
 * biri yoldayken sonraki hazırlanır.
 */
class Kamera {
    interface Bitti { void bitti(String yazi); }      // yazi "": kullanıcı durdurdu

    private final Context c;
    private final Bitti bitti;
    private final HandlerThread is = new HandlerThread("kamera");
    private final Handler el;
    private final OrientationEventListener yon;
    private final ByteArrayOutputStream jpeg = new ByteArrayOutputStream(1 << 18);
    private volatile Socket soket;
    private volatile int aci;                          // telefonun doğal duruşundan dönüşü: 0, 90, 180, 270
    private volatile boolean kapandi;
    private final ArrayBlockingQueue<byte[]> sirada = new ArrayBlockingQueue<>(1);      // yollanmayı bekleyen en yeni kare
    private Thread yollayan;
    private WifiManager.WifiLock wifi;
    private OutputStream cikis;
    private InputStream giris;
    private CameraDevice kamera;
    private ImageReader okur;
    private int sensor;
    private boolean on;
    private byte[] nv21, u, v;

    Kamera(Context c, Bitti bitti) {
        this.c = c;
        this.bitti = bitti;
        is.start();
        el = new Handler(is.getLooper());
        yon = new OrientationEventListener(c) {
            @Override
            public void onOrientationChanged(int d) {
                if (d != ORIENTATION_UNKNOWN) aci = (d + 45) / 90 * 90 % 360;
            }
        };
    }

    void basla(String ip, int port, String anahtar, boolean on) {
        this.on = on;
        if (yon.canDetectOrientation()) yon.enable();
        el.post(() -> {
            try {
                baglan(ip, port, anahtar);
                wifi = MainActivity.wifiTut(c);
                yollayan = new Thread(this::yolla, "kamera-yolla");
                yollayan.start();
                ac();
            } catch (Exception e) {
                kapat(e instanceof Hata ? e.getMessage() : "Kamera açılamadı");
            }
        });
    }

    /** Her iş parçacığından çağrılabilir; süren ağ beklemesini de keser. */
    void dur() {
        kapandi = true;
        yon.disable();
        Socket s = soket;
        new Thread(() -> {                             // soket kapatmak da ağ işi: arayüzde yapılmaz
            try {
                if (s != null) s.close();
            } catch (IOException e) {
                // zaten kapalı
            }
            el.post(() -> kapat(""));
        }).start();
    }

    private static class Hata extends Exception {
        Hata(String yazi) { super(yazi); }
    }

    private void baglan(String ip, int port, String anahtar) throws Exception {
        Socket s = soket = new Socket();
        try {
            s.connect(new InetSocketAddress(ip, port), 4000);
            s.setSoTimeout(10000);
            s.setTcpNoDelay(true);
            cikis = s.getOutputStream();
            giris = s.getInputStream();
            cikis.write(("POST /kamera HTTP/1.1\r\nHost: " + ip + "\r\nX-Anahtar: " + anahtar + "\r\n\r\n").getBytes("UTF-8"));
            StringBuilder bas = new StringBuilder();
            for (int b; bas.indexOf("\r\n\r\n") < 0; bas.append((char) b))
                if ((b = giris.read()) < 0 || bas.length() > 8192) throw new IOException();
            if (bas.indexOf(" 200 ") != 8) {           // "HTTP/1.1 200 OK"
                String hata = "";
                try {
                    hata = new JSONObject(MainActivity.metin(giris, 4096)).optString("hata");
                } catch (Exception e) {
                    // açıklamasız ret
                }
                throw new Hata(hata.isEmpty() ? "Bilgisayardaki RGB Studio'yu güncelle" : hata);
            }
        } catch (IOException e) {
            throw new Hata("Bilgisayara ulaşılamıyor");
        }
    }

    @SuppressLint("MissingPermission")                 // izni MainActivity sorar
    private void ac() throws Exception {
        CameraManager m = (CameraManager) c.getSystemService(Context.CAMERA_SERVICE);
        String secilen = null;
        for (String id : m.getCameraIdList()) {
            Integer yuz = m.getCameraCharacteristics(id).get(CameraCharacteristics.LENS_FACING);
            if (yuz != null && yuz == (on ? CameraCharacteristics.LENS_FACING_FRONT : CameraCharacteristics.LENS_FACING_BACK)) {
                secilen = id;                          // ilki ana kameradır
                break;
            }
        }
        if (secilen == null) throw new Hata("Bu telefonda o kamera yok");
        CameraCharacteristics o = m.getCameraCharacteristics(secilen);
        sensor = o.get(CameraCharacteristics.SENSOR_ORIENTATION);
        Size boy = boyut(o.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP));
        okur = ImageReader.newInstance(boy.getWidth(), boy.getHeight(), ImageFormat.YUV_420_888, 2);
        okur.setOnImageAvailableListener(this::kare, el);
        m.openCamera(secilen, new CameraDevice.StateCallback() {
            @Override
            public void onOpened(CameraDevice d) {
                if (kapandi) { d.close(); return; }
                kamera = d;
                try {
                    oturum(d, o);
                } catch (Exception e) {
                    kapat("Kamera açılamadı");
                }
            }

            @Override
            public void onDisconnected(CameraDevice d) {
                d.close();
                kapat("Kamerayı başka bir uygulama aldı");
            }

            @Override
            public void onError(CameraDevice d, int kod) {
                d.close();
                kapat("Kamera açılamadı, başka bir uygulama kullanıyor olabilir");
            }
        }, el);
    }

    /** 1280 x 720; yoksa ona sığan en büyüğü. */
    private static Size boyut(StreamConfigurationMap harita) throws Hata {
        Size en = null;
        for (Size s : harita.getOutputSizes(ImageFormat.YUV_420_888)) {
            if (s.getWidth() == 1280 && s.getHeight() == 720) return s;
            if (s.getWidth() <= 1280 && s.getHeight() <= 960 && (en == null || s.getWidth() * s.getHeight() > en.getWidth() * en.getHeight())) en = s;
        }
        if (en == null) throw new Hata("Kameranın görüntü boyu desteklenmiyor");
        return en;
    }

    private void oturum(CameraDevice d, CameraCharacteristics o) throws Exception {
        CaptureRequest.Builder i = d.createCaptureRequest(CameraDevice.TEMPLATE_RECORD);
        i.addTarget(okur.getSurface());
        int[] odak = o.get(CameraCharacteristics.CONTROL_AF_AVAILABLE_MODES);
        if (odak != null) for (int k : odak)
            if (k == CaptureRequest.CONTROL_AF_MODE_CONTINUOUS_VIDEO) i.set(CaptureRequest.CONTROL_AF_MODE, k);
        Range<Integer> hiz = null;                     // en çok 30 kare; karanlıkta 15'e inebilen yeğlenir (daha aydınlık)
        Range<Integer>[] hizlar = o.get(CameraCharacteristics.CONTROL_AE_AVAILABLE_TARGET_FPS_RANGES);
        if (hizlar != null) for (Range<Integer> h : hizlar)
            if (h.getUpper() == 30 && h.getLower() >= 15 && (hiz == null || h.getLower() < hiz.getLower())) hiz = h;
        if (hiz != null) i.set(CaptureRequest.CONTROL_AE_TARGET_FPS_RANGE, hiz);
        d.createCaptureSession(Collections.singletonList(okur.getSurface()), new CameraCaptureSession.StateCallback() {
            @Override
            public void onConfigured(CameraCaptureSession s) {
                try {
                    if (!kapandi) s.setRepeatingRequest(i.build(), null, el);
                } catch (Exception e) {
                    kapat("Kamera açılamadı");
                }
            }

            @Override
            public void onConfigureFailed(CameraCaptureSession s) {
                kapat("Kamera açılamadı");
            }
        }, el);
    }

    private void kare(ImageReader r) {
        if (kapandi) return;
        try (Image g = r.acquireLatestImage()) {       // yollanırken biriken eski kareler atlanır
            if (g == null) return;
            int w = g.getWidth(), h = g.getHeight();
            jpeg.reset();
            jpeg.write(new byte[5], 0, 5);             // başlığın yeri
            new YuvImage(cevir(g, w, h), ImageFormat.NV21, w, h, null).compressToJpeg(new Rect(0, 0, w, h), 80, jpeg);
            byte[] paket = jpeg.toByteArray();
            ByteBuffer.wrap(paket).putInt(paket.length - 5).put((byte) ((sensor + (on ? 360 - aci : aci)) % 360 / 90));
            sirada.poll();                             // gidemeden eskiyen kare atılır
            sirada.offer(paket);
        } catch (RuntimeException e) {
            kapat("Kamera durdu");
        }
    }

    private void yolla() {
        String son = "Bilgisayar yayını durdurdu";
        try {
            do cikis.write(sirada.take());
            while (giris.read() >= 0);
        } catch (IOException e) {
            son = "Bilgisayarla bağlantı koptu";
        } catch (InterruptedException e) {
            return;                                    // kapat() durdurdu
        }
        String s = son;
        el.post(() -> kapat(s));
    }

    /** YUV_420_888 -> NV21; satır ve örnek aralığı telefondan telefona değişir. */
    private byte[] cevir(Image g, int w, int h) {
        if (nv21 == null) nv21 = new byte[w * h * 3 / 2];
        Image.Plane[] p = g.getPlanes();
        ByteBuffer y = p[0].getBuffer();
        for (int i = 0; i < h; i++) {
            y.position(i * p[0].getRowStride());
            y.get(nv21, i * w, w);
        }
        int adim = p[1].getPixelStride(), satir = p[1].getRowStride(), n = (w / 2 - 1) * adim + 1;
        if (u == null) { u = new byte[n]; v = new byte[n]; }
        ByteBuffer ub = p[1].getBuffer(), vb = p[2].getBuffer();
        for (int i = 0, o = w * h; i < h / 2; i++) {
            ub.position(i * satir);
            ub.get(u, 0, n);
            vb.position(i * satir);
            vb.get(v, 0, n);
            for (int x = 0; x < n; x += adim) {
                nv21[o++] = v[x];
                nv21[o++] = u[x];
            }
        }
        return nv21;
    }

    /** Yalnızca el iş parçacığında; ikinci çağrı bir şey yapmaz. */
    private void kapat(String yazi) {
        if (!is.isAlive() || bittiMi) return;
        bittiMi = true;
        kapandi = true;
        yon.disable();
        if (yollayan != null) yollayan.interrupt();
        if (wifi != null) wifi.release();
        if (kamera != null) kamera.close();
        if (okur != null) okur.close();
        try {
            if (soket != null) soket.close();
        } catch (IOException e) {
            // zaten kapalı
        }
        is.quitSafely();
        bitti.bitti(yazi);
    }
    private boolean bittiMi;
}
