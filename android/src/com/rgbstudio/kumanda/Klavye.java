package com.rgbstudio.kumanda;

import android.app.Activity;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.drawable.GradientDrawable;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.HapticFeedbackConstants;
import android.view.MotionEvent;
import android.view.View;
import android.view.ViewConfiguration;
import android.view.ViewGroup;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * Ek ekrandaki bilgisayar klavyesi (2.11): altta tam genişlikte durur, çubuğundan sürüklenince süzülür, sağ üst köşesinden boyu değişir.
 * Tuş, Windows'a tarama koduyla gider (fare.py "c"); yazısını bilgisayar yollar (tuslar.klavye_yazilari: yalın, Shift, AltGr).
 * Shift, Ctrl, Alt, AltGr, Fn: bir dokunuş sonraki tuş için, ikincisi kilitler (altı çizili), üçüncüsü kapatır. Fn: sayılar F1–F12 olur.
 */
class Klavye extends LinearLayout {
    interface Yolla { void yolla(String kodlar); }

    private static final int EN_AZ_BOY = 130;               // dp
    private static final String SHIFT = "sc:2A", ALTGR = "sc:1D+sc:E038", FN = "fn", WIN = "sc:E05B";      // Windows AltGr'yi Ctrl + sağ Alt sayar
    /** Her satır 15 birim: kod, genişlik, yazı (yoksa bilgisayardan gelen). */
    private static final Object[][] SATIRLAR = {
        {"sc:01", 1f, "Esc", "sc:29", 1f, null, "sc:02", 1f, null, "sc:03", 1f, null, "sc:04", 1f, null, "sc:05", 1f, null, "sc:06", 1f, null,
            "sc:07", 1f, null, "sc:08", 1f, null, "sc:09", 1f, null, "sc:0A", 1f, null, "sc:0B", 1f, null, "sc:0C", 1f, null, "sc:0D", 1f, null, "sc:0E", 1f, "⌫"},
        {"sc:0F", 1.5f, "Tab", "sc:10", 1f, null, "sc:11", 1f, null, "sc:12", 1f, null, "sc:13", 1f, null, "sc:14", 1f, null, "sc:15", 1f, null,
            "sc:16", 1f, null, "sc:17", 1f, null, "sc:18", 1f, null, "sc:19", 1f, null, "sc:1A", 1f, null, "sc:1B", 1f, null, "sc:E053", 1.5f, "Del"},
        {FN, 1f, "Fn", "sc:1E", 1f, null, "sc:1F", 1f, null, "sc:20", 1f, null, "sc:21", 1f, null, "sc:22", 1f, null, "sc:23", 1f, null,
            "sc:24", 1f, null, "sc:25", 1f, null, "sc:26", 1f, null, "sc:27", 1f, null, "sc:28", 1f, null, "sc:2B", 1f, null, "sc:1C", 2f, "Enter"},
        {SHIFT, 2f, "Shift", "sc:56", 1f, null, "sc:2C", 1f, null, "sc:2D", 1f, null, "sc:2E", 1f, null, "sc:2F", 1f, null, "sc:30", 1f, null,
            "sc:31", 1f, null, "sc:32", 1f, null, "sc:33", 1f, null, "sc:34", 1f, null, "sc:35", 1f, null, "sc:E048", 1f, "↑", SHIFT, 1f, "⇧"},
        {"sc:1D", 1.5f, "Ctrl", WIN, 1f, "Win", "sc:38", 1.5f, "Alt", "sc:39", 6.5f, "Boşluk", ALTGR, 1.5f, "AltGr",
            "sc:E04B", 1f, "←", "sc:E050", 1f, "↓", "sc:E04D", 1f, "→"},
    };

    private final Map<String, Integer> ekler = new LinkedHashMap<>();      // 0 kapalı, 1 sonraki tuş için, 2 kilitli
    private final JSONObject yazilar;
    private final Yolla yolla;
    private final Runnable kapandi;
    private final SharedPreferences kayit;
    private final float yogunluk;
    private final int zemin, yazi, vurgu;
    private boolean yapisik = true;
    private float x = -1, y;                               // süzülürkenki yer ve genişlik (piksel); -1: henüz süzülmedi
    private int en, boy;
    private View basili;                                   // basılı tutulunca tekrarlayan tuş
    private Runnable tekrar;

