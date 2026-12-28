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
import java.nio.ByteBuffer;
import java.util.Arrays;
import java.util.Collections;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * Telefonun kamerasını bilgisayara yollar (2.8; studio/telefon.py _kamera_kanali). Kare: 4 bayt boy, 1 bayt dönüş, JPEG; bilgisayar her
 * kareyi 1 baytla onaylar. Evde onay gelmeden yenisi yollanmaz; ev dışında yanıt geç geldiği için en çok YOLDA kare onay bekler.
 * Bağlantı, kamera ve JPEG'e çevirme "el"de; kareler "yollayan"dan gider: biri yoldayken sonraki hazırlanır.
 */
class Kamera {
    interface Bitti { void bitti(String yazi); }      // yazi "": kullanıcı durdurdu

    /** Yollanan bayt dizisini kopyalamadan kurar: 5 baytlık başlığın yeri, JPEG. */
    private static class Paket extends ByteArrayOutputStream {
        Paket() { super(1 << 18); }

        @Override
        public synchronized void reset() {
            count = 5;
        }

        void baslik(int donus) {
            ByteBuffer.wrap(buf).putInt(count - 5).put((byte) donus);
        }
    }

    private static final int YOLDA = 4;
    private final Context c;
    private final Baglanti ag;
    private final Bitti bitti;
    private final HandlerThread is = new HandlerThread("kamera");
    private final Handler el;
    private final OrientationEventListener yon;
    private volatile int aci;                          // telefonun doğal duruşundan dönüşü: 0, 90, 180, 270
    private final CountDownLatch yonBelli = new CountDownLatch(1);
    private volatile boolean kapandi;
    private final ArrayBlockingQueue<Paket> sirada = new ArrayBlockingQueue<>(1);      // yollanmayı bekleyen kare
    private final Paket[] paketler = {new Paket(), new Paket()};      // biri yoldayken öteki dolar: sıra ancak yoldaki bitince boşalır, ikisi çakışmaz
    private int hangi;
    private Thread yollayan;
    private WifiManager.WifiLock wifi;
    private CameraDevice kamera;
    private ImageReader okur;
    private int sensor;
    private boolean on;
    private byte[] nv21;

    Kamera(Context c, String adres, String anahtar, Bitti bitti) {
        this.c = c;
        ag = new Baglanti(adres, anahtar);
        this.bitti = bitti;
        is.start();
        el = new Handler(is.getLooper());
        yon = new OrientationEventListener(c) {
            @Override
            public void onOrientationChanged(int d) {
                if (d == ORIENTATION_UNKNOWN) return;      // masada yatıyor
                aci = (d + 45) / 90 * 90 % 360;
                yonBelli.countDown();
            }
        };
    }

    void basla(boolean on) {
        this.on = on;
        if (yon.canDetectOrientation()) yon.enable();
        el.post(() -> {
            try {
                baglan();
                wifi = MainActivity.wifiTut(c);
                yollayan = new Thread(this::yolla, "kamera-yolla");
                yollayan.start();
                ac();
            } catch (Exception e) {
                kapat(e instanceof Baglanti.Hata ? e.getMessage() : "Kamera açılamadı");
            }
        });
    }

    /** Her iş parçacığından çağrılabilir; süren ağ beklemesini de keser. */
    void dur() {
        kapandi = true;
        yon.disable();
        new Thread(() -> {                             // soket kapatmak da ağ işi: arayüzde yapılmaz
            ag.kapat();
            el.post(() -> kapat(""));
        }).start();
    }

    private void baglan() throws Baglanti.Hata {
        try {
            ag.ac("/kamera", 10000);
        } catch (IOException e) {
            throw new Baglanti.Hata("Bilgisayara ulaşılamıyor");
        }
    }

