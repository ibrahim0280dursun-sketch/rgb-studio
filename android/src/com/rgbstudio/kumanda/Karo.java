package com.rgbstudio.kumanda;

import android.content.SharedPreferences;
import android.os.Handler;
import android.os.Looper;
import android.service.quicksettings.Tile;
import android.service.quicksettings.TileService;
import android.widget.Toast;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import org.json.JSONArray;
import org.json.JSONObject;

/** Bildirim panelindeki düğmeler: ışıklar ve telefondan son açılan mod. */
public abstract class Karo extends TileService {
    public static class Isik extends Karo {
        @Override
        String ad() {
            return "Işıklar";
        }

        @Override
        boolean acikMi(JSONObject durum) {
            return durum.optBoolean("guc");
        }

        @Override
        void degistir(String pc, JSONObject durum) throws Exception {
            cagir(pc, "guc", new JSONArray().put(!acikMi(durum)));
        }
    }

    public static class Mod extends Karo {
        private JSONObject son() {                         // sayfa yazar: {"id", "ad"} (telefon.js kipCiz)
            try {
                return new JSONObject(kayit().getString("son_kip", ""));
            } catch (Exception e) {
                return null;
            }
        }

        @Override
        String ad() {
            JSONObject k = son();
            return k == null ? "Mod" : k.optString("ad");
        }

        @Override
        boolean acikMi(JSONObject durum) {
            JSONObject k = son(), d = durum.optJSONObject("kipler");
            return k != null && d != null && k.optString("id").equals(d.optString("acik"));
        }

        @Override
        void degistir(String pc, JSONObject durum) throws Exception {
            if (son() == null) throw new Exception("Önce uygulamada Modlar sayfasından bir mod aç");
            cagir(pc, "tel_kip_ac", new JSONArray().put(son().getString("id")));      // açıksa kapatır
        }
    }

    abstract String ad();
    abstract boolean acikMi(JSONObject durum);
    abstract void degistir(String pc, JSONObject durum) throws Exception;

    SharedPreferences kayit() {
        return getSharedPreferences("kumanda", MODE_PRIVATE);
    }

    @Override
    public void onStartListening() {
        ciz(null);
        new Thread(() -> {
            try {
                ciz(durum(adres()));
            } catch (Exception e) {
                // bilgisayara ulaşılamıyor: düğme kapalı görünür
            }
        }).start();
    }

    @Override
    public void onClick() {
        if (isLocked()) unlockAndRun(this::bas);           // telefonu bulan biri bilgisayarda uygulama açamasın
        else bas();
    }

    private void bas() {
        new Thread(() -> {
            try {
                String pc = adres();
                degistir(pc, durum(pc));
                ciz(durum(pc));
            } catch (java.io.IOException e) {
                soyle("Bilgisayara ulaşılamadı");
            } catch (Exception e) {
                soyle(e.getMessage());
            }
        }).start();
    }

    private void soyle(String yazi) {
        new Handler(Looper.getMainLooper()).post(() -> Toast.makeText(this, yazi, Toast.LENGTH_LONG).show());
    }

    private void ciz(JSONObject durum) {
        new Handler(Looper.getMainLooper()).post(() -> {
            Tile t = getQsTile();
            if (t == null) return;                         // panel kapandı
            t.setLabel(ad());
            t.setState(durum != null && acikMi(durum) ? Tile.STATE_ACTIVE : Tile.STATE_INACTIVE);
            t.updateTile();
        });
    }

    /** Bilgisayarın adresi ("http://ip:port"): son IP, orada yoksa ağda aynı adla aranır, o da yoksa tünel. */
    private String adres() throws Exception {
        String pc = kayit().getString("pc", "");
        if (pc.isEmpty()) throw new Exception("Önce uygulamayı açıp bilgisayara bağlan");
        JSONObject b = new JSONObject(pc);
        JSONObject o = MainActivity.ozelIp(b.optString("ip")) ? MainActivity.sor(b.optString("ip")) : null;
        if (o != null && o.optString("ad").equals(b.optString("ad"))) return evde(o.getString("ip"));
        for (String ip : MainActivity.ara()) {
            o = MainActivity.sor(ip);
            if (o != null && o.optString("ad").equals(b.optString("ad"))) return evde(ip);
        }
        o = MainActivity.uzakSor(kayit());
        if (o != null) return o.getString("ip");
        throw new java.io.IOException();
    }

    private static String evde(String ip) {
        return "http://" + ip + ":" + MainActivity.PORT;
    }

    private JSONObject durum(String pc) throws Exception {
        return new JSONObject(cagir(pc, "durum", new JSONArray().put(true)));
    }

    String cagir(String pc, String ad, JSONArray args) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(pc + "/api/" + ad).openConnection();
        try {
            c.setConnectTimeout(5000);
            c.setReadTimeout(8000);
            c.setInstanceFollowRedirects(false);
            c.setRequestProperty("X-Anahtar", kayit().getString("anahtar", ""));
            c.setDoOutput(true);
            try (OutputStream o = c.getOutputStream()) {
                o.write(args.toString().getBytes("UTF-8"));
            }
            int kod = c.getResponseCode();
            String yanit = MainActivity.metin(kod < 400 ? c.getInputStream() : c.getErrorStream(), 1 << 20);
            if (kod >= 400) throw new Exception(new JSONObject(yanit).optString("hata", "İşlem başarısız"));
            return yanit;
        } finally {
            c.disconnect();
        }
    }
}