    Klavye(Activity a, JSONObject yazilar, Yolla yolla, Runnable kapandi) {
        super(a);
        this.yazilar = yazilar;
        this.yolla = yolla;
        this.kapandi = kapandi;
        kayit = a.getSharedPreferences("kumanda", Activity.MODE_PRIVATE);
        yogunluk = getResources().getDisplayMetrics().density;
        zemin = renk(kayit, "--zemin", 0xFF0D0817);
        yazi = renk(kayit, "--yazi", Color.WHITE);
        vurgu = renk(kayit, "--vurgu", 0xFFA855F7);
        for (String k : new String[]{"sc:1D", SHIFT, "sc:38", ALTGR, FN}) ekler.put(k, 0);
        setOrientation(VERTICAL);
        setVisibility(GONE);
        setClickable(true);                                // tuş aralarına dokunuş arkadaki pencereye geçmesin
        setBackground(zeminCiz(zemin & 0xFFFFFF | 0xE6000000));
        int p = dp(3);
        setPadding(p, p, p, p);
        addView(cubuk(a), new LayoutParams(LayoutParams.MATCH_PARENT, dp(36)));
        for (Object[] satir : SATIRLAR) {
            LinearLayout s = new LinearLayout(a);
            for (int i = 0; i < satir.length; i += 3) {
                LayoutParams l = new LayoutParams(0, LayoutParams.MATCH_PARENT, (Float) satir[i + 1]);
                l.setMargins(dp(1), dp(1), dp(1), dp(1));
                s.addView(tus(a, (String) satir[i], (String) satir[i + 2]), l);
            }
            addView(s, new LayoutParams(LayoutParams.MATCH_PARENT, 0, 1));
        }
        yaz();
    }

    // ---- görünüş ----
    private int dp(float v) {
        return Math.round(v * yogunluk);
    }

    /** Bilgisayardaki temanın rengi (MainActivity.renkle ile aynı kayıt). */
    private static int renk(SharedPreferences kayit, String ad, int yoksa) {
        try {
            return Color.parseColor(new JSONObject(kayit.getString("tema", "")).getString(ad).substring(0, 7));
        } catch (Exception e) {
            return yoksa;
        }
    }

