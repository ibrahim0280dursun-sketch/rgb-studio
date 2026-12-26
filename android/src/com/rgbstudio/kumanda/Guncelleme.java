package com.rgbstudio.kumanda;

import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInfo;
import android.content.pm.PackageInstaller;
import android.os.Build;
import java.io.File;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;

/**
 * Uygulamanın kendi güncellemesi (2.7). Onayı ve ilk seferdeki "bilinmeyen kaynak" iznini Android'in kurulum penceresi sorar.
 * APK şifresiz ağdan gelir: Android yalnızca aynı anahtarla imzalanmış olanı bu uygulamanın üstüne kurar.
 */
public class Guncelleme extends BroadcastReceiver {
    static void kur(MainActivity a, String adres) {
        File f = new File(a.getCacheDir(), "guncelleme.apk");
        try {
            HttpURLConnection c = (HttpURLConnection) new URL(adres).openConnection();
            c.setConnectTimeout(5000);
            c.setReadTimeout(15000);
            c.setInstanceFollowRedirects(false);
            try (InputStream i = c.getInputStream()) {
                Files.copy(i, f.toPath(), StandardCopyOption.REPLACE_EXISTING);
            } finally {
                c.disconnect();
            }
            PackageInfo yeni = a.getPackageManager().getPackageArchiveInfo(f.getPath(), 0);      // eksik inen dosyada null
            if (yeni == null || !a.getPackageName().equals(yeni.packageName)) {
                a.guncelleHata("Güncelleme indirilemedi, yeniden dene");
                return;
            }
            PackageInstaller p = a.getPackageManager().getPackageInstaller();
            for (PackageInstaller.SessionInfo eski : p.getMySessions()) p.abandonSession(eski.getSessionId());      // yarım kalanlar
            PackageInstaller.SessionParams s = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
            s.setAppPackageName(a.getPackageName());
            int no = p.createSession(s);
            try (PackageInstaller.Session o = p.openSession(no)) {
                try (OutputStream y = o.openWrite("apk", 0, f.length())) {
                    Files.copy(f.toPath(), y);
                    o.fsync(y);
                }
                int bayrak = PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0);      // sonucu Android içine yazar
                o.commit(PendingIntent.getBroadcast(a, no, new Intent(a, Guncelleme.class), bayrak).getIntentSender());
            }
        } catch (Exception e) {
            a.guncelleHata("Güncelleme indirilemedi, yeniden dene");
        } finally {
            f.delete();
        }
    }

    @Override
    public void onReceive(Context c, Intent i) {
        int durum = i.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
        if (durum == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            Intent onay = i.getParcelableExtra(Intent.EXTRA_INTENT);
            if (onay != null) c.startActivity(onay.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        } else if (durum != PackageInstaller.STATUS_SUCCESS && durum != PackageInstaller.STATUS_FAILURE_ABORTED && MainActivity.acik != null) {
            MainActivity.acik.guncelleHata("Güncelleme kurulamadı: " + i.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE));
        }
    }
}
