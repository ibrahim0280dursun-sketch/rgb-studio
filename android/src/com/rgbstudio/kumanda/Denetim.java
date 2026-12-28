package com.rgbstudio.kumanda;

import java.security.MessageDigest;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/** Dışarıdan gelen adreslerin denetimi. Android'e bağlı değildir: android/test/DenetimTest.java bilgisayarda dener. */
class Denetim {
    /** Ev ağı adresi mi (dört parçalı özel IPv4)? */
    static boolean ozelIp(String ip) {
        return ip != null && ip.matches("(10|127)(\\.\\d{1,3}){3}|(192\\.168|172\\.(1[6-9]|2\\d|3[01]))(\\.\\d{1,3}){2}");
    }

    /** rgbstudio://<tünel>/<kod> bağlantısından {tünel adresi, kod}; başka her şeyde null. */
    static String[] davet(String baglanti) {
        String[] p = baglanti.split("/");
        if (p.length != 4 || !"rgbstudio:".equals(p[0]) || !p[2].matches("[a-z0-9-]+\\.trycloudflare\\.com") || !p[3].matches("[\\w-]{16}")) return null;
        return new String[] {"https://" + p[2], p[3]};
    }

    /** Kapanış animasyonu kaç milisaniye sürer; seçilmediyse 0. anim: telefon.js'in sakladığı {"kapanis":["tv","yok",450,"ease"], ...}. */
    static int kapanisMs(String anim) {
        java.util.regex.Matcher m = java.util.regex.Pattern.compile("\"kapanis\":\\[\"(\\w+)\",\"\\w+\",(\\d{1,5}),").matcher(anim);
        return m.find() && !"yok".equals(m.group(1)) ? Math.min(1500, Integer.parseInt(m.group(2))) : 0;
    }

    /** Nottaki tünel adresi ("adres|zaman|HMAC", studio/uzak.py imzala); imza tutmuyorsa ya da not eskiyse null. simdi: saniye. */
    static String notuCoz(String not, String gizli, long simdi) throws Exception {
        String[] p = not.split("\\|");
        if (p.length != 3 || !p[0].matches("https://[a-z0-9-]+\\.trycloudflare\\.com")) return null;
        Mac m = Mac.getInstance("HmacSHA256");
        m.init(new SecretKeySpec(gizli.getBytes("UTF-8"), "HmacSHA256"));
        StringBuilder imza = new StringBuilder();
        for (byte b : m.doFinal((p[0] + "|" + p[1]).getBytes("UTF-8"))) imza.append(String.format("%02x", b));
        if (!MessageDigest.isEqual(imza.toString().getBytes("UTF-8"), p[2].getBytes("UTF-8"))) return null;
        return Math.abs(simdi - Long.parseLong(p[1])) < 13 * 3600 ? p[0] : null;
    }
}
