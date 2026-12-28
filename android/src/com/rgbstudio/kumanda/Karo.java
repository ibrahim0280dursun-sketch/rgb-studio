package com.rgbstudio.kumanda;

import android.content.SharedPreferences;
import android.os.Handler;
import android.os.Looper;
import android.service.quicksettings.Tile;
import android.service.quicksettings.TileService;
import android.widget.Toast;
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
        boolean degistir(String pc, JSONObject durum) throws Exception {
            return "true".equals(cagir(pc, "guc", new JSONArray().put(!acikMi(durum))));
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
            JSONObject d = durum.optJSONObject("kipler");
            return d != null && seciliMi(d);
        }

        private boolean seciliMi(JSONObject kipler) {
            JSONObject k = son();
            return k != null && k.optString("id").equals(kipler.optString("acik"));
        }

        @Override
        boolean degistir(String pc, JSONObject durum) throws Exception {
            if (son() == null) throw new Exception("Önce uygulamada Modlar sayfasından bir mod aç");
            return seciliMi(new JSONObject(cagir(pc, "tel_kip_ac", new JSONArray().put(son().getString("id")))));      // açıksa kapatır
        }
    }

    abstract String ad();
    abstract boolean acikMi(JSONObject durum);
    /** İşi yapar; bilgisayarın yanıtına göre düğmenin yeni durumunu verir. */
    abstract boolean degistir(String pc, JSONObject durum) throws Exception;

    SharedPreferences kayit() {
        return getSharedPreferences("kumanda", MODE_PRIVATE);
    }

    @Override
    public void onStartListening() {
        ciz(false);
        new Thread(() -> {
            try {
                ciz(acikMi(durum(adres())));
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
                ciz(degistir(pc, durum(pc)));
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

    private void ciz(boolean acik) {
        new Handler(Looper.getMainLooper()).post(() -> {
            Tile t = getQsTile();
            if (t == null) return;                         // panel kapandı
            t.setLabel(ad());
            t.setState(acik ? Tile.STATE_ACTIVE : Tile.STATE_INACTIVE);
            t.updateTile();
        });
    }

    /** Bilgisayarın adresi ("http://ip:port"): son IP, orada yoksa ağda aynı adla aranır, o da yoksa tünel. */
    private String adres() throws Exception {
        String pc = kayit().getString("pc", "");
        if (pc.isEmpty()) throw new Exception("Önce uygulamayı açıp bilgisayara bağlan");
        JSONObject b = new JSONObject(pc);
        JSONObject o = Denetim.ozelIp(b.optString("ip")) ? Bul.sor(b.optString("ip")) : null;
        if (o != null && o.optString("ad").equals(b.optString("ad"))) return evde(o.getString("ip"));
        for (String ip : Bul.ara()) {
            o = Bul.sor(ip);
            if (o != null && o.optString("ad").equals(b.optString("ad"))) return evde(ip);
        }
        o = Bul.uzakSor(kayit());
        if (o != null) return o.getString("ip");
        throw new java.io.IOException();
    }

    private static String evde(String ip) {
        return "http://" + ip + ":" + Bul.PORT;
    }

    private JSONObject durum(String pc) throws Exception {
        return new JSONObject(cagir(pc, "durum", new JSONArray().put(true)));
    }

    String cagir(String pc, String ad, JSONArray args) throws Exception {
        try {
            return Istek.yolla(pc + "/api/" + ad, kayit().getString("anahtar", ""), args.toString(), 5000, 8000, 1 << 20);
        } catch (Baglanti.Hata e) {
            throw new Exception(new JSONObject(e.getMessage()).optString("hata", "İşlem başarısız"));
        }
    }
}