    private GradientDrawable zeminCiz(int renk) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(renk);
        d.setCornerRadius(dp(6));
        return d;
    }

    /** Klavyenin renkleri: ek ekrandaki ⌨ ve ✕ düğmeleri (klavye kurulmadan da boyanır). */
    static void boya(TextView t) {
        SharedPreferences kayit = t.getContext().getSharedPreferences("kumanda", Activity.MODE_PRIVATE);
        GradientDrawable d = new GradientDrawable();
        d.setColor(renk(kayit, "--zemin", 0xFF0D0817));
        d.setCornerRadius(6 * t.getResources().getDisplayMetrics().density);
        t.setTextColor(renk(kayit, "--yazi", Color.WHITE));
        t.setBackground(d);
    }

    private void yaz() {
        int sira = ekler.get(ALTGR) > 0 ? 2 : ekler.get(SHIFT) > 0 ? 1 : 0;
        for (int i = 1; i < getChildCount(); i++) {
            ViewGroup s = (ViewGroup) getChildAt(i);
            for (int j = 0; j < s.getChildCount(); j++) {
                TextView t = (TextView) s.getChildAt(j);
                String kod = (String) t.getTag();
                Integer durum = ekler.get(kod);
                if (durum != null) {
                    t.setTextColor(durum == 0 ? yazi : Color.luminance(vurgu) > .4f ? Color.BLACK : Color.WHITE);
                    ((GradientDrawable) t.getBackground()).setColor(durum == 0 ? tusRengi() : vurgu);
                    t.setPaintFlags(durum == 2 ? t.getPaintFlags() | Paint.UNDERLINE_TEXT_FLAG : t.getPaintFlags() & ~Paint.UNDERLINE_TEXT_FLAG);
                    t.setContentDescription((kod.equals(SHIFT) ? "Shift" : t.getText()) + (durum == 0 ? "" : durum == 1 ? ", açık" : ", kilitli"));
                } else if (yazilar.has(kod)) {
                    String f = fTusu(kod);
                    JSONArray l = yazilar.optJSONArray(kod);
                    t.setText(!f.equals(kod) ? "F" + (Integer.parseInt(kod.substring(3), 16) - 1) : l == null ? "" : l.optString(sira));
                }
            }
        }
    }

    private int tusRengi() {
        return yazi & 0xFFFFFF | 0x26000000;
    }

    // ---- tuşlar ----
    private TextView tus(Activity a, String kod, String ad) {
        TextView t = new TextView(a);
        t.setTag(kod);
        t.setText(ad);
        t.setTextColor(yazi);
        t.setGravity(Gravity.CENTER);
        t.setMaxLines(1);
        t.setAutoSizeTextTypeUniformWithConfiguration(7, 20, 1, TypedValue.COMPLEX_UNIT_SP);
        t.setBackground(zeminCiz(tusRengi()));
        if (kod.equals("sc:0E")) t.setContentDescription("Geri sil");
        t.setOnClickListener(v -> bas(kod));               // yalnızca ekran okuyucu: parmak aşağıda işlenir
        t.setOnTouchListener((v, e) -> {
            int ne = e.getActionMasked();
            if (ne == MotionEvent.ACTION_DOWN) {
                v.setAlpha(.5f);
                v.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP);
                String kodlar = bas(kod);
                if (kodlar != null && !kod.equals(WIN)) tekrarla(v, kodlar);
            } else if (ne == MotionEvent.ACTION_UP || ne == MotionEvent.ACTION_CANCEL) {
                v.setAlpha(1);
                if (basili == v) dur();
            }
            return true;
        });
        return t;
    }

    /** Tuşu yollar, yollananı döndürür; Shift gibi ek tuşlarda yalnızca durum değişir (null). */
    private String bas(String kod) {
        if (ekler.containsKey(kod)) {
            ekler.put(kod, (ekler.get(kod) + 1) % 3);
            yaz();
            return null;
        }
        StringBuilder b = new StringBuilder();
        for (Map.Entry<String, Integer> e : ekler.entrySet())
            if (e.getValue() > 0 && !e.getKey().equals(FN)) b.append(e.getKey()).append('+');
        String kodlar = b.append(fTusu(kod)).toString();
        yolla.yolla(kodlar);
        if (ekler.containsValue(1)) {
            ekler.replaceAll((k, v) -> v == 1 ? 0 : v);
            yaz();
        }
        return kodlar;
    }

    /** Fn açıkken sayı sırası (02–0D) F1–F12'nin kodu olur. */
    private String fTusu(String kod) {
        if (ekler.get(FN) == 0 || kod.length() != 5) return kod;
        int n = Integer.parseInt(kod.substring(3), 16);
        return n < 2 || n > 0x0D ? kod : String.format(Locale.ROOT, "sc:%02X", n + (n <= 0x0B ? 0x39 : 0x4B));
    }

    private void tekrarla(View v, String kodlar) {
        dur();
        basili = v;
        tekrar = new Runnable() {
            @Override
            public void run() {
                yolla.yolla(kodlar);
                postDelayed(this, 60);
            }
        };
        postDelayed(tekrar, 450);
    }

    private void dur() {
        removeCallbacks(tekrar);
        basili = null;
    }

    @Override
    protected void onDetachedFromWindow() {
        dur();
        super.onDetachedFromWindow();
    }

    // ---- yer ve boy ----
    void ac() {
        View u = (View) getParent();
        en = u.getWidth() * 6 / 10;
        boy = u.getHeight() / 2;
        String[] k = kayit.getString("klavye", "").split(",");
        if (k.length == 5) {                               // "yapışık mı,x,y,en,boy"
            yapisik = k[0].equals("1");
            x = Float.parseFloat(k[1]);
            y = Float.parseFloat(k[2]);
            en = Integer.parseInt(k[3]);
            boy = Integer.parseInt(k[4]);
        }
        setVisibility(VISIBLE);
        diz();
    }

    void kapat() {
        dur();
        setVisibility(GONE);
        kapandi.run();
    }

    /** Durumu ekrana uygular; klavye her zaman ekranın içinde kalır. */
    private void diz() {
        View u = (View) getParent();
        en = Math.max(Math.min(dp(280), u.getWidth()), Math.min(en, u.getWidth()));
        boy = Math.max(Math.min(dp(EN_AZ_BOY), u.getHeight()), Math.min(boy, u.getHeight()));
        ViewGroup.LayoutParams l = getLayoutParams();
        l.width = yapisik ? u.getWidth() : en;
        l.height = boy;
        setLayoutParams(l);
        if (yapisik) yerlestir(this, 0, u.getHeight());
        else yerlestir(this, x, y);
    }

    private void kaydet() {
        if (!yapisik) {
            x = getX();
            y = getY();
        }
        kayit.edit().putString("klavye", (yapisik ? 1 : 0) + "," + x + "," + y + "," + en + "," + boy).apply();
    }

    private void ayir() {
        if (!yapisik) return;
        yapisik = false;
        View u = (View) getParent();
        x = (u.getWidth() - en) / 2f;
        y = getY();
        diz();
    }

    static void yerlestir(View v, float x, float y) {
        View u = (View) v.getParent();
        v.setX(Math.max(0, Math.min(u.getWidth() - v.getLayoutParams().width, x)));
        v.setY(Math.max(0, Math.min(u.getHeight() - v.getLayoutParams().height, y)));
    }

    /** `hedef`i parmakla gezdirir (basla: ilk kıpırdamada, bitti: bırakınca); kıpırdamadan bırakılırsa tıklama sayılır. */
    static OnTouchListener gezdir(View hedef, Runnable basla, Runnable bitti) {
        int kayma = ViewConfiguration.get(hedef.getContext()).getScaledTouchSlop();
        float[] son = new float[2];
        boolean[] oynadi = {false};
        return (v, e) -> {
            float dx = e.getRawX() - son[0], dy = e.getRawY() - son[1];
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    oynadi[0] = false;
                    break;
                case MotionEvent.ACTION_MOVE:
                    if (!oynadi[0]) {
                        if (Math.hypot(dx, dy) < kayma) return true;
                        oynadi[0] = true;
                        basla.run();
                    }
                    yerlestir(hedef, hedef.getX() + dx, hedef.getY() + dy);
                    break;
                case MotionEvent.ACTION_UP:
                    if (!oynadi[0]) v.performClick();
                    // sürer
                case MotionEvent.ACTION_CANCEL:
                    if (oynadi[0]) bitti.run();
                    return true;
                default:
                    return true;
            }
            son[0] = e.getRawX();
            son[1] = e.getRawY();
            return true;
        };
    }

    private TextView dugme(Activity a, String ad, String aciklama) {
        TextView t = new TextView(a);
        t.setText(ad);
        t.setTextSize(18);
        t.setTextColor(yazi);
        t.setGravity(Gravity.CENTER);
        t.setContentDescription(aciklama);
        return t;
    }

    /** Üstteki çubuk: kapat, alta yasla / süzdür, tutup sürükle, boyunu değiştir. */
    private View cubuk(Activity a) {
        LinearLayout c = new LinearLayout(a);
        TextView kapat = dugme(a, "✕", "Klavyeyi kapat"), yasla = dugme(a, "⇅", "Alta yasla ya da süzdür"),
            tut = dugme(a, "━━━", "Klavyeyi taşı"), boyla = dugme(a, "⤢", "Klavyenin boyunu değiştir");
        kapat.setOnClickListener(v -> kapat());
        yasla.setOnClickListener(v -> {
            if (x < 0) {                                   // ilk süzülüş: ortada, üstte
                x = (((View) getParent()).getWidth() - en) / 2f;
                y = 0;
            }
            yapisik = !yapisik;
            diz();
            kaydet();
        });
        tut.setOnTouchListener(gezdir(this, this::ayir, this::kaydet));
        float[] son = new float[2];
        boyla.setOnTouchListener((v, e) -> {               // sol alt köşe yerinde kalır
            int ne = e.getActionMasked();
            if (ne == MotionEvent.ACTION_MOVE) {
                float alt = getY() + boy;
                boy = Math.max(dp(EN_AZ_BOY), Math.min(boy - Math.round(e.getRawY() - son[1]), Math.round(alt)));
                if (!yapisik) {
                    x = getX();
                    y = alt - boy;
                    en = Math.min(en + Math.round(e.getRawX() - son[0]), Math.round(((View) getParent()).getWidth() - x));
                }
                diz();
            } else if (ne == MotionEvent.ACTION_UP || ne == MotionEvent.ACTION_CANCEL) kaydet();
            son[0] = e.getRawX();
            son[1] = e.getRawY();
            return true;
        });
        int b = dp(56);
        yasla.setTextSize(24);                             // bu iki simge yazı tipinde küçük çizili
        boyla.setTextSize(28);
        c.addView(kapat, new LayoutParams(b, LayoutParams.MATCH_PARENT));
        c.addView(yasla, new LayoutParams(b, LayoutParams.MATCH_PARENT));
        c.addView(tut, new LayoutParams(0, LayoutParams.MATCH_PARENT, 1));
        c.addView(boyla, new LayoutParams(b, LayoutParams.MATCH_PARENT));
        return c;
    }
}