    @SuppressLint("MissingPermission")                 // izni MainActivity sorar
    private void ac() throws Exception {
        // ilk yön bilgisi çoğunlukla 0,2 saniyede gelir; gelmezse yatay sayılır (görüntü bulanık kalmasın)
        boolean yonVar = yon.canDetectOrientation() && yonBelli.await(500, TimeUnit.MILLISECONDS);
        if (kapandi) return;                           // bu arada durduruldu: dur() kapatır
        CameraManager m = (CameraManager) c.getSystemService(Context.CAMERA_SERVICE);
        String secilen = null;
        for (String id : m.getCameraIdList()) {
            Integer yuz = m.getCameraCharacteristics(id).get(CameraCharacteristics.LENS_FACING);
            if (yuz != null && yuz == (on ? CameraCharacteristics.LENS_FACING_FRONT : CameraCharacteristics.LENS_FACING_BACK)) {
                secilen = id;                          // ilki ana kameradır
                break;
            }
        }
        if (secilen == null) throw new Baglanti.Hata("Bu telefonda o kamera yok");
        CameraCharacteristics o = m.getCameraCharacteristics(secilen);
        sensor = o.get(CameraCharacteristics.SENSOR_ORIENTATION);
        Size boy = boyut(o.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP), yonVar && donus() % 2 == 1);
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

    /** Karenin saat yönünde kaç çeyrek döndürüleceği; tekse telefon dik tutuluyor. */
    private int donus() {
        return (sensor + (on ? 360 - aci : aci)) % 360 / 90;
    }

    /** 1280 x 720; yoksa ona sığan en büyüğü. dik: varsa 960 x 540, bilgisayar dik görüntüyü zaten 405 x 720'ye indirir.
     *  Yalnızca yayın başlarken seçilir: sonradan dönen telefonda kamera yeniden açılmaz. */
    private static Size boyut(StreamConfigurationMap harita, boolean dik) throws Baglanti.Hata {
        Size[] boylar = harita.getOutputSizes(ImageFormat.YUV_420_888);
        Size en = null, kucuk = new Size(960, 540);
        if (dik && Arrays.asList(boylar).contains(kucuk)) return kucuk;
        for (Size s : boylar) {
            if (s.getWidth() == 1280 && s.getHeight() == 720) return s;
            if (s.getWidth() <= 1280 && s.getHeight() <= 960 && (en == null || s.getWidth() * s.getHeight() > en.getWidth() * en.getHeight())) en = s;
        }
        if (en == null) throw new Baglanti.Hata("Kameranın görüntü boyu desteklenmiyor");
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
            if (g == null || !sirada.isEmpty()) return;      // önceki kare daha yola çıkmadı: bu boşuna sıkıştırılmasın
            int w = g.getWidth(), h = g.getHeight();
            if (nv21 == null) nv21 = new byte[w * h * 3 / 2];
            Image.Plane[] p = g.getPlanes();
            Nv21.cevir(p[0].getBuffer(), p[0].getRowStride(), p[1].getBuffer(), p[2].getBuffer(), p[1].getRowStride(), p[1].getPixelStride(), w, h, nv21);
            Paket k = paketler[hangi];
            k.reset();
            new YuvImage(nv21, ImageFormat.NV21, w, h, null).compressToJpeg(new Rect(0, 0, w, h), ag.uzak ? 60 : 80, k);
            k.baslik(donus());
            sirada.offer(k);
            hangi ^= 1;
        } catch (RuntimeException e) {
            kapat("Kamera durdu");
        }
    }

    private void yolla() {
        String son = "Bilgisayar yayını durdurdu";
        try {
            int onaysiz = 0;
            do {
                sirada.take().writeTo(ag.cikis);       // tek yazış
                onaysiz++;
            } while (onaysiz < (ag.uzak ? YOLDA : 1) || onaysiz-- > 0 && ag.giris.read() >= 0);
        } catch (IOException e) {
            son = "Bilgisayarla bağlantı koptu";
        } catch (InterruptedException e) {
            return;                                    // kapat() durdurdu
        }
        String s = son;
        el.post(() -> kapat(s));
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
        ag.kapat();
        is.quitSafely();
        bitti.bitti(yazi);
    }
    private boolean bittiMi;
}
